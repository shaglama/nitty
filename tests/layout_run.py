# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Replay layout oracles, then drive the production window in native mode."""

import argparse
from contextlib import nullcontext
import os
import struct
import subprocess

from ownership_run import NITTY  # Sets the search paths for the existing runners.
from check import EVENT_IDS, PIN, command, expect, records
from check_shell import eventually, read_log, xvfb
from launch import build, workspace, wrapper
from session_run import build_fake, build_session, verify_tools
from layout_cases import CASES


def words(raw):
    return tuple(word for word, in struct.iter_unpack("<q", raw))


def pane(owner, frame):
    return owner, frame[0], frame[1], chr(frame[9])


def submitted_frames(host):
    """Read legacy and composite submissions in presentation order."""
    active = 0
    for line in host:
        if line.startswith("route frame "):
            active = int(line.split()[-1])
        elif line.startswith("frame_bytes "):
            yield "accepted", ("plain", active, (), (pane(active, words(bytes.fromhex(line.split()[1]))),))
        elif line.startswith("layout_bytes "):
            _, outcome, hex_data = line.split()
            raw = bytes.fromhex(hex_data)
            data = words(raw)
            mode, cols, rows, active = data[:4]
            at = 4
            labels = []
            if mode == 1:
                for _ in range(2):
                    owner, length = data[at:at + 2]
                    if owner:
                        start = (at + 2) * 8
                        label = raw[start:start + min(24, length) * 4].decode("utf-32-le")
                        labels.append(label)
                    at += 14
            else:
                expect("split mode and available width", (mode, cols >= 3), (2, True))
            frames = []
            while at < len(data):
                owner = data[at]
                frame = data[at + 1:]
                expect("pane size follows layout", frame[:2], (cols if mode == 1 else (cols - 1) // 2, rows))
                frames.append(pane(owner, frame))
                at += 8 + 6 * frame[0] * frame[1]
            expect("composite frame length", at, len(data))
            yield outcome, ("tabs" if mode == 1 else "split", active, tuple(labels), tuple(frames))


def check_timing(host):
    submitted = False
    times = []
    for line in host:
        if line.startswith("time poll "):
            submitted = False
        elif line.startswith("time frame "):
            expect("at most one submission per polling batch", submitted, False)
            submitted = True
            times.append(int(line.split()[2]))
    assert all(b - a >= 16_666_667 for a, b in zip(times, times[1:])), times


def check(directory, binary, driver, case):
    directory.mkdir()
    (directory / "scenario").write_text("layout\n" + case.script)
    result = subprocess.run([binary, driver, "500"], cwd=directory, timeout=5,
                            text=True, capture_output=True)
    (directory / "session.trace").write_text(result.stdout + result.stderr)
    expect("status and stderr", (result.returncode, result.stderr), (0, ""))
    core = result.stdout.splitlines()
    host = read_log(directory / "driver.trace")
    expect("ordered event delivery", records(core, "seen "),
           tuple(EVENT_IDS[event.split()[0]] for event in records(host, "event ")))
    expect("session outcome", records(core, "session "), ("closed",))
    expect("each child closed once in order", records(host, "route close "), tuple(map(str, case.closes)))
    expect("output endings", records(core, "output "), case.endings)
    expect("activation order", records(host, "route select "), tuple(map(str, case.selections)))
    sizes = (tuple(map(int, row.split()[:2])) for row in records(host, "op resize "))
    writes = (line.split()[0] for line in records(host, "write "))
    expect("resize order and geometry", tuple((int(handle), *size) for handle, size in
           zip(records(host, "route resize "), sizes, strict=True)), case.sizes)
    expect("input routing", tuple((int(handle), data) for handle, data in
           zip(records(host, "route write "), writes, strict=True)), case.writes)
    expect("composited frames", tuple(submitted_frames(host)),
           tuple(("dropped" if index in case.dropped_frames else "accepted", frame)
                 for index, frame in enumerate(case.frames)))
    check_timing(host)


def production(directory, binary, driver, probe):
    directory.mkdir()
    trace = directory / "driver.trace"
    launch = wrapper(directory / "launch", driver, ("--trace", "/bin/sh", "-i"),
                     {"PS1": "", "PS2": "", "ENV": ""}, directory)

    def x(op, *args):
        return subprocess.run([probe, op, "Nitty", *args], cwd=directory, timeout=3,
                              capture_output=True, text=True)

    def send(op, *args):
        result = x(op, *args)
        expect(f"XTest {op}", result.returncode, 0)

    def observe(prefix, expected):
        eventually(lambda: expected in records(read_log(trace), prefix), f"{prefix}{expected}")

    def shell(text, ready):
        send("paste", text)
        send("key", "Return")
        eventually(lambda: (directory / ready).exists(), ready)

    def sample(*points):
        for point in points:
            eventually(lambda: x("sample", *point).returncode == 0, f"pixel {point}")

    with (directory / "session.trace").open("w") as log:
        with subprocess.Popen([binary, launch, "500"], cwd=directory, stdout=log,
                              stderr=subprocess.PIPE, text=True) as session:
            try:
                observe("route spawn ", "73")
                send("shortcut", "t")
                observe("route spawn ", "74")
                sample(("1", "1", "394655"), ("49", "1", "242a32"))
                send("shortcut", "s")
                observe("route resize ", "74")
                shell(r"side=left; stty size > left-size; printf '\033[?25l\033[3J\033[2J\033[H\033[44mL\033[0m'; touch left", "left")
                send("shortcut", "f")
                observe("route select ", "74")
                shell(r"side=right; stty size > right-size; printf '\033[?25l\033[3J\033[2J\033[H\033[41mR\033[0m'; touch right", "right")
                sample(("1", "1", "000080"), ("47", "1", "586575"), ("61", "1", "800000"))
                send("shortcut", "s")
                sample(("1", "1", "242a32"), ("1", "23", "800000"))
                send("shortcut", "Tab")
                observe("route select ", "73")
                sample(("1", "1", "394655"), ("1", "23", "000080"))
                shell('test "$side" = left && stty size > tab-size && touch verified', "verified")
                send("close")
                expect("native session status", session.wait(timeout=5), 0)
                expect("native stderr", session.stderr.read(), "")
            finally:
                if session.poll() is None:
                    session.terminate()
                    session.wait(timeout=3)
    for name, size in (("left", "2 3\n"), ("right", "2 3\n"), ("tab", "2 8\n")):
        expect(f"{name} shell geometry", (directory / f"{name}-size").read_text(), size)
    print(f"{binary.name} production layout passed", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--driver", choices=("fake", "headless", "native"), default="fake")
    parser.add_argument("--xvfb", action="store_true")
    args = parser.parse_args()
    if args.xvfb and args.driver != "native":
        parser.error("--xvfb needs --driver native")
    if args.driver == "native" and not (args.xvfb or os.environ.get("DISPLAY")):
        parser.error("native mode needs --xvfb or a dedicated X11 DISPLAY")
    directory = workspace("nitty-layout-")
    print(f"Transcripts {directory}", flush=True)
    levels = ("O0", "O2")
    if args.driver == "fake":
        verify_tools()
        driver = build_fake(directory)
        ir = directory / "session.ll"
        command(PIN / "npkc", NITTY / "tests/session_entry.npk", "-o", ir)
        binaries = {level: build_session(directory, ir, level) for level in levels}
    else:
        host, binaries = build(directory, levels, build_probe=args.driver == "native")
    with xvfb(directory) if args.xvfb else nullcontext():
        if args.driver != "fake":
            flag = "--headless-contract" if args.driver == "headless" else "--contract"
            driver = wrapper(directory / "launch-driver", host, (flag,))
        for level, binary in binaries.items():
            for name, case in CASES.items():
                check(directory / f"{level}-{name}", binary, driver, case)
            print(f"{args.driver} -{level} {len(CASES)} cases passed", flush=True)
            if args.driver == "native":
                production(directory / f"{level}-production", binary, host, directory / "xprobe")


if __name__ == "__main__":
    main()
