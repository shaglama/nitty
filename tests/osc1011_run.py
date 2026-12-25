# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Verify OSC 10/11 on the shared fixture drivers and the production window."""

import subprocess
import sys

from ownership_run import check, command, eventually, expect, read_log, records, run_cases, wrapper
from osc1011_cases import BG_ST, CASES, CONFIG, FG_ST, PAIR, SETS


PEER = r"""
import os
import re
import select
import tty
from pathlib import Path

side = Path("left")
try:
    side.mkdir()
except FileExistsError:
    side = Path("right")
    side.mkdir()
tty.setraw(0)
request = side / "request"
with (side / "input").open("wb", buffering=0) as received:
    while not request.exists():
        select.select([], [], [], 0.01)
    os.write(1, request.read_bytes())
    replies = b""
    while replies.count(b"\x1b\\") < 2:
        data = os.read(0, 64)
        if not data:
            raise SystemExit(1)
        received.write(data)
        replies += data
    swatches = []
    for rgb in re.findall(rb"rgb:([0-9a-f/]+)", replies):
        channels = [str(int(channel, 16) >> 8) for channel in rgb.split(b"/")]
        swatches.append("\x1b[48;2;" + ";".join(channels) + "m ")
    os.write(1, ("\x1b[H" + "".join(swatches) + "\x1b[m").encode("ascii"))
    while data := os.read(0, 64):
        received.write(data)
"""


def profile(directory):
    return {"NITTY_CONFIG_PATH": str(directory / "nitty.conf"), "NITTY_CONFIG_PROFILE": "query"}


def check_case(directory, binary, driver, fixture):
    config, case = fixture
    if config is None:
        check(directory, binary, driver, case)
        return
    settings = directory.parent / (directory.name + "-settings")
    settings.mkdir()
    (settings / "nitty.conf").write_bytes(config)
    check(directory, binary, wrapper(settings / "launch", driver, env=profile(settings)), case)


def production(directory, binary, driver, probe):
    directory.mkdir()
    (directory / "nitty.conf").write_bytes(CONFIG)
    launch = wrapper(directory / "launch", driver, ("--trace", sys.executable, "-B", "-c", PEER),
                     profile(directory), directory)
    trace = directory / "driver.trace"
    expected = FG_ST + BG_ST

    def x(operation, *args):
        command(probe, operation, "Nitty", *args, cwd=directory, timeout=3)

    def input_is(side, data):
        path = directory / side / "input"
        eventually(lambda: path.is_file() and path.read_bytes() == data, f"{side} PTY received {data!r}")

    def peer(side, data):
        request = directory / side / "request"
        staging = request.with_suffix(".tmp")
        staging.write_bytes(data)
        staging.rename(request)

    with (directory / "session.trace").open("w") as log:
        with subprocess.Popen([binary, launch, "500"], cwd=directory, stdout=log,
                              stderr=subprocess.PIPE, text=True) as session:
            try:
                input_is("left", b"")
                x("shortcut", "t")
                input_is("right", b"")
                peer("right", SETS + PAIR)
                input_is("right", expected)
                input_is("left", b"")
                peer("left", PAIR)
                input_is("left", expected)
                # The cursor sits in the third cell after the swatches.
                for column, rgb in ((1, "1234ab"), (13, "00cdff"), (37, "00cdff")):
                    eventually(lambda: subprocess.run(
                        [probe, "sample", "Nitty", str(column), "23", rgb],
                        cwd=directory, capture_output=True, timeout=3,
                    ).returncode == 0, f"configured or reply-derived pixel {column} = {rgb}")
                x("close")
                expect("production status and stderr", (session.wait(timeout=5), session.stderr.read()), (0, ""))
            finally:
                if session.poll() is None:
                    session.terminate()
                    session.wait(timeout=3)
    host = read_log(trace)
    received = {"73": bytearray(), "74": bytearray()}
    routes = records(host, "route write ")
    for handle, offer in zip(routes, records(host, "write "), strict=True):
        data, accepted = offer.split()
        received[handle].extend(bytes.fromhex(data)[:int(accepted)])
    expect("write routes in query order", tuple(dict.fromkeys(routes)), ("74", "73"))
    expect("accepted bytes by route", received, {"73": expected, "74": expected})
    for side in ("left", "right"):
        expect(f"{side} child read exact bytes", (directory / side / "input").read_bytes(), expected)
    print(f"{binary.name} production colour queries passed", flush=True)


if __name__ == "__main__":
    run_cases(__doc__, "osc1011", CASES, check_case, production)
