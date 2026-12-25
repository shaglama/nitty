# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Build and run the frozen Nitpick session with the Linux host driver."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from tempfile import mkdtemp
from time import perf_counter

HERE = Path(__file__).resolve().parent
NITTY = HERE.parent
sys.path[:0] = [str(NITTY / "fake"), str(NITTY / "tests")]
from check import PIN, SDK_HASH, TMP, command
from run import verify_pin

DISPLAY_ENV = ("DISPLAY", "XAUTHORITY", "XMODIFIERS", "LANG", "LC_ALL", "LC_CTYPE",
               "PATH", "HOME", "LOGNAME", "USER", "XDG_CACHE_HOME")


def build(directory, levels, build_probe=False):
    verify_pin()
    for tool in ("opt-20", "llc-20", "ld.lld-20"):
        assert "20.1.8" in command(tool, "--version", capture_output=True, text=True).stdout
    header = PIN / "sdk" / "npkdrv.h"
    if sha256(header.read_bytes()).hexdigest() != SDK_HASH:
        raise SystemExit(f"Unexpected SDK header at {header}")
    # Build the Fontconfig cache outside the Bridge dispatch deadline.
    command("fc-cache")
    driver = directory / "driver"
    flags = command("pkg-config", "--cflags", "--libs", "pangocairo", "cairo-xlib", "x11",
                    capture_output=True, text=True).stdout
    command("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2", "-I", header.parent,
            *(HERE / f"{name}.c" for name in ("driver", "terminal", "window", "adapter")),
            *shlex.split(flags), "-o", driver)
    if build_probe:
        flags = command("pkg-config", "--cflags", "--libs", "x11", "xtst",
                        capture_output=True, text=True).stdout
        command("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2",
                HERE / "xprobe.c", *shlex.split(flags), "-o", directory / "xprobe")
    ir = directory / "session.ll"
    command(PIN / "npkc", NITTY / "tests/session_entry.npk", "-o", ir)
    binaries = {}
    for level in levels:
        started = perf_counter()
        source = ir
        if level == "O2":
            source = directory / "optimized.ll"
            command("opt-20", "-O2", "-S", ir, "-o", source)
        obj = directory / "session.o"
        binary = directory / f"session-{level}"
        command("llc-20", f"-{level}", "-filetype=obj", "-relocation-model=static", source, "-o", obj)
        command("ld.lld-20", "-static", "-o", binary, obj, PIN / "npkrt.o")
        print(f"-{level} session backend {perf_counter() - started:.3f} s", flush=True)
        binaries[level] = binary
    return driver, binaries


def wrapper(path, driver, args=(), env=None, cwd=None):
    # The pin creates an empty driver environment. Quote arguments in a private
    # executable wrapper, then exec so the SDK still sees the supervised PID.
    settings = {name: os.environ[name] for name in DISPLAY_ENV if name in os.environ}
    settings.update(env or {})
    if cwd is not None:
        settings["NITTY_SHELL_CWD"] = str(cwd)
    lines = ["#!/bin/sh", "umask 077"]
    lines.extend(f"export {name}={shlex.quote(value)}" for name, value in settings.items())
    lines.append("exec " + shlex.join([str(driver), *args]))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o700)
    with os.fdopen(fd, "w") as output:
        output.write("\n".join(lines) + "\n")
    return path


def workspace(prefix):
    TMP.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(TMP)
    cache = TMP.parent / "cache"
    cache.mkdir(exist_ok=True)
    os.environ["XDG_CACHE_HOME"] = str(cache)
    return Path(mkdtemp(prefix=prefix, dir=TMP))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--level", choices=("O0", "O2"), default="O2")
    parser.add_argument("--config", type=Path, help="read a local configuration file")
    parser.add_argument("--profile", help="select a named profile from the configuration file")
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--deadline-ms", type=int, default=500)
    parser.add_argument("--env", action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("program", nargs=argparse.REMAINDER, help="optional program and arguments after --")
    args = parser.parse_args()
    if not 4 <= args.deadline_ms <= 60_000:
        parser.error("--deadline-ms must be between 4 and 60000")
    env = {}
    for assignment in args.env:
        name, sep, value = assignment.partition("=")
        if not sep or not re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", name):
            parser.error("--env expects NAME=VALUE")
        if name in ("NITTY_CONFIG_PATH", "NITTY_CONFIG_PROFILE"):
            parser.error("use --config and --profile to select configuration")
        env[name] = value
    if args.config is not None:
        env["NITTY_CONFIG_PATH"] = str(args.config.absolute())
    if args.profile is not None:
        env["NITTY_CONFIG_PROFILE"] = args.profile
    if not env.get("DISPLAY", os.environ.get("DISPLAY")):
        parser.error("an X11 DISPLAY is required")
    directory = workspace("nitty-real-")
    driver, binaries = build(directory, [args.level])
    program = args.program[1:] if args.program[:1] == ["--"] else args.program
    if not program:
        program = [os.environ.get("SHELL") or "/bin/sh", "-i"]
    launch = wrapper(directory / "launch-driver", driver, program, env, args.cwd.resolve())
    binary = binaries[args.level]
    try:
        return subprocess.call([binary, launch, str(args.deadline_ms)], cwd=directory)
    finally:
        launch.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
