# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Build and run Nitty's byte replay, grid scripts and fuzz at -O0 and -O2."""

import argparse
from difflib import unified_diff
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
import re
from struct import Struct
import subprocess
from tempfile import mkdtemp
from time import perf_counter

from fuzz_inputs import COUNT, SEED, generate
from generate_width import OUTPUT, generate as generate_width

TESTS = Path(__file__).resolve().parent
NITTY = TESTS.parent
PIN = NITTY / "pin"
TIMEOUT = 5
GRID_RECORD = Struct("<c6I")
EXTENDED_BYTE_SEEDS = (SEED, 0x435349, 0x4F5343, 0x55544638)
REPLY_STREAM = re.compile(
    rb"(?:\x1b\[(?:\?63;22c|0n|\??[1-9][0-9]{0,2};[1-9][0-9]{0,2}R"
    rb"|\??(?:0|[1-9][0-9]{0,4});[012]\$y|8;[1-9][0-9]{0,2};[1-9][0-9]{0,2}t)"
    rb"|\x1b\](?:10;rgb:c0c0/c0c0/c0c0|11;rgb:0000/0000/0000)(?:\x07|\x1b\\))*"
)
CHECKSUMS = {
    "npkc": "23022ef161268018fb83227c8f5f0f26d80917eff715af738c7e7e54a41f90a0",
    "npkrt.o": "c8e5033ad17c70f838d567157738a6cc046af0ca3140ad92259fa71f0e747b4e",
}
# These names match the distinctly numbered replay.npk failsafe arms.
FAILSAFE = {
    10: "BadArguments", 11: "BadGeometry", 12: "BadCellIndex", 13: "ReadInput",
    14: "WriteSnapshot", 15: "GridInvariant", 16: "ParserInvariant",
    17: "ReplyInvariant", 18: "BadReplyCapacity",
    20: "DivByZero", 21: "DivOverflow", 22: "IntOverflow", 23: "OutOfBounds",
    24: "LimitViolated", 25: "DecreasesViolated", 26: "DeadlineExceeded", 27: "ShiftRange",
    91: "HeapBadRequest", 92: "HeapOom", 95: "Unreachable", 96: "WildLeak",
    97: "StackExhausted", 98: "MachineFault", 99: "unclassified failsafe",
}


def verify_pin():
    for name, expected in CHECKSUMS.items():
        path = PIN / name
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"Missing or unexpected pinned file: {path}")


def build(directory):
    ir = directory / "replay.ll"
    start = perf_counter()
    subprocess.run([PIN / "npkc", TESTS / "replay.npk", "-o", ir], check=True)
    print(f"Emit IR       {perf_counter() - start:.3f} s", flush=True)

    binaries = {}
    for level in ("O0", "O2"):
        start = perf_counter()
        source = ir
        if level == "O2":
            source = directory / "replay-opt.ll"
            subprocess.run(["opt-20", "-O2", "-S", ir, "-o", source], check=True)
        obj = directory / f"replay-{level}.o"
        binary = directory / f"replay-{level}"
        subprocess.run(
            ["llc-20", f"-{level}", "-filetype=obj", "-relocation-model=static",
             source, "-o", obj],
            check=True,
        )
        subprocess.run(
            ["ld.lld-20", "-static", "-o", binary, obj, PIN / "npkrt.o"],
            check=True,
        )
        print(f"-{level} backend   {perf_counter() - start:.3f} s", flush=True)
        binaries[level] = binary
    return binaries


def input_bytes(case):
    data = bytes.fromhex(case["hex"]) if "hex" in case else case["input"].encode("latin-1")
    if "repeat" in case:
        value, count = case["repeat"]
        data += (value * count + case["suffix"]).encode("latin-1")
    return data


def packed_style(flags, fg, bg):
    return flags | fg << 8 | bg << 33


def expected_snapshot(case):
    row, col, pending = case["cursor"]
    rows = case["history"] + case["rows"]
    lines = [f"{row} {col} {int(pending)} {len(case['history'])}"]
    styles = {(row, col): packed_style(*fields) for row, col, *fields in case.get("styles", [])}
    for row, line in enumerate(rows, start=-len(case["history"])):
        assert len(line) == case.get("after", case["size"])[0]
        for column, glyph in enumerate(line):
            if glyph in ("·", "›"):
                scalars = []
                span = int(glyph == "·")
            else:
                scalars = list(map(ord, glyph))
                span = 2 if column + 1 < len(line) and line[column + 1] == "›" else 1
            attributes = styles.pop((row, column), 0)
            fields = scalars + [0] * (4 - len(scalars)) + [len(scalars), attributes, span]
            lines.append(" ".join(map(str, fields)))
    assert not styles
    reply_bytes = case["replies"]
    if isinstance(reply_bytes, str):
        reply_bytes = reply_bytes.encode("ascii")
    replies = " ".join(str(byte) for byte in reply_bytes)
    lines.append("replies" + (" " + replies if replies else ""))
    if "reply_capacity" in case:
        lines.append(f"reply drops {case['reply_drops']}")
    return ("\n".join(lines) + "\n").encode("ascii")


