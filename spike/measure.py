# Throwaway Cycle 2.0 spike. By Sol (OpenAI), task by Muse Wonder (Meta).
"""Build with the Cycle 1 pin and measure the same workloads at -O0 and -O2."""

import argparse
import os
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

SPIKE = Path(__file__).resolve().parent
NITTY = SPIKE.parent
PIN = NITTY / "pin"
TEMP = NITTY / ".local" / "tmp"
sys.dont_write_bytecode = True
sys.path.insert(0, str(NITTY / "tests"))
from run import verify_pin

CASES = (
    ("probe", 0, 5),
    ("deadline", 5, 5),
    ("bulk", 4, 30),
    ("burst", 3, 10),
    ("human", 2, 70),
    ("idle", 1, 75),
)


def command(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def build(directory):
    driver = directory / "driver"
    command("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2", SPIKE / "driver.c",
            "-o", driver, "-lutil")
    ir = directory / "client.ll"
    command(PIN / "npkc", SPIKE / "client.npk", "-o", ir)
    optimized = directory / "client-opt.ll"
    command("opt-20", "-O2", "-S", ir, "-o", optimized)
    for level, source in (("O0", ir), ("O2", optimized)):
        obj = directory / f"client-{level}.o"
        client = directory / f"client-{level}"
        command("llc-20", f"-{level}", "-filetype=obj", "-relocation-model=static",
                source, "-o", obj)
        command("ld.lld-20", "-static", "-o", client, obj, PIN / "npkrt.o")
        yield level, client, driver


def cpu_seconds():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def measure(directory, client, driver, level, name, mode, timeout):
    cpu = cpu_seconds()
    start = perf_counter()
    result = subprocess.run([client, driver, str(mode)], cwd=directory, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    wall = perf_counter() - start
    cpu = cpu_seconds() - cpu
    print(f"-{level} {name} (status={result.returncode} wall_s={wall:.6f} "
          f"tree_cpu_s={cpu:.6f} one_core_pct={cpu / wall * 100:.4f})", flush=True)
    print(result.stdout, end="", flush=True)
    result.check_returncode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=[case[0] for case in CASES],
                        help="run only the named workloads (repeatable)")
    args = parser.parse_args()
    verify_pin()
    for compiler in ("llc-20", "opt-20", "ld.lld-20"):
        version = command(compiler, "--version", text=True, capture_output=True).stdout
        if "20.1.8" not in version:
            raise SystemExit(f"{compiler} must be LLVM/LLD 20.1.8: {version}")
    TEMP.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(TEMP)
    with TemporaryDirectory(dir=TEMP, prefix="nitty-spike-") as work:
        directory = Path(work)
        with (directory / "payload").open("wb") as payload:
            for _ in range(10):
                payload.write(b"x" * (1024 * 1024))
            payload.write(b"\x1b[2J\x1b[Hdone")
        for level, client, driver in build(directory):
            for name, mode, timeout in CASES:
                if not args.case or name in args.case:
                    measure(directory, client, driver, level, name, mode, timeout)


if __name__ == "__main__":
    main()
