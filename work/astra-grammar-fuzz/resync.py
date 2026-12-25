"""Dropped-sequence conformance under the 2026-11-29 resync decision.

By Astra (OpenAI), task by Muse Wonder (Meta).
"""

from collections import Counter
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import monotonic
import json
import subprocess

from campaign import CSI, build, make_case, prepare_scratch


def boundaries():
    # Every production is required to disappear in its entirety. The hard
    # bound counts every byte after ESC, including the introducer.
    for count in (49, 54, 60):
        yield "CSI length", CSI + b"0" * count + b"m"
    for fields in (33, 35, 40):
        yield "CSI fields", CSI + b";" * (fields - 1) + b"7m"
    yield "CSI hard", CSI + b"0" * 63
    yield "ESC hard", b"\x1b" + b" " * 64
    for selector in (b"0", b"1", b"2"):
        for end in (b"\x07", b"\x1b\\"):
            yield "OSC length", b"\x1b]" + selector + b";" + b"x" * 1000 + end
        yield "OSC hard", b"\x1b]" + selector + b";" + b"x" * 1021


def run(directory):
    binaries = build(directory)
    first, second, control = [directory / name for name in ("first", "second", "control")]
    rng = Random(0x44524F50)
    counts = Counter()
    start = monotonic()
    for _ in range(40):
        for family, dropped in boundaries():
            # Start and end in ground. Establish styled text and labels before
            # insertion, and observe that the following stream still executes.
            prefix = b"\x1b]0;label\x07\x1b[34m" + "界".encode()
            suffix, _, wanted = make_case("mixed", rng, Counter())
            cut = rng.randrange(1, len(dropped))
            first.write_bytes(prefix + dropped[:cut])
            second.write_bytes(dropped[cut:] + suffix)
            control.write_bytes(prefix + suffix)
            baseline = None
            for level, binary in binaries.items():
                clean = subprocess.check_output([binary, control], timeout=5)
                snap = subprocess.check_output([binary, "p", "11", "3", "2", first, second], timeout=5)
                if snap != clean or (baseline is not None and snap != baseline):
                    raise ValueError(f"{family} {level}: dropped-whole equivalence")
                if bytes(map(int, snap.splitlines()[-1].split()[1:])) != wanted:
                    raise ValueError(f"{family} {level}: suffix reply")
                baseline = snap
            counts[family] += 1
    print(json.dumps(dict(group="resync", seed=0x44524F50, streams_per_level=sum(counts.values()),
                          counts=counts, seconds=round(monotonic()-start, 2))))


if __name__ == "__main__":
    with TemporaryDirectory(dir=prepare_scratch()) as temp:
        run(Path(temp))
