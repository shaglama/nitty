# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Compile the candidate terminfo, prove its claims, and check the real shell and apps."""

import argparse
from contextlib import nullcontext
from functools import partial
import json
import os
import re
import shutil
import subprocess
import sys

import check_compat
from check_shell import shell, xvfb
from launch import HERE, NITTY, PIN, build, command, workspace, wrapper
import run
from session_cases import SCENARIOS
from session_run import check
from terminfo_cases import GOLDENS, KEYS

TERM = "nitty"
LEVELS = ("O0", "O2")


def compiled_claims(database):
    result = subprocess.run(
        ["tic", "-x", "-o", database, HERE / "nitty.terminfo"],
        capture_output=True, text=True,
    )
    if result.returncode or result.stderr:
        raise SystemExit(result.stderr.strip() or f"tic exited {result.returncode}")
    inventory = subprocess.check_output(["infocmp", "-1x", "-A", database, TERM], text=True)
    if sorted(path.name for path in database.glob("*/*")) != [TERM]:
        raise SystemExit("Expected one compiled terminfo entry named nitty")
    claims = {}
    for line in inventory.splitlines():
        if not line.startswith("\t"):
            continue
        capability = re.fullmatch(r"\t(\w+)([=#].*)?,", line)
        if not capability:
            raise SystemExit(f"Unexpected compiled capability: {line.strip()}")
        name, value = capability.groups()
        claims[name] = value or ""
    return claims


def evidence_cases():
    return {
        **{kind: {case["name"]: case for case in json.loads((run.TESTS / filename).read_text())
                  if not case.get("exploratory")}
           for kind, filename in (("byte", "golden.json"), ("parser", "parser_golden.json"))},
        "extra": {case["name"]: case for case in GOLDENS},
        "session": SCENARIOS,
        "keys": KEYS,
    }


def verify_claims(claims, cases):
    manifest = {}
    for line in (HERE / "terminfo-evidence.tsv").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        name, value, reference = line.split("\t")
        kind, case = reference.split(":", 1)
        if name in manifest or case not in cases.get(kind, {}):
            raise SystemExit(f"Duplicate or invalid evidence row: {line}")
        if name.startswith("k"):
            if kind not in ("session", "keys"):
                raise SystemExit(f"{name}: key evidence must assert PTY writes")
            expected = {data.decode("ascii").replace("\x1b", r"\E").replace("\x7f", "^?")
                        for data, _ in cases[kind][case].writes}
            if not value.startswith("=") or value[1:] not in expected:
                raise SystemExit(f"{name}: {value} is absent from {reference}'s expected PTY writes")
        manifest[name] = (value, kind, case)

    failures = []
    for name, value in sorted(claims.items()):
        if name not in manifest:
            failures.append(f"{name}: no evidence for {value or 'boolean'}")
        elif value != manifest[name][0]:
            failures.append(f"{name}: compiled {value!r}, expected {manifest[name][0]!r}")
    if failures or not claims:
        raise SystemExit("\n".join(failures) or "No compiled capability claims")

    omitted = sorted(manifest.keys() - claims.keys())
    print(f"{len(claims)} compiled capability claims match the evidence manifest", flush=True)
    print("Covered but omitted: " + (", ".join(omitted) or "none"), flush=True)
    return sorted({manifest[name][1:] for name in claims})


def replay_claims(directory, cases, selected):
    directory.mkdir()
    binaries = run.build(directory)
    elapsed = dict.fromkeys(binaries, 0.0)
    runners = {level: partial(run.execute, binary, elapsed, level)
               for level, binary in binaries.items()}
    failed = 0
    for kind in ("byte", "parser", "extra"):
        fixtures = [cases[kind][name] for source, name in selected if source == kind]
        failed += run.golden_checks(fixtures, runners, directory, "byte" if kind == "byte" else "parser")
    if failed:
        raise SystemExit("Terminfo replay findings; see the diffs and input chunks above")


def session_claims(directory, binaries, cases, selected):
    header = PIN / "sdk" / "npkdrv.h"
    driver = directory / "recording-fake"
    command("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2", "-I", header.parent,
            NITTY / "fake/driver.c", "-o", driver)
    fixtures = [(kind, name) for kind, name in selected if kind in ("session", "keys")]
    for level, binary in binaries.items():
        for kind, name in fixtures:
            check(directory / f"{level}-{name}", binary, driver, name, cases[kind][name])
        print(f"-{level} {len(fixtures)} terminfo session cases passed", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--xvfb", action="store_true", help="start a private local X11 test display")
    mode.add_argument("--claims-only", action="store_true", help="run manifest and replay/session evidence")
    args = parser.parse_args()
    if not (args.claims_only or args.xvfb or os.environ.get("DISPLAY")):
        parser.error("run against a dedicated X11 display or pass --xvfb")
    programs = [shutil.which(name) for name in ("bash", "less", "vim")]
    if not args.claims_only and not all(programs):
        parser.error("Bash, less and Vim are required")

    directory = workspace("nitty-terminfo-")
    print(f"Artifacts {directory}", flush=True)
    database = directory / "terminfo"
    database.mkdir()
    cases = evidence_cases()
    selected = verify_claims(compiled_claims(database), cases)
    driver, binaries = build(directory, LEVELS, build_probe=not args.claims_only)
    replay_claims(directory / "replay", cases, selected)
    session_claims(directory, binaries, cases, selected)
    if args.claims_only:
        return

    for suite in ("fake/check.py", "tests/session_run.py", "tests/run.py"):
        command(sys.executable, "-B", NITTY / suite)

    with xvfb(directory) if args.xvfb else nullcontext():
        adapter = wrapper(directory / "contract-driver", driver, ("--contract",))
        command(sys.executable, "-B", NITTY / "fake/check.py", "--driver", adapter)
        for level, binary in binaries.items():
            shell(directory / f"{level}-shell", binary, driver, directory / "xprobe", terminfo=database)
        check_compat.run(directory, driver, binaries, directory / "xprobe", programs, terminfo=database)


if __name__ == "__main__":
    main()
