# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Run the unchanged replacement-host gate and check a real X11 shell."""

import argparse
from contextlib import contextmanager, nullcontext
import os
import secrets
import select
import struct
import subprocess
import sys
from time import monotonic, sleep

from launch import NITTY, build, workspace, wrapper
from check import records

TITLE = "Nitty Ω"
RESIZED = b"SIZE:4 12\r\n"
DA = b"\x1b[?63;22c"
PASTE = b"abcdefghijklmnopqrstuvwxyz" * 3
BRACKETED = b"\x1b[200~" + PASTE + b"\x1b[201~"
RAW_INPUT = b"\x03" + BRACKETED


def eventually(predicate, description, timeout=3):
    until = monotonic() + timeout
    while monotonic() < until:
        result = predicate()
        if result:
            return result
        sleep(0.01)
    raise AssertionError(f"timed out waiting for {description}")


def read_log(path):
    return path.read_text().splitlines() if path.exists() else []


def terminfo_program(program, database):
    if database is None:
        return program
    # Apply the test profile after the production PTY sets its xterm default.
    return ("env", "TERM=nitty", f"TERMINFO={database}", *program)


def shell(directory, binary, driver, probe, *, terminfo=None):
    directory.mkdir()
    shell_cwd = directory / "shell-cwd"
    shell_cwd.mkdir()
    setup = (
        'stty -echo; test -t 0 && test -t 1 && test -t 2 && '
        'test "$PTY_PROBE" = "hello world" && test "${PWD##*/}" = shell-cwd && '
        'printf "START:%s:" "$TERM" && stty size; exec /bin/sh -i'
    )
    program = terminfo_program(("/bin/sh", "-c", setup), terminfo)
    term = "xterm" if terminfo is None else "nitty"
    start = f"START:{term}:2 8\r\n".encode("ascii")
    launch = wrapper(directory / "launch-driver", driver, ("--trace", *program),
                     {"PS1": "", "PS2": "", "ENV": "", "LC_ALL": "C.UTF-8",
                      "PTY_PROBE": "hello world", "COLORTERM": "should-be-removed"},
                     shell_cwd)
    trace = directory / "driver.trace"
    transcript = directory / "session.trace"
    xlog = directory / "window.trace"

    def output():
        return b"".join(bytes.fromhex(line.removeprefix("output "))
                        for line in records(read_log(trace), "event ")
                        if line.startswith("output "))

    with transcript.open("w") as core, xlog.open("w") as window:
        with subprocess.Popen([binary, launch, "500"], cwd=directory, stdout=core,
                              stderr=subprocess.PIPE, text=True) as session:
            def x(operation, title="Nitty", *args):
                subprocess.run([probe, operation, title, *args], check=True, timeout=3, stdout=window)

            def command(text, title="Nitty"):
                x("paste", title, text)
                x("key", title, "Return")

            try:
                eventually(lambda: start in output(), "startup geometry, TERM and attached stdio")
                x("resize")
                eventually(lambda: "resize 12 4 applied" in records(read_log(trace), "op "), "PTY resize")
                command("printf 'SIZE:'; stty size; test -z \"$COLORTERM\" && printf 'NO-COLORTERM\\n'; "
                        "printf '\\033[2J\\033[H\\033[44mA\\033[48;2;18;52;86mB\\033[0m"
                        "\\033]2;Nitty Ω\\007'")
                eventually(lambda: RESIZED in output(), "shell observing the resized PTY")
                x("key", TITLE, "KP_Enter")
                eventually(lambda: any(line.startswith("frame accepted 12 4 ")
                                       for line in read_log(trace)), "accepted resized frame")
                eventually(lambda: subprocess.run([probe, "pixels", TITLE], stdout=window,
                                                   timeout=3).returncode == 0,
                           "X11 indexed blue and direct RGB pixels")
                command("stty raw -echo; printf '\\033[c'; dd bs=1 count=9 of=da.bin 2>/dev/null; "
                        "stty sane -echo; printf '\\nDA-DONE\\n'", TITLE)
                eventually(lambda: b"DA-DONE" in output(), "shell receiving DA reply")
                command("stty raw -echo; printf '\\033[?2004hPASTE-READY'; "
                        "dd bs=1 count=91 of=paste.bin 2>/dev/null; stty sane -echo; "
                        "printf '\\033[?2004l\\nPASTE-DONE\\n'", TITLE)
                eventually(lambda: b"PASTE-READY" in output(), "bracketed paste mode")
                x("control", TITLE, "c")
                x("paste", TITLE, PASTE.decode())
                eventually(lambda: b"PASTE-DONE" in output(), "shell receiving bracketed paste")
                x("key", TITLE, "p")
                command("rintf 'FINISHED\\n'; exit 7", TITLE)
                assert session.wait(timeout=3) == 0
                assert session.stderr.read() == ""
            finally:
                if session.poll() is None:
                    session.terminate()
                    session.wait(timeout=3)

    assert (shell_cwd / "da.bin").read_bytes() == DA
    assert (shell_cwd / "paste.bin").read_bytes() == RAW_INPUT
    assert b"FINISHED\r\n" in output() and b"NO-COLORTERM\r\n" in output()
    host = read_log(trace)
    events = records(host, "event ")
    assert events.count("end normal") == 1 and events.count("exit 7") == 1
    assert events.count("key 1 0") == 4 and events.count("text 70") == 1
    assert events.count("key 1114146 0") == 1
    assert events.count("key 99 2") == 1
    assert any(a == "1" and b == "2" for a, b in
               zip(records(host, "paste flags "), records(host, "paste flags ")[1:]))
    assert "78 105 116 116 121 32 937" in records(host, "title ")
    assert "op palette" in host and "op resize 12 4 applied" in host
    assert any(line.startswith("window 144x88 indexed 000080 direct 123456")
               for line in read_log(xlog))
    core = read_log(transcript)
    assert records(core, "session ") == ("closed",)
    assert records(core, "output ") == ("normal",)
    assert records(core, "child exit ") == ("7",)
    assert "input unsupported" not in core
    accepted = b"".join(bytes.fromhex(data)[:int(size)]
                        for data, size in map(str.split, records(host, "write ")))
    assert RAW_INPUT in accepted and DA in accepted and b"printf 'FINISHED" in accepted
    frames = [bytes.fromhex(data) for data in records(host, "frame_bytes ")]
    assert any(struct.unpack_from("<2q", data) == (12, 4) for data in frames)
    print(f"{binary.name} shell: TERM, geometry, colors, Unicode title, DA, paste and exit passed",
          flush=True)


