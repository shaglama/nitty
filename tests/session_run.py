# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Run the Cycle 2.2 session against the SDK recording fake and a raw PTY pair."""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from time import perf_counter
from hashlib import sha256

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fake"))
from check import EVENT_IDS, HERE, PIN, SDK_HASH, TMP, command, expect, read_frame, records
from cases import frame_checksum
from session_cases import SCENARIOS
from run import verify_pin


def check(directory, binary, driver, name, case):
    directory.mkdir()
    (directory / "scenario").write_text(case.script)
    start = perf_counter()
    result = subprocess.run([binary, driver, str(case.deadline_ms)], cwd=directory, capture_output=True,
                            text=True, timeout=5)
    elapsed = perf_counter() - start
    (directory / "session.trace").write_text(result.stdout + result.stderr)
    expect("status", result.returncode, case.status)
    expect("stderr", result.stderr, "")
    core = result.stdout.splitlines()
    host = (directory / "driver.trace").read_text().splitlines()
    expect("session outcome", records(core, "session "), (case.outcome,))
    expect("output endings", records(core, "output "), case.endings)
    expect("received serial event order", records(core, "seen "),
           tuple(EVENT_IDS[event.split()[0]] for event in records(host, "event ")))
    expect("reply drops", records(core, "reply dropped "), case.drops)
    expect("titles", records(host, "title"), tuple(" " + title if title else "" for title in case.titles))
    expect("write offers/prefixes", tuple((bytes.fromhex(data), int(n))
                                         for data, n in map(str.split, records(host, "write "))),
           case.writes)
    expect("frames", tuple(map(read_frame, records(host, "frame "))), case.frames)
    expect("recorded frame bytes", tuple(frame_checksum(bytes.fromhex(data))
                                         for data in records(host, "frame_bytes ")),
           tuple(expected[5] for expected in case.frames))
    ops = records(host, "op ")
    ops_cursor = iter(ops)
    expect("ordered operations", all(op in ops_cursor for op in case.operations), True)
    if case.outcome == "closed":
        expect("close order", ops[-2:], ("close pty", "close display"))
    if name == "invalid-geometry":
        expect("spawn forbidden", any(op.startswith("spawn ") for op in ops), False)
    if name == "invalid-resize":
        expect("resize forbidden", any(op.startswith("resize ") for op in ops), False)
        expect("preserved cursor", records(core, "last cursor "), ("0 2",))
    if case.outcome == "deadline":
        expect("Bridge loss records", records(core, "bridge "), ("poisoned", "SIGKILL"))
        assert case.deadline_ms / 1000 <= elapsed < 2.0, elapsed
    poll_count = 0
    times = []
    for line in host:
        if line.startswith("time poll "):
            poll_count += 1
            _, _, wait, size = map(int, line.split()[2:])
            assert 0 <= wait <= min(25_000_000, case.deadline_ms * 250_000) and 0 <= size <= 8, line
        if line.startswith("time frame "):
            assert poll_count > 0, line
            poll_count = 0
            times.append(int(line.split()[2]))
    gaps = [b - a for a, b in zip(times, times[1:])]
    assert all(gap >= 16_666_667 for gap in gaps), gaps
    if name == "coalesce":
        print(f" coalesced frame gap {gaps[0] / 1e6:.3f} ms", end="")
    print(f" {name} {elapsed:.3f} s", flush=True)


def verify_tools():
    verify_pin()
    for tool in ("opt-20", "llc-20", "ld.lld-20"):
        assert "20.1.8" in command(tool, "--version", capture_output=True, text=True).stdout
    assert sha256((PIN / "sdk" / "npkdrv.h").read_bytes()).hexdigest() == SDK_HASH


def build_fake(directory):
    driver = directory / "driver"
    command("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2", "-I", PIN / "sdk",
            HERE / "driver.c", "-o", driver)
    return driver


def build_session(directory, ir, level):
    start = perf_counter()
    source = ir
    if level == "O2":
        source = directory / "optimized.ll"
        command("opt-20", "-O2", "-S", ir, "-o", source)
    obj = directory / "session.o"
    binary = directory / f"session-{level}"
    command("llc-20", f"-{level}", "-filetype=obj", "-relocation-model=static",
            source, "-o", obj)
    command("ld.lld-20", "-static", "-o", binary, obj, PIN / "npkrt.o")
    print(f"-{level} backend {perf_counter() - start:.3f} s", flush=True)
    return binary


def main():
    verify_tools()
    TMP.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(TMP)
    directory = Path(mkdtemp(dir=TMP, prefix="nitty-session-"))
    print(f"Transcripts {directory}", flush=True)
    driver = build_fake(directory)
    ir = directory / "session.ll"
    command(PIN / "npkc", Path(__file__).with_name("session_entry.npk"), "-o", ir)
    for level in ("O0", "O2"):
        binary = build_session(directory, ir, level)
        for name in sys.argv[1:] or SCENARIOS:
            check(directory / f"{level}-{name}", binary, driver, name, SCENARIOS[name])
        print(f"-{level} {len(sys.argv[1:] or SCENARIOS)} cases passed", flush=True)


if __name__ == "__main__":
    main()
