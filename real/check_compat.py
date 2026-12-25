# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Drive Bash, less and Vim through the production host on a dedicated X11 display."""

import argparse
from contextlib import contextmanager, nullcontext
import os
import shutil
import struct
import subprocess
from time import monotonic

from check_shell import eventually, read_log, terminfo_program, xvfb
from launch import build, workspace, wrapper
from check import records

STARTUP_QUIET_SECONDS = 0.200


class Terminal:
    def __init__(self, trace, probe, log):
        self.trace = trace
        self.probe = probe
        self.log = log

    def x(self, action, *args):
        subprocess.run([self.probe, action, "Nitty", *args], check=True, timeout=3,
                       stdout=self.log, cwd=self.trace.parent)

    def keys(self, *keys):
        for key in keys:
            self.x("key", key)

    def wait_for_quiet_screen(self):
        previous = None
        quiet_since = monotonic()

        def quiet():
            nonlocal previous, quiet_since
            trace = read_log(self.trace)
            activity = (len(records(trace, "event output ")), len(records(trace, "frame_bytes ")))
            now = monotonic()
            if activity != previous:
                previous, quiet_since = activity, now
            return now - quiet_since >= STARTUP_QUIET_SECONDS

        eventually(quiet, f"{STARTUP_QUIET_SECONDS:.3f} s without child output or frame submissions")

    def output(self):
        events = records(read_log(self.trace), "event output ")
        return b"".join(bytes.fromhex(value) for value in events)

    def input(self):
        writes = map(str.split, records(read_log(self.trace), "write "))
        return b"".join(bytes.fromhex(data)[:int(size)] for data, size in writes)

    def frame(self):
        frames = records(read_log(self.trace), "frame_bytes ")
        if not frames:
            return b""
        data = bytes.fromhex(frames[-1])
        return data if struct.unpack_from("<2q", data) == (12, 4) else b""

    def row(self, row):
        data = self.frame()
        if not data:
            return ""
        return "".join(chr(struct.unpack_from("<Q", data, (9 + i * 6) * 8)[0])
                       for i in range(row * 12, (row + 1) * 12))

    def cursor(self):
        data = self.frame()
        return struct.unpack_from("<2q", data, 16) if data else None


@contextmanager
def terminal(directory, binary, driver, probe, program, env=None, *, terminfo=None):
    launch = wrapper(directory / "launch-driver", driver,
                     ("--trace", *terminfo_program(program, terminfo)),
                     {"LC_ALL": "C.UTF-8", **(env or {})}, directory)
    trace = directory / "driver.trace"
    with (directory / "session.trace").open("w") as core, (directory / "window.trace").open("w") as log:
        with subprocess.Popen([binary, launch, "500"], cwd=directory, stdout=core,
                              stderr=subprocess.PIPE, text=True) as session:
            try:
                yield Terminal(trace, probe, log)
                assert session.wait(timeout=3) == 0
                assert session.stderr.read() == ""
                events = records(read_log(trace), "event ")
                assert events.count("end normal") == events.count("exit 0") == 1
                assert "input unsupported" not in read_log(directory / "session.trace")
            finally:
                if session.poll() is None:
                    session.terminate()
                    session.wait(timeout=3)


def readline(directory, binary, driver, probe, program, *, terminfo=None):
    directory.mkdir()
    env = {"PS1": "BASH-READY> ", "PS2": "", "INPUTRC": "/dev/null", "HISTFILE": "/dev/null",
           "PROMPT_COMMAND": "", "BASH_ENV": ""}
    with terminal(directory, binary, driver, probe,
                  (program, "--noprofile", "--norc", "-i"), env, terminfo=terminfo) as term:
        eventually(lambda: b"BASH-READY> " in term.output(), "Bash prompt")
        term.wait_for_quiet_screen()
        term.x("paste", 'printf "READLINE:%s\\n" ac')
        term.keys("Left", "b", "Return")
        eventually(lambda: term.output().count(b"READLINE:abc\r\n") == 1, "Readline insertion")
        term.keys("Up", "Return")
        eventually(lambda: term.output().count(b"READLINE:abc\r\n") == 2, "Readline history recall")
        term.x("paste", "exit")
        term.keys("Return")
        assert b"ac\x1b[201~\x1b[Db\r" in term.input()
        assert b"\x1b[A\r" in term.input()