def expected_parser_snapshot(case):
    modes = case.get("modes", 10)
    style = packed_style(*case.get("rendition", (0, 0, 0)))
    top, bottom = case.get("margins", (0, case["size"][1] - 1))
    lines = [f"modes {modes} rendition {style}"]
    for key in ("title", "icon"):
        value = case.get(key, "")
        if f"{key}_repeat" in case:
            char, count = case[f"{key}_repeat"]
            value = char * count
        lines.append(key + "".join(f" {ord(char)}" for char in value))
    lines.append(f"margins {top} {bottom}")
    lines.extend(f"wrap {row}" for row in case.get("wraps", []))
    return ("\n".join(lines) + "\n").encode("ascii") + expected_snapshot(case)


def grid_script(case):
    records = []
    for op, *args in case["ops"]:
        if op == "p":
            scalars = list(map(ord, args[0]))
            args = [len(scalars), *scalars]
        fields = [operand + 2**31 for operand in args + [0] * (6 - len(args))]
        records.append(GRID_RECORD.pack(op.encode("ascii"), *fields))
    return b"".join(records)


def expected_grid_snapshot(case):
    frames = iter(case.get("frames", []))
    widths = iter(case.get("widths", []))
    lines = []
    for op, *_ in case["ops"]:
        if op == "f":
            lines.append("frame")
            for interval in next(frames):
                lines.append("-" if interval is None else " ".join(map(str, interval)))
        if op == "w":
            lines.append(f"width {next(widths)}")
    assert next(frames, None) is None and next(widths, None) is None
    top, bottom = case["margins"]
    lines.append(f"margins {top} {bottom}")
    lines.extend(f"wrap {row}" for row in case["wraps"])
    return ("\n".join(lines) + "\n").encode("ascii") + expected_snapshot(case)