@contextmanager
def xvfb(directory):
    # Use a private MIT cookie and the server's displayfd ready notification.
    # TCP is off; the X server still needs its standard local socket and lock.
    auth = directory / "Xauthority"
    fields = (b"", b"", b"MIT-MAGIC-COOKIE-1", secrets.token_bytes(16))
    auth.write_bytes(struct.pack("!H", 65535) + b"".join(
        struct.pack("!H", len(field)) + field for field in fields))
    auth.chmod(0o600)
    read_fd, write_fd = os.pipe()
    with (directory / "xvfb.log").open("w") as log, os.fdopen(read_fd, "rb") as ready:
        try:
            server = subprocess.Popen(
                ["Xvfb", "-displayfd", str(write_fd), "-auth", auth, "-nolisten", "tcp",
                 "-screen", "0", "640x480x24", "-extension", "GLX"],
                pass_fds=(write_fd,), stdout=log, stderr=log)
        finally:
            os.close(write_fd)
        try:
            if not select.select([ready], [], [], 5)[0]:
                raise AssertionError(f"Xvfb did not become ready. See {log.name}")
            display = ready.readline().strip()
            if not display.isdigit():
                raise AssertionError(f"Xvfb failed to start. See {log.name}")
            os.environ.update(DISPLAY=":" + display.decode(), XAUTHORITY=str(auth))
            yield
        finally:
            server.terminate()
            server.wait(timeout=5)
            auth.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=("contract", "shell"))
    parser.add_argument("--xvfb", action="store_true", help="start a private local X11 test display")
    parser.add_argument("--headless-contract", action="store_true",
                        help="run contract fixtures with an image surface and real PTY")
    args = parser.parse_args()
    if args.headless_contract and (args.xvfb or args.only == "shell"):
        parser.error("--headless-contract runs only the contract gate without X11")
    if args.headless_contract:
        args.only = "contract"
    if not args.headless_contract and not args.xvfb and not os.environ.get("DISPLAY"):
        parser.error("run against a dedicated X11 display, for example using xvfb-run")
    directory = workspace("nitty-real-check-")
    print(f"Transcripts {directory}", flush=True)
    driver, binaries = build(directory, ("O0", "O2"), args.only != "contract")
    with xvfb(directory) if args.xvfb else nullcontext():
        if args.only != "shell":
            mode = "--headless-contract" if args.headless_contract else "--contract"
            adapter = wrapper(directory / "contract-driver", driver, (mode,))
            subprocess.run([sys.executable, "-B", NITTY / "fake/check.py", "--driver", adapter], check=True)
        if args.only != "contract":
            for level, binary in binaries.items():
                shell(directory / level, binary, driver, directory / "xprobe")


if __name__ == "__main__":
    main()