def pager(directory, binary, driver, probe, program, *, terminfo=None):
    directory.mkdir()
    (directory / "lines.txt").write_text("".join(f"L{i:02}\n" for i in range(30)))
    env = {"LESS": "", "LESSOPEN": "", "LESSCLOSE": "", "LESSHISTFILE": "-",
           "LESSKEY": "/dev/null", "LESSKEYIN": "/dev/null"}
    with terminal(directory, binary, driver, probe, (program, "lines.txt"), env,
                  terminfo=terminfo) as term:
        # Let less finish its initial two-row draw before sending SIGWINCH.
        eventually(lambda: b"L00" in term.output(), "less initial draw")
        term.wait_for_quiet_screen()
        term.x("resize")
        eventually(lambda: all(term.row(row).startswith(f"L{row:02}") for row in range(3)),
                   "less repaint of all three content rows after resize")
        term.wait_for_quiet_screen()
        term.keys("Down")
        eventually(lambda: term.row(0).startswith("L01"), "less one-line scroll")
        term.keys("q")
        eventually(lambda: term.input() == b"\x1bOBq", "less application Down and quit bytes")


def editor(directory, binary, driver, probe, program, *, terminfo=None):
    directory.mkdir()
    path = directory / "edit.txt"
    path.write_text("ac\n")
    with terminal(directory, binary, driver, probe,
                  (program, "-Nu", "NONE", "-i", "NONE", "-n",
                   "-c", "set noshowmode noshowcmd shortmess+=F", "edit.txt"),
                  {"VIMINIT": "", "EXINIT": ""}, terminfo=terminfo) as term:
        term.x("resize")
        eventually(lambda: term.row(0).startswith("ac"), "Vim buffer")
        eventually(lambda: all(seq in term.output() for seq in (b"\x1b[?1h", b"\x1b=")),
                   "Vim requesting application cursor and keypad modes")
        term.wait_for_quiet_screen()
        term.keys("End", "i", "b", "KP_Enter", "z")
        eventually(lambda: term.row(0).startswith("ab") and term.row(1).startswith("zc"),
                   "Vim inserted a line break with keypad Enter")
        term.keys("Escape")
        eventually(lambda: term.cursor() == (1, 0), "Vim left Insert mode")
        term.x("shift", "z")
        term.x("shift", "z")
        eventually(lambda: path.read_bytes() == b"ab\nzc\n", "Vim saved edited buffer")
        assert b"\x1bOFib\x1bOMz\x1bZZ" in term.input()


def run(directory, driver, binaries, probe, programs, *, terminfo=None):
    failures = []
    for level, binary in binaries.items():
        for case, program in zip((readline, pager, editor), programs):
            label = f"-{level} {program}: {case.__name__}"
            try:
                case(directory / f"{level}-{case.__name__}", binary, driver, probe, program,
                     terminfo=terminfo)
            except AssertionError as failure:
                failures.append(f"{label} failed: {failure}")
            else:
                print(f"{label} passed", flush=True)
    if failures:
        raise AssertionError("\n".join(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xvfb", action="store_true", help="start a private local X11 test display")
    args = parser.parse_args()
    if not args.xvfb and not os.environ.get("DISPLAY"):
        parser.error("run against a dedicated X11 display or pass --xvfb")
    programs = [shutil.which(name) for name in ("bash", "less", "vim")]
    if not all(programs):
        parser.error("Bash, less and Vim are required")
    directory = workspace("nitty-compat-")
    print(f"Transcripts {directory}", flush=True)
    driver, binaries = build(directory, ("O0", "O2"), build_probe=True)
    with xvfb(directory) if args.xvfb else nullcontext():
        run(directory, driver, binaries, directory / "xprobe", programs)


if __name__ == "__main__":
    main()
