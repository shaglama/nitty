# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Check title and focus ownership against shared stimuli and real X11 focus."""

import subprocess
import sys

from ownership_run import check, command, eventually, expect, read_log, records, run_cases, wrapper
from layout_run import submitted_frames
from title_focus_cases import CASES, GAIN, LOSS


def check_case(directory, binary, driver, case):
    check(directory, binary, driver, case)
    host = read_log(directory / "driver.trace")
    if case is CASES["title-ownership"]:
        tabs = {(active, labels) for _, (mode, active, labels, _) in submitted_frames(host)
                if mode == "tabs"}
        expect("tab labels follow their pane's current title",
               {(73, ("left-new", "right-new")), (74, ("left-new", "right")),
                (73, ("left", "right"))} <= tabs, True)
    if case is CASES["mode-enable-and-close"]:
        close = host.index("event close")
        operations = [line for line in host[close + 1:] if line.startswith(("route ", "write "))]
        expect("close-triggered loss before PTY release",
               operations[:3], ["route write 73", f"write {LOSS} 3", "route close 73"])


PEER = """
import os
from pathlib import Path
import select
import tty

side = Path("left")
try:
    side.mkdir()
except FileExistsError:
    side = Path("right")
    side.mkdir()
tty.setraw(0)
with (side / "input").open("ab", buffering=0) as received:
    while True:
        request = side / "request"
        if request.exists():
            os.write(1, request.read_bytes())
            request.unlink()
        if select.select([0], [], [], 0.01)[0]:
            data = os.read(0, 64)
            if not data:
                break
            received.write(data)
"""


def production(directory, binary, driver, probe):
    directory.mkdir()
    trace = directory / "driver.trace"
    launch = wrapper(directory / "launch", driver, ("--trace", sys.executable, "-B", "-c", PEER),
                     cwd=directory)

    def x(operation, title, *args):
        command(probe, operation, title, *args, cwd=directory, timeout=3)

    def observe(prefix, expected):
        eventually(lambda: expected in records(read_log(trace), prefix), f"{prefix}{expected}")

    def output_contains(expected):
        def received():
            return expected.hex() in "".join(records(read_log(trace), "event output "))
        eventually(received, f"PTY output {expected!r}")

    def input_is(side, expected):
        path = directory / side / "input"
        eventually(lambda: path.is_file() and path.read_bytes().hex() == expected, f"{side} input {expected}")

    def peer(side, data):
        request = directory / side / "request"
        staging = request.with_suffix(".tmp")
        staging.write_bytes(data)
        staging.rename(request)
        eventually(lambda: not request.exists(), f"{side} wrote the controls")

    with (directory / "session.trace").open("w") as log:
        with subprocess.Popen([binary, launch, "500"], cwd=directory, stdout=log,
                              stderr=subprocess.PIPE, text=True) as session:
            try:
                input_is("left", "")
                x("focus", "Nitty")
                observe("event ", "window-focus 1")
                peer("left", b"\x1b[?1004h\x1b[22;0t\x1b]0;temporary\x07")
                x("find", "temporary")
                peer("left", b"\x1b[23;0t")
                x("find", "Nitty")
                peer("left", b"\x1b]0;left\x07\x1b[22;0t\x1b]0;left-new\x07")
                x("shortcut", "left-new", "t")
                input_is("right", "")
                right_setup = b"\x1b[?1004h\x1b]0;right\x07\x1b[22;0t\x1b]0;right-new\x07"
                peer("right", right_setup)
                output_contains(right_setup)
                x("shortcut", "left-new", "s")
                observe("route resize ", "74")
                x("shortcut", "left-new", "f")
                x("find", "right-new")
                input_is("left", LOSS)
                input_is("right", GAIN)
                peer("right", b"\x1b[23;0t")
                x("find", "right")
                x("blur", "right")
                input_is("right", GAIN + LOSS)
                x("focus", "right")
                input_is("right", GAIN + LOSS + GAIN)
                x("shortcut", "right", "f")
                input_is("right", GAIN + LOSS + GAIN + LOSS)
                input_is("left", LOSS + GAIN)
                peer("left", b"\x1b[23;0t\x1b[?1004l")
                x("close", "left")
                expect("production status and stderr", (session.wait(timeout=5), session.stderr.read()), (0, ""))
            finally:
                if session.poll() is None:
                    session.terminate()
                    session.wait(timeout=3)
    host = read_log(trace)
    expect("focus writes in PTY route order",
           tuple(zip(records(host, "route write "), records(host, "write "), strict=True)),
           (("73", f"{LOSS} 3"), ("74", f"{GAIN} 3"), ("74", f"{LOSS} 3"),
            ("74", f"{GAIN} 3"), ("74", f"{LOSS} 3"), ("73", f"{GAIN} 3")))
    print(f"{binary.name} production titles and focus passed", flush=True)


if __name__ == "__main__":
    run_cases(__doc__, "title-focus", CASES, check_case, production)
