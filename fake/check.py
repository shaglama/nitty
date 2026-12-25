# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Run Nitty's seam contract fixtures against a Bridge driver at -O0 and -O2."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from time import perf_counter

from cases import CASES, frame_checksum

HERE = Path(__file__).resolve().parent
NITTY = HERE.parent
PIN = NITTY / "pin"
TMP = NITTY / ".local" / "tmp"
SDK_HASH = "00c52bb8807899ba3d54196ce71ee26bd006ee0ecbae933d0959e88134eb1442"
EVENT_IDS = dict(zip(
    "idle key text paste output writable exit end resize redraw accepted dropped close pause resume spawn activate split window-focus".split(),
    "0123456789abcdefghi", strict=True,
))
EVENT_IDS["focus"] = EVENT_IDS["activate"]


def command(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def build(directory, driver):
    if driver is None:
        header = PIN / "sdk" / "npkdrv.h"
        if not header.is_file() or sha256(header.read_bytes()).hexdigest() != SDK_HASH:
            raise SystemExit(f"Missing or unexpected SDK header: {header}. See fake/README.md.")
        driver = directory / "fake-driver"
        command("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2",
                "-I", header.parent, HERE / "driver.c", "-o", driver)

    ir = directory / "session.ll"
    command(PIN / "npkc", HERE / "session.npk", "-o", ir)
    for level in ("O0", "O2"):
        start = perf_counter()
        source = ir
        if level == "O2":
            source = directory / "session-opt.ll"
            command("opt-20", "-O2", "-S", ir, "-o", source)
        obj = directory / f"session-{level}.o"
        binary = directory / f"session-{level}"
        command("llc-20", f"-{level}", "-filetype=obj", "-relocation-model=static",
                source, "-o", obj)
        command("ld.lld-20", "-static", "-o", binary, obj, PIN / "npkrt.o")
        print(f"-{level} backend {perf_counter() - start:.3f} s", flush=True)
        yield level, binary, driver


def records(lines, prefix):
    return tuple(line.removeprefix(prefix) for line in lines if line.startswith(prefix))


def expect(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}\n  expected {expected!r}\n  observed {got!r}")


def read_frame(line):
    outcome, cols, rows, row, col, checksum, *fields = line.split()
    spots = tuple(tuple(map(int, fields[i:i+6])) for i in range(0, len(fields), 6))
    return outcome, int(cols), int(rows), int(row), int(col), checksum, spots


def is_subsequence(sequence, expected):
    entries = iter(sequence)
    return all(item in entries for item in expected)


def check_case(directory, session, driver, name, case, replay):
    directory.mkdir()
    script = (replay / "scenario").read_text() if replay else case.script
    (directory / "scenario").write_text(script)
    start = perf_counter()
    result = subprocess.run([session, driver], cwd=directory, capture_output=True,
                            text=True, timeout=5)
    elapsed = perf_counter() - start
    (directory / "session.trace").write_text(result.stdout + result.stderr)
    result.check_returncode()
    expect("stderr", result.stderr, "")
    core = result.stdout.splitlines()
    expect("unrecognized core trace lines",
           tuple(line for line in core
                 if not line.startswith(("seen ", "session ", "output ", "display ", "resize ",
                                         "reply ", "write ", "bridge "))), ())
    host = (directory / "driver.trace").read_text().splitlines()
    expect("events", records(host, "event "), case.events)
    expect("processed events", records(core, "seen "),
           tuple(EVENT_IDS[event.split()[0]] for event in case.events))
    expect("session terminal outcomes", records(core, "session "), (case.session,))
    endings = tuple(event.split()[1] for event in case.events if event.startswith("end "))
    lost = case.session in ("lost", "deadline")
    if lost and not endings:
        endings = ("cancelled",)
    expect("output endings", records(core, "output "), endings)
    expect("display loss", records(core, "display "), ("lost",) if lost else ())
    expect("observed resize returns", records(core, "resize "),
           tuple(op.split()[3] for op in case.operations if op.startswith("resize ")))
    expect("parser replies", records(core, "reply "), case.replies)
    expect("NoChild observed by the core", records(core, "write "), ("NoChild",) if case.no_child else ())
    expect("retained last accepted frame on redraw", records(host, "retained "), case.retained_frames)
    writes = tuple((bytes.fromhex(data), int(n))
                   for data, n in map(str.split, records(host, "write ")))
    expect("write offers and accepted prefixes", writes, case.writes)
    expect("accepted byte stream", b"".join(data[:n] for data, n in writes),
           b"".join(data[:n] for data, n in case.writes))
    expect("frames", tuple(map(read_frame, records(host, "frame "))), case.frames)
    expect("checksums of recorded frame bytes",
           tuple(frame_checksum(bytes.fromhex(line)) for line in records(host, "frame_bytes ")),
           tuple(frame[5] for frame in case.frames))

    operations = records(host, "op ")
    if case.session == "refused":
        expect("refused operation list", operations, ("version refused",))
    else:
        expect("startup order", operations[:3], ("version accepted", "open 8 2", "spawn 8 2"))
        expect("case operations", is_subsequence(operations, case.operations), True)
        if case.session == "closed":
            expect("close order", operations[-2:], ("close pty", "close display"))
    bridge = {"deadline": ("poisoned", "SIGKILL"), "lost": ("poisoned",)}
    expect("Bridge loss result", records(core, "bridge "), bridge.get(case.session, ()))
    if case.session == "deadline" and not 0.5 <= elapsed < 2.0:
        raise AssertionError(f"expected the 500 ms deadline before the host's 2 s hold, got {elapsed:.3f} s")

    # A poll records one timing mark for the entire ordered batch, including empty polls.
    unmarked_events = 0
    frame_times = []
    batch_sizes = []
    batch_presented = False
    for line in host:
        if line.startswith("event "):
            unmarked_events += 1
        elif line.startswith("time poll "):
            began, ended, wait, size = map(int, line.split()[2:])
            if not (0 < began <= ended and 0 <= wait <= 25_000_000 and 0 <= size <= 8):
                raise AssertionError(f"invalid bounded poll {line}")
            expect("events associated with poll", unmarked_events, max(1, size))
            unmarked_events = 0
            batch_presented = False
            batch_sizes.append(size)
        elif line.startswith("time close "):
            expect("close completion event", unmarked_events, 1)
            unmarked_events = 0
        elif line.startswith("time frame "):
            expect("at most one frame per poll batch", batch_presented, False)
            batch_presented = True
            frame_times.append(int(line.split()[2]))
    expect("events without timing marks", unmarked_events, 0)
    expect("frame timing marks", len(frame_times), len(case.frames))
    if any(next_time - current < 16_666_667 for current, next_time in zip(frame_times, frame_times[1:])):
        raise AssertionError(f"frames exceeded the 60/s cap: {frame_times}")
    if name == "idle-key-and-immediate-output":
        expect("idle and key wake batches", batch_sizes[:2], [0, 1])
        ready = records(host, "time ready ")
        expect("scheduled key wait", tuple(int(line.split()[1]) for line in ready), (1_000_000,))
    if name == "one-serial-batch":
        expect("mixed poll batch", batch_sizes[0], 3)
    if replay:
        saved_host = (replay / "driver.trace").read_text().splitlines()
        ignored = ("time ",) if records(saved_host, "route ") else ("time ", "route ")
        expect("replay driver transcript",
               tuple(line for line in host if not line.startswith(ignored)),
               tuple(line for line in saved_host if not line.startswith(ignored)))
        expect("replay session transcript", result.stdout, (replay / "session.trace").read_text())
    print(f"{name} {elapsed:.3f} s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--driver", type=Path, help="use a replacement host executable")
    parser.add_argument("--case", action="append", choices=CASES, help="run named cases only")
    parser.add_argument("--replay", type=Path, help="replay a previous per-case transcript directory")
    args = parser.parse_args()
    if args.replay and len(args.case or ()) != 1:
        parser.error("--replay needs exactly one --case")

    sys.path.insert(0, str(NITTY / "tests"))
    from run import verify_pin

    verify_pin()
    for tool in ("llc-20", "opt-20", "ld.lld-20"):
        version = command(tool, "--version", capture_output=True, text=True).stdout
        if "20.1.8" not in version:
            raise SystemExit(f"{tool} must be LLVM/LLD 20.1.8")
    TMP.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(TMP)
    directory = Path(mkdtemp(dir=TMP, prefix="nitty-contract-"))
    print(f"Transcripts {directory}", flush=True)
    for level, session, driver in build(directory, args.driver and args.driver.resolve()):
        for name in args.case or CASES:
            try:
                check_case(directory / f"{level}-{name}", session, driver, name, CASES[name], args.replay)
            except (AssertionError, subprocess.SubprocessError, OSError, ValueError) as exc:
                raise SystemExit(f"-{level} {name} ({CASES[name].clause})\n{exc}") from exc
        print(f"-{level} {len(args.case or CASES)} cases passed", flush=True)


if __name__ == "__main__":
    main()
