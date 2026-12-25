# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Run the copy-mode fixtures and verify CLIPBOARD with an independent X11 client."""

from contextlib import contextmanager
import select
import subprocess
import sys

from copy_cases import CASES
from ownership_run import command, eventually, expect, read_log, records, run_cases, wrapper


def check_case(directory, binary, driver, case):
    directory.mkdir()
    script = directory / "scenario"
    script.write_text(case.script + "close\n")
    if case.config is not None:
        config = directory / "config"
        config.write_bytes(case.config)
        settings = {"NITTY_CONFIG_PATH": str(config)}
        if case.profile:
            settings["NITTY_CONFIG_PROFILE"] = case.profile
        driver = wrapper(directory / "launch", driver, env=settings)
    result = subprocess.run([binary, driver, "500"], cwd=directory, timeout=5,
                            text=True, capture_output=True)
    (directory / "session.trace").write_text(result.stdout + result.stderr)
    expect(f"{directory.name} status and stderr", (result.returncode, result.stderr), (0, ""))
    trace = (directory / "driver.trace").read_text().splitlines()
    expect("copy mode transitions", records(trace, "copy "), case.transitions)
    expect("clipboard submissions", tuple(x for x in records(trace, "clipboard CLIPBOARD ")
                                          if " close " not in x), case.clipboard)
    if case.config == b"user_copy = off\n":
        expect("disabled shortcut goes through ordinary key routing", records(trace, "event key "),
               ("120 3",))
    expect("writes to child", records(trace, "write "), case.writes)
    expect("closed session", records(result.stdout.splitlines(), "session "), ("closed",))


PEER = r"""
import os
import select
import tty
from pathlib import Path

tty.setraw(0)
os.write(1, b"abc\r\nxyz")
with Path("child-input").open("wb", buffering=0) as received:
    while True:
        if Path("overwrite").exists():
            Path("overwrite").unlink()
            os.write(1, b"\x1b[HNEW")
        readable, _, _ = select.select([0], [], [], 0.01)
        if readable:
            data = os.read(0, 64)
            if not data:
                break
            received.write(data)
"""


@contextmanager
def owner(probe, *args):
    with subprocess.Popen([probe, *args], stdout=subprocess.PIPE, text=True) as process:
        try:
            assert select.select([process.stdout], [], [], 2)[0], "selection peer never became ready"
            expect("selection peer startup", process.stdout.readline(), "ready\n")
            yield
        finally:
            process.terminate()
            process.wait(timeout=2)


def production(directory, binary, driver, probe):
    directory.mkdir()
    with owner(probe, "own-selection", "PRIMARY", "primary stays"):
        for manager in (False, True):
            run = directory / ("manager" if manager else "no-manager")
            run.mkdir()
            launch = wrapper(run / "launch", driver, ("--trace", sys.executable, "-B", "-c", PEER), cwd=run)
            trace = run / "driver.trace"

            def x(operation, *args):
                command(probe, operation, "Nitty", *args, cwd=run, timeout=3)

            def observe(line):
                eventually(lambda: line in read_log(trace), line)

            def visible_after(output):
                def updated():
                    lines = read_log(trace)
                    if output not in lines:
                        return False
                    return bool(records(lines[lines.index(output) + 1:], "frame accepted "))
                eventually(updated, f"visible frame after {output}")

            def read_selection(name, value):
                eventually(lambda: subprocess.run([probe, "selection-is", name, value],
                                                  timeout=2).returncode == 0,
                           f"independent peer read {name}")

            def selected_pixel():
                eventually(lambda: subprocess.run([probe, "sample", "Nitty", "1", "2", "285586"],
                                                  cwd=run, timeout=2, capture_output=True).returncode == 0,
                           "selected cell background")

            def copy(keys):
                x("shortcut", "x")
                for key in keys:
                    x("key", key)
                x("key", "y")

            with (run / "session.trace").open("w") as log:
                with subprocess.Popen([binary, launch, "500"], cwd=run, stdout=log,
                                      stderr=subprocess.PIPE, text=True) as session:
                    try:
                        visible_after("event output 6162630d0a78797a")
                        x("shortcut", "x")
                        observe("copy enter")
                        x("key", "g")
                        x("key", "v")
                        x("key", "l")
                        x("key", "l")
                        selected_pixel()
                        (run / "overwrite").touch()
                        visible_after("event output 1b5b484e4557")
                        selected_pixel()
                        x("key", "y")
                        read_selection("CLIPBOARD", "abc")
                        copy(("g", "v", "l", "l"))
                        read_selection("CLIPBOARD", "NEW")
                        read_selection("PRIMARY", "primary stays")
                        if manager:
                            with owner(probe, "own-selection", "CLIPBOARD", "other client"):
                                observe("clipboard CLIPBOARD 3 lost")
                                read_selection("CLIPBOARD", "other client")
                            copy(("g", "v", "l", "l"))
                            read_selection("CLIPBOARD", "NEW")
                            with owner(probe, "manage-selection", "CLIPBOARD_MANAGER"):
                                x("close")
                                expect("native process status", session.wait(timeout=5), 0)
                                observe("clipboard CLIPBOARD 3 close handed off")
                                read_selection("CLIPBOARD", "NEW")
                        else:
                            x("close")
                            expect("native process status", session.wait(timeout=5), 0)
                            observe("clipboard CLIPBOARD 3 close no manager")
                            command(probe, "no-owner", "CLIPBOARD", timeout=2)
                        expect("native stderr", session.stderr.read(), "")
                        expect("keys stayed in the window", (run / "child-input").read_bytes(), b"")
                    finally:
                        if session.poll() is None:
                            session.terminate()
                            session.wait(timeout=3)
    print(f"{binary.name} production copy, ownership loss and close handoff passed", flush=True)


if __name__ == "__main__":
    run_cases(__doc__, "copy", CASES, check_case, production)