def execute(binary, elapsed, level, args):
    start = perf_counter()
    try:
        result = subprocess.run([binary, *args], capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return "timeout", b""
    finally:
        elapsed[level] += perf_counter() - start
    return result.returncode, result.stdout


def golden_checks(cases, runners, directory, kind):
    count = 0
    failures = 0
    for index, case in enumerate(cases):
        if kind == "grid":
            expected = expected_grid_snapshot(case)
            data = grid_script(case)
            step = GRID_RECORD.size
            variants = [[], list(range(step, len(data), step))]
            prefix = ["g"]
        else:
            expected = (expected_parser_snapshot(case) if kind in ("parser", "exploratory")
                        else expected_snapshot(case))
            data = input_bytes(case)
            variants = [[], *case.get("splits", [])]
            if case.get("bytewise"):
                variants.append(list(range(1, len(data))))
            if len(variants) == 1 and len(data) > 1:
                variants.append([len(data) // 2])
            prefix = ["p"] if kind in ("parser", "exploratory") else []
            if "reply_capacity" in case:
                prefix = ["q", str(case["reply_capacity"])]
        for variant, splits in enumerate(variants):
            paths = []
            boundaries = [0, *splits, len(data)]
            assert boundaries == sorted(set(boundaries)) or (not data and not splits), case["name"]
            for part, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
                path = directory / f"{kind}-{index:02}-{variant}-{part}.bin"
                path.write_bytes(data[start:end])
                paths.append(path)
            count += 1
            args = [*prefix, *map(str, case["size"]), *paths]
            for level, run in runners.items():
                status, actual = run(args)
                if status == 0 and actual == expected:
                    continue
                failures += 1
                print(f"-{level} {case['name']} variant={variant} status={status} "
                      f"first chunk={paths[0]}")
                print("".join(unified_diff(
                    expected.decode().splitlines(keepends=True),
                    actual.decode(errors="replace").splitlines(keepends=True),
                    fromfile="expected", tofile="actual",
                )), end="")
    label = "Exploratory" if kind == "exploratory" else f"{kind.capitalize()} golden"
    print(f"{label:14}{count} replays per level, {failures} mismatches")
    return failures


def fuzz_checks(corpus, runners, directory, seed, count):
    start = perf_counter()
    completed = 0
    failures = 0
    for path in generate(directory / f"fuzz-{seed:x}", corpus, seed=seed, count=count):
        completed += 1
        snapshots = []
        for level, run in runners.items():
            status, actual = run([path])
            if status != 0:
                failures += 1
                classification = FAILSAFE.get(status, "timeout" if status == "timeout"
                                              else "signal" if status < 0 else "unexpected exit")
                print(f"-{level} fuzz {path} status={status} ({classification})")
                continue
            _, _, reply_line = actual[:-1].rpartition(b"\n")
            prefix, _, payload = reply_line.partition(b" ")
            try:
                reply_bytes = bytes(map(int, payload.split()))
            except ValueError:
                reply_bytes = None
            if (prefix != b"replies" or not actual.startswith(b"active ") or not actual.endswith(b"\n")
                    or reply_bytes is None or not REPLY_STREAM.fullmatch(reply_bytes)):
                failures += 1
                print(f"-{level} fuzz {path} malformed snapshot or reply line {reply_line!r}")
                continue
            snapshots.append(actual)
        if len(snapshots) == 2 and snapshots[0] != snapshots[1]:
            failures += 1
            print(f"fuzz {path} snapshots differ by optimization level")
    print(f"Fuzz          {completed} streams per level, seed={seed:#x}, {failures} findings, "
          f"{perf_counter() - start:.3f} s")
    return failures


def grid_fuzz_checks(runners, directory, count):
    seed = 0x5245464C4F57
    rng = Random(seed)
    steps = 120
    failures = 0
    start = perf_counter()
    for index in range(count):
        size = [rng.randint(1, 12), rng.randint(1, 8),
                rng.choice([0, 1, 4, 12]), rng.choice([0, 27, 56, 140, 840, 9999])]
        ops = [["c"]] if index % 4 == 0 else []
        for _ in range(steps):
            # Preserve the original 256 scripts before mixing in more grid operations.
            operation = rng.randrange(8 if index < 256 else 16)
            if operation < 2:
                ops.append(["z", rng.randint(1, 12), rng.randint(1, 8)])
            elif operation < 4:
                ops.append([rng.choice(["x", "y", "A", "B", "C", "D"])])
            elif operation == 4:
                ops.append(["i"])
            elif operation < 8:
                ops.append(["p", rng.choice(["a", " ", "界", "界́", "́"])])
            elif operation < 10:
                ops.append([rng.choice(["m", "r"]), rng.randint(-1, 12), rng.randint(-1, 12)])
            elif operation < 12:
                ops.append([rng.choice(["h", "l", "d"]), rng.choice([0, 1, 2, 65535])])
            elif operation < 14:
                ops.append([rng.choice(["j", "k"]), rng.randrange(4)])
            else:
                ops.append([rng.choice(["s", "u", "v", "R", "S", "q"])])
        path = directory / f"grid-fuzz-{index:03}.bin"
        path.write_bytes(grid_script({"ops": ops}))
        args = ["G", *map(str, size), path]
        snapshots = []
        for level, run in runners.items():
            status, actual = run(args)
            if status != 0:
                failures += 1
                print(f"-{level} grid fuzz {path} size={size} status={status} "
                      f"({FAILSAFE.get(status, 'unexpected exit')})")
            else:
                snapshots.append(actual)
        if len(snapshots) == 2 and snapshots[0] != snapshots[1]:
            failures += 1
            print(f"grid fuzz {path} size={size} snapshots differ by optimization level")
    print(f"Grid fuzz     {count} scripts × {steps} steps per level, seed={seed:#x}, "
          f"{failures} findings, {perf_counter() - start:.3f} s")
    return failures


def reply_ring_check(runners):
    failures = 0
    for level, run in runners.items():
        status, _ = run(["r"])
        if status != 0:
            failures += 1
            print(f"-{level} reply ring status={status} ({FAILSAFE.get(status, 'unexpected exit')})")
    print(f"Reply ring    1 partial drain and refill per level, {failures} failures")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended", action="store_true", help="run the Cycle 1 close-out campaign")
    args = parser.parse_args()
    verify_pin()
    if OUTPUT.read_text(encoding="utf-8") != generate_width():
        raise SystemExit("Regenerate src/width.npk using tests/generate_width.py")
    tmp = NITTY / ".local" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(tmp)
    work = Path(mkdtemp(prefix="nitty-replay-", dir=tmp))
    print(f"Artifacts     {work}", flush=True)
    binaries = build(work)
    start = perf_counter()
    elapsed = dict.fromkeys(binaries, 0.0)
    runners = {level: partial(execute, binary, elapsed, level) for level, binary in binaries.items()}
    cases = json.loads((TESTS / "golden.json").read_text(encoding="utf-8"))
    grid_cases = json.loads((TESTS / "grid_golden.json").read_text(encoding="utf-8"))
    parser_cases = json.loads((TESTS / "parser_golden.json").read_text(encoding="utf-8"))
    failures = golden_checks(cases, runners, work, "byte")
    failures += golden_checks(grid_cases, runners, work, "grid")
    failures += golden_checks([c for c in parser_cases if not c.get("exploratory")],
                              runners, work, "parser")
    golden_checks([c for c in parser_cases if c.get("exploratory")], runners, work, "exploratory")
    failures += reply_ring_check(runners)
    failures += grid_fuzz_checks(runners, work, 2560 if args.extended else 256)
    corpus = [input_bytes(case) for case in cases + parser_cases]
    seeds = EXTENDED_BYTE_SEEDS if args.extended else (SEED,)
    for seed in seeds:
        failures += fuzz_checks(corpus, runners, work, seed, 25_000 if args.extended else COUNT)
    for level, seconds in elapsed.items():
        print(f"-{level} full suite subprocess wall time {seconds:.3f} s")
    print(f"Both levels including harness overhead {perf_counter() - start:.3f} s")
    return int(failures != 0)


if __name__ == "__main__":
    raise SystemExit(main())
