# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Run the same multi-session contract cases against fake or Linux drivers."""

import argparse
from contextlib import nullcontext
import os
from pathlib import Path
import struct
import subprocess
import sys

NITTY = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(NITTY / "real"), str(NITTY / "fake")]
from check import EVENT_IDS, PIN, command, expect, records
from check_shell import eventually, read_log, xvfb
from launch import build, workspace, wrapper
from ownership_cases import CASES
from session_run import build_fake, build_session, verify_tools


def check(directory, binary, driver, case):
    directory.mkdir()
    (directory / "scenario").write_text(case.script)
    result = subprocess.run([binary, driver, "500"], cwd=directory, timeout=5,
                            text=True, capture_output=True)
    (directory / "session.trace").write_text(result.stdout + result.stderr)
    expect("status and stderr", (result.returncode, result.stderr), (0, ""))
    core = result.stdout.splitlines()
    host = (directory / "driver.trace").read_text().splitlines()

    def handles(op):
        return tuple(map(int, records(host, f"route {op} ")))

    expect("session outcome", records(core, "session "), (case.outcome,))
    expect("output endings", records(core, "output "), case.endings)
    expect("ordered event delivery", records(core, "seen "),
           tuple(EVENT_IDS[event.split()[0]] for event in records(host, "event ")))
    expect("creation and activation drops",
           tuple(line.split(" dropped ", 1)[1] for line in core
                 if line.startswith(("creation dropped ", "activation dropped "))), case.drops)
    expect("titles", tuple(title.strip() for title in records(host, "title")), case.titles)
    writes = tuple(data.split() for data in records(host, "write "))
    offers = tuple(data for data, _ in writes)
    expect("offers by PTY", tuple(zip(handles("write"), offers, strict=True)), case.writes)
    expect("accepted prefixes", tuple(int(size) for _, size in writes),
           case.prefixes or tuple(len(data) // 2 for _, data in case.writes))
    sizes = (tuple(map(int, outcome.split()[:2])) for outcome in records(host, "op resize "))
    expect("geometry by PTY", tuple((handle, *size) for handle, size in
                                   zip(handles("resize"), sizes, strict=True)), case.sizes)
    expect("activation order", handles("select"), case.selections)
    expect("PTY close order", handles("close"), case.closes)
    if case.outcome == "closed":
        expect("closed all spawned PTYs exactly once", sorted(handles("spawn")), sorted(case.closes))
        expect("window closed after PTYs", records(host, "op ")[-1], "close display")
    else:
        expect("both PTYs spawned before loss", handles("spawn"), (73, 74))
        expect("Bridge poisoned after loss", records(core, "bridge "), ("poisoned",))
        expect("window loss", core.count("display lost"), 1)
    if case.cells:
        cells = (struct.unpack_from("<q", bytes.fromhex(raw), 9 * 8)[0]
                 for raw in records(host, "frame_bytes "))
        expect("first rendered cell by active handle",
               tuple(zip(handles("frame"), cells, strict=True)), case.cells)


def production(directory, binary, driver, probe):
    """Drive the normal Linux poll loop with two real interactive shells."""
    directory.mkdir()
    trace = directory / "driver.trace"
    core = directory / "session.trace"
    # Preserve the 3.1 geometry oracle through the original v1 handshake.
    launch = wrapper(directory / "launch", driver, ("--trace", "/bin/sh", "-i"),
                     {"PS1": "", "PS2": "", "ENV": "", "NITTY_TEST_V1": "1"}, directory)

    def observe(prefix, expected):
        eventually(lambda: expected in records(read_log(trace), prefix), f"{prefix}{expected}")

    def x(operation, *args):
        command(probe, operation, "Nitty", *args, cwd=directory, timeout=3)

    def shell(text, marker):
        x("paste", text)
        x("key", "Return")
        eventually(lambda: (directory / marker).exists(), marker)

    with core.open("w") as log:
        with subprocess.Popen([binary, launch, "500"], cwd=directory, stdout=log,
                              stderr=subprocess.PIPE, text=True) as session:
            try:
                observe("route spawn ", "73")
                shell('printf "%s" "$$" > first-pid', "first-pid")
                x("shortcut", "t")
                observe("route spawn ", "74")
                x("shortcut", "t")
                eventually(lambda: "creation dropped capacity" in read_log(core), "capacity refusal")
                x("shortcut", "Tab")
                observe("route select ", "74")
                x("resize")
                observe("op resize ", "12 4 applied")
                shell('printf "%s " "$$" > second; stty size >> second; touch measured', "measured")
                x("shortcut", "Tab")
                observe("route select ", "73")
                shell("stty size > first-size; touch first-ready", "first-ready")
                shell("touch exiting; exit 7", "exiting")
                observe("route close ", "73")
                shell('printf "%s" "$$" > survivor; touch survivor-ready', "survivor-ready")
                x("shortcut", "t")
                observe("route spawn ", "75")
                x("close")
                expect("production session status", session.wait(timeout=5), 0)
                expect("production stderr", session.stderr.read(), "")
            finally:
                if session.poll() is None:
                    session.terminate()
                    session.wait(timeout=3)
    first = (directory / "first-pid").read_text()
    second, *size = (directory / "second").read_text().split()
    expect("second shell size", size, ["4", "12"])
    expect("inactive first shell preserved its size", (directory / "first-size").read_text(), "2 8\n")
    expect("distinct child processes", second != first and first.isdigit() and second.isdigit(), True)
    expect("fallback input reached the survivor", (directory / "survivor").read_text(), second)
    expect("only pane 74 received resize", records(read_log(trace), "route resize "), ("74",))
    expect("three PTYs each closed once", records(read_log(trace), "route close "), ("73", "74", "75"))
    expect("one normal end and two cancellations", records(read_log(core), "output "),
           ("normal", "cancelled", "cancelled"))
    expect("first child exit code", records(read_log(core), "child exit "), ("7",))
    print(f"{binary.name} production poll passed", flush=True)


def run_cases(description, name, cases, check_case, production_check):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--driver", choices=("fake", "headless", "native"), default="fake")
    parser.add_argument("--xvfb", action="store_true", help="start a private X11 display for native mode")
    args = parser.parse_args()
    if args.xvfb and args.driver != "native":
        parser.error("--xvfb needs --driver native")
    if args.driver == "native" and not (args.xvfb or os.environ.get("DISPLAY")):
        parser.error("native mode needs --xvfb or a dedicated X11 DISPLAY")
    directory = workspace(f"nitty-{name}-")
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
            for case_name, case in cases.items():
                check_case(directory / f"{level}-{case_name}", binary, driver, case)
            print(f"{args.driver} -{level} {len(cases)} cases passed", flush=True)
            if args.driver == "native":
                production_check(directory / f"{level}-production", binary, host, directory / "xprobe")


if __name__ == "__main__":
    run_cases(__doc__, "ownership", CASES, check, production)
