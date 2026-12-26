# By Claude Opus 5.5 (Anthropic), Team plan.
"""Check that each runtime fault class reaches its failsafe arm at -O0 and -O2.

Builds tests/failsafe_cases.npk like tests/run.py builds the replay binary, then
runs every case twice: a fault argument, whose exit must map through run.py's
FAILSAFE table to the expected name, and a safe argument (the control), which
must exit 0. It also checks that the case file's runtime arms use replay.npk's
exit literals. Every case runs; the summary lists each one that differs.
"""

import os
from pathlib import Path
import re
import subprocess
from tempfile import mkdtemp
from time import perf_counter

from run import FAILSAFE, NITTY, PIN, TESTS, TIMEOUT, verify_pin

SOURCE = TESTS / "failsafe_cases.npk"
# (mode, name, fault argument, expected failsafe name, safe argument)
CASES = (
    ("d", "division by zero", "0", "DivByZero", "7"),
    ("b", "index out of bounds", "4", "OutOfBounds", "3"),
    ("o", "integer overflow", "9999999999", "IntOverflow", "1000"),
    ("s", "shift range", "64", "ShiftRange", "62"),
    ("m", "overlapping mcpy", "8", "HeapBadRequest", "32"),
    # 2^47 bytes is the allocator's ceiling: legal, so a kernel refusal is HeapOom.
    ("a", "failed allocation", str(2**47), "HeapOom", "64"),
    # Above the ceiling the request itself is bad (MEMORY_REFERENCE section 3).
    ("a", "allocation over ceiling", "9999999999999999", "HeapBadRequest", "64"),
)
ARM = re.compile(r"^\s*\((\w+)\)\s*\{ exit (\d+)i32; \},?$", re.M)


def arms(path):
    return {name: int(code) for name, code in ARM.findall(path.read_text(encoding="utf-8"))}


def build(directory):
    ir = directory / "failsafe.ll"
    subprocess.run([PIN / "npkc", SOURCE, "-o", ir], check=True)
    binaries = {}
    for level in ("O0", "O2"):
        start = perf_counter()
        source = ir
        if level == "O2":
            source = directory / "failsafe-opt.ll"
            subprocess.run(["opt-20", "-O2", "-S", ir, "-o", source], check=True)
        obj = directory / f"failsafe-{level}.o"
        binary = directory / f"failsafe-{level}"
        subprocess.run(["llc-20", f"-{level}", "-filetype=obj", "-relocation-model=static",
                        source, "-o", obj], check=True)
        subprocess.run(["ld.lld-20", "-static", "-o", binary, obj, PIN / "npkrt.o"], check=True)
        print(f"-{level} backend   {perf_counter() - start:.3f} s", flush=True)
        binaries[level] = binary
    return binaries


def status(binary, mode, argument):
    try:
        result = subprocess.run([binary, mode, argument], stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return "timeout"
    return result.returncode


def main():
    verify_pin()
    replay, cases = arms(TESTS / "replay.npk"), arms(SOURCE)
    failures = []
    for _, _, _, expected, _ in CASES:
        codes = [code for code, name in FAILSAFE.items() if name == expected]
        if len(codes) != 1 or replay.get(expected) != codes[0] or cases.get(expected) != codes[0]:
            failures.append(f"arm literal {expected}: run.py {codes}, replay.npk "
                            f"{replay.get(expected)}, failsafe_cases.npk {cases.get(expected)}")
    tmp = NITTY / ".local" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(tmp)
    work = Path(mkdtemp(prefix="nitty-failsafe-", dir=tmp))
    print(f"Artifacts     {work}", flush=True)
    binaries = build(work)
    for level, binary in binaries.items():
        passed = 0
        for mode, label, fault, expected, safe in CASES:
            got = status(binary, mode, fault)
            control = status(binary, mode, safe)
            name = FAILSAFE.get(got, "timeout" if got == "timeout" else "unexpected exit")
            ok = name == expected and control == 0
            passed += ok
            print(f"-{level} {label:20} fault {fault} -> {got} ({name}), expected {expected}; "
                  f"control {safe} -> {control} {'ok' if ok else 'DIFFERS'}", flush=True)
            if not ok:
                failures.append(f"-{level} {label}: fault exit {got} ({name}), "
                                f"expected {expected}; control exit {control}")
        print(f"-{level} {passed}/{len(CASES)} failsafe cases passed", flush=True)
    if failures:
        raise SystemExit("Failsafe cases that differ:\n" + "\n".join(failures))


if __name__ == "__main__":
    main()
