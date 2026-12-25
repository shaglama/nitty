"""Cycle 1 grammar conformance campaign. By Astra (OpenAI), task by Muse Wonder (Meta)."""

from collections import Counter
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import monotonic
import json
import os
import subprocess
import sys

NITTY = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NITTY / "tests"))
import run as replay

CSI = b"\x1b["
SEEDS = {"mixed": 0x41535452, "ordered": 0x51555259}
PARAMS = ("", "0", "1", "2", "8", "65535", "65536")
MODES = (b"4", b"?1", b"?5", b"?6", b"?7", b"?25", b"?66", b"?2004")
# Research/11 core geometry and the Cycle 1.3 reply contract.
STATIC = {b"c": b"?63;22c", b"5n": b"0n", b"18t": b"8;3;11t"}


def mixed_token(family, rng):
    p = rng.choice(PARAMS)
    if family == "text":
        return rng.choice(("ab", "e\u0301", "界", "𝄞", "xy ")).encode()
    if family == "control":
        return bytes([rng.choice((7, 8, 9, 10, 11, 12, 13))])
    if family == "escape":
        return b"\x1b" + rng.choice((b"D", b"E", b"M", b"7", b"8", b"=", b">"))
    if family == "charset":
        return rng.choice((b"\x1b(0", b"\x1b(B", b"\x1b)0", b"\x1b)B", b"\x0e", b"\x0f"))
    if family == "osc":
        selector = rng.choice(("0", "1", "2", "9"))
        return f"\x1b]{selector};窗{rng.randrange(99)}".encode() + rng.choice((b"\x07", b"\x1b\\"))
    if family == "sgr":
        color = rng.randrange(256)
        operand = rng.choice(("0", "1;4", "31;42", f"38;5;{color}", f"48;2;17;{color};255"))
        return CSI + operand.encode() + b"m"
    if family == "mode":
        mode = rng.choice(MODES + (b"?47", b"?1047", b"?1048", b"?1049"))
        return CSI + mode + rng.choice((b"h", b"l"))
    if family == "query":
        return CSI + rng.choice(tuple(STATIC))
    if family == "erase":
        return CSI + rng.choice((b"", b"0", b"1", b"2")) + rng.choice((b"K", b"J"))
    if family == "cursor":
        return CSI + rng.choice((p + rng.choice("ABCDGd"), p + ";" + rng.choice(PARAMS) + "H")).encode()
    if family == "edit":
        return CSI + p.encode() + rng.choice((b"@", b"P", b"L", b"M"))
    if family == "scroll":
        return CSI + rng.choice((b"2;3r", b"r", p.encode() + rng.choice((b"S", b"T"))))
    raise ValueError(family)


FAMILIES = "text control escape charset osc sgr mode query erase cursor edit scroll".split()


def make_case(group, rng, counts):
    tokens = []
    replies = bytearray()
    if group == "mixed":
        for _ in range(rng.randint(8, 20)):
            family = rng.choice(FAMILIES)
            token = mixed_token(family, rng)
            counts[family] += 1
            tokens.append(token)
            if family == "query":
                replies.extend(CSI + STATIC[token[2:]])
    else:
        state = {mode: mode in (b"?25", b"?7") for mode in MODES}
        for _ in range(5):
            mode = rng.choice(MODES)
            state[mode] = bool(rng.getrandbits(1))
            tokens.append(CSI + mode + (b"h" if state[mode] else b"l"))
            counts["mode"] += 1
            key = rng.choice(tuple(STATIC) + (b"6n", b"?6n"))
            status = rng.choice(MODES)
            # These streams contain no cursor movement or non-default margins.
            answers = {**STATIC, b"6n": b"1;1R", b"?6n": b"?1;1R"}
            queries = [(key, answers[key]), (status + b"$p", status + (b";1" if state[status] else b";2") + b"$y")]
            rng.shuffle(queries)
            for request, answer in queries:
                counts["query"] += 1
                tokens.append(CSI + request)
                replies.extend(CSI + answer)
    # Select an interior byte of a multi-byte production, including UTF-8.
    starts = []
    offset = 0
    for token in tokens:
        starts.extend(range(offset + 1, offset + len(token)))
        offset += len(token)
    split = rng.choice(starts) if starts else 1
    return b"".join(tokens), split, bytes(replies)


def build(directory):
    replay.verify_pin()
    for tool in ("opt-20", "llc-20", "ld.lld-20"):
        version = subprocess.check_output([tool, "--version"], text=True)
        if "20.1.8" not in " ".join(version.splitlines()[:2]):
            raise RuntimeError(f"{tool} requires 20.1.8")
    # Reuse the invariant checker and serializer. Geometry mode accepts chunk
    # paths. Select the existing two-screen serializer for its final output.
    source = (replay.TESTS / "replay.npk").read_text()
    marker = "if (golden) {\n        if (p.alternate_active)"
    if source.count(marker) != 1:
        raise RuntimeError("review replay serializer selection")
    tests = directory / "tests"
    tests.mkdir()
    (directory / "src").symlink_to(NITTY / "src")
    (tests / "replay.npk").write_text(source.replace(marker, "if (reply_test) {\n        if (p.alternate_active)"))
    replay.TESTS = tests
    return replay.build(directory)


def campaign(directory):
    binaries = build(directory)
    paths = [directory / name for name in ("first", "second", "whole")]
    for group, size in (("mixed", 100_000), ("ordered", 5_000)):
        counts = Counter()
        rng = Random(SEEDS[group])
        start = monotonic()
        split_utf8 = 0
        for index in range(size):
            data, split, wanted = make_case(group, rng, counts)
            split_utf8 += data[split] & 0xc0 == 0x80
            paths[0].write_bytes(data[:split])
            paths[1].write_bytes(data[split:])
            if index % 100 == 0:
                paths[2].write_bytes(data)
            baseline = None
            for level, binary in binaries.items():
                args = [binary, "p", "11", "3", "2"]
                snap = subprocess.check_output(args + paths[:2], timeout=5)
                reply_line = snap.splitlines()[-1].split()
                if reply_line[:1] != [b"replies"] or bytes(map(int, reply_line[1:])) != wanted:
                    raise ValueError(f"{group} {index} {level}: reply contract")
                if baseline is not None and baseline != snap:
                    raise ValueError(f"{group} {index}: optimization disagreement")
                baseline = snap
                if index % 100 == 0 and subprocess.check_output(args + paths[2:], timeout=5) != snap:
                    raise ValueError(f"{group} {index} {level}: chunk disagreement")
        print(json.dumps(dict(group=group, seed=SEEDS[group], streams_per_level=size,
                              counts=counts, utf8_splits=split_utf8, seconds=round(monotonic()-start, 2))), flush=True)


def prepare_scratch():
    local = NITTY / ".local"
    llvm = local / "llvm2018/root/usr"
    if llvm.is_dir():
        os.environ["PATH"] = str(llvm / "bin") + ":" + os.environ["PATH"]
        os.environ["LD_LIBRARY_PATH"] = str(llvm / "lib/x86_64-linux-gnu") + ":" + os.environ.get("LD_LIBRARY_PATH", "")
    scratch = local / "tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    return scratch


if __name__ == "__main__":
    with TemporaryDirectory(dir=prepare_scratch()) as temp:
        campaign(Path(temp))
