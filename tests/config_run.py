# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Check configuration refusals and exact settings, then optionally the X11 window."""

import argparse
from contextlib import nullcontext
import os
import subprocess

from ownership_run import NITTY  # Set up imports for the existing runners.
from check import PIN, command, expect, records
from check_shell import eventually, read_log, xvfb
from config_cases import CASES, NATIVE, NATIVE_COMMAND
from launch import build, workspace, wrapper
from session_run import build_fake, build_session, verify_tools

CUBE = (0, 95, 135, 175, 215, 255)
EXTENDED = tuple(r << 16 | g << 8 | b for r in CUBE for g in CUBE for b in CUBE)
EXTENDED += tuple(n * 0x010101 for n in range(8, 239, 10))


def fake_case(directory, binary, driver, case):
    directory.mkdir()
    path = directory / "nitty.conf"
    env = {}
    if case.config is not None:
        path.write_bytes(case.config)
    if case.config is not None or case.missing:
        env["NITTY_CONFIG_PATH"] = str(path)
    if case.profile is not None:
        env["NITTY_CONFIG_PROFILE"] = case.profile
    (directory / "scenario").write_text("config-test\nafter 30000000\nclose\n")
    launch = wrapper(directory / "launch", driver, env=env)
    result = subprocess.run([binary, launch, "500"], cwd=directory, timeout=5,
                            text=True, capture_output=True)
    (directory / "session.trace").write_text(result.stdout + result.stderr)
    host = read_log(directory / "driver.trace")
    if case.diagnostic:
        expect("configuration refusal", (result.returncode, result.stderr),
               (20, f"config: {case.diagnostic}\n"))
        expect("refused before apply, display and spawn", host, ["op version accepted"])
        return

    expect("configuration accepted", (result.returncode, result.stderr), (0, ""))
    expect("session closed", records(result.stdout.splitlines(), "session "), ("closed",))
    width, height = case.size
    ops = records(host, "op ")
    expect("initial window and PTY size", ops[:3],
           ("version accepted", f"open {width} {height}", f"spawn {width} {height}"))
    projection = records(host, "config spawn ")
    if env:
        program, args, cwd = case.spawn or (None, None, None)
        if args is not None:
            args = args.replace(b"\t", b"\0")
        sent = tuple(f"{len(field)}:{field.hex()}" if field is not None else "-1:"
                     for field in (program, args, cwd))
        expect("selected spawn fields", projection, (" ".join(sent),))
    else:
        expect("no configuration transfer", projection, ())
    colors, = records(host, "palette values ")
    expect("16 configured colors and default pair, with extended colors preserved",
           tuple(int(value, 16) for value in colors.split()),
           (*case.palette[:16], *EXTENDED, *case.palette[16:]))


def production(directory, binary, driver, probe):
    directory.mkdir()
    cwd = directory / "profile cwd"
    cwd.mkdir()
    (cwd / "probe.sh").write_text(NATIVE_COMMAND)
    config = directory / "nitty.conf"
    config.write_text(NATIVE)
    launch = wrapper(directory / "launch", driver, ("--trace", "/bin/false"),
                     {"NITTY_CONFIG_PATH": str(config), "NITTY_CONFIG_PROFILE": "check"}, directory)
    trace = directory / "driver.trace"
    with (directory / "session.trace").open("w") as core:
        with subprocess.Popen([binary, launch, "500"], cwd=directory, stdout=core,
                              stderr=subprocess.PIPE, text=True) as session:
            def x(operation, *args):
                return subprocess.run([probe, operation, "Configured", *args], cwd=directory, timeout=3,
                                      capture_output=True).returncode == 0

            try:
                eventually(lambda: (cwd / "profile-ok").is_file(), "configured program, argv, cwd, TERM and PTY geometry")
                eventually(lambda: "10 4" in records(read_log(trace), "op spawn "), "configured spawn")
                eventually(lambda: x("size", "120", "88"), "configured X11 window geometry")
                for cell, color in ((1, "345678"), (13, "abcdef"), (25, "123456")):
                    eventually(lambda: x("sample", str(cell), "1", color), f"configured pixel {color}")
                assert x("key", "Return")
                expect("child completed after native input", (session.wait(timeout=3), session.stderr.read()), (0, ""))
            finally:
                if session.poll() is None:
                    session.terminate()
                    session.wait(timeout=3)
    expect("configured child exit", records(read_log(directory / "session.trace"), "child exit "), ("0",))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--xvfb", action="store_true")
    args = parser.parse_args()
    if args.native and not args.xvfb and not os.environ.get("DISPLAY"):
        parser.error("native check needs a dedicated X11 display or --xvfb")
    directory = workspace("nitty-config-")
    print(f"Transcripts {directory}", flush=True)
    verify_tools()
    fake = build_fake(directory)
    ir = directory / "fake.ll"
    command(PIN / "npkc", NITTY / "tests/session_entry.npk", "-o", ir)
    levels = ("O0", "O2")
    for level in levels:
        binary = build_session(directory, ir, level)
        for name, case in CASES.items():
            fake_case(directory / f"{level}-{name}", binary, fake, case)
        print(f"-{level} {len(CASES)} configuration fixtures passed", flush=True)
    if args.native or args.xvfb:
        driver, binaries = build(directory, levels, build_probe=True)
        with xvfb(directory) if args.xvfb else nullcontext():
            for level, binary in binaries.items():
                production(directory / f"{level}-native", binary, driver, directory / "xprobe")
                print(f"-{level} native configured window passed", flush=True)


if __name__ == "__main__":
    main()
