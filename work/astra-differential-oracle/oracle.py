"""Compare the Cycle 1 active screen. By Astra (OpenAI), task by Muse Wonder (Meta)."""

import argparse
import json
import re
import subprocess
import sys
import tarfile
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "astra-grammar-fuzz"))
import campaign

replay = campaign.replay
TESTS = replay.TESTS
ARCHIVE = HERE / "vendor/headless-5.5.0.tgz"
SEED = 0x220B
CSI = b"\x1b["


def grammar():
    rng = Random(SEED)
    # Redraws overlay earlier cells and exercise background-color erase on wide text.
    for _ in range(10_000):
        tokens = []
        for _ in range(rng.randint(3, 8)):
            row, col = rng.randint(1, 4), rng.randint(1, 8)
            tokens += [
                CSI + f"{row};{col}H".encode(),
                campaign.mixed_token("sgr", rng),
                rng.choice(["abc", "é", "界", " ", "x", "12"]).encode(),
                rng.choice([CSI + b"K", CSI + b"1K", CSI + b"2K", b"\r", b"\n"]),
            ]
        yield b"".join(tokens)


def cases():
    for group, filename in [
        ("parser", "parser_golden"),
        ("grid", "grid_golden"),
        ("calibration", "golden"),
    ]:
        for case in json.loads((TESTS / (filename + ".json")).read_text()):
            req = {"size": case["size"]}
            if "ops" in case:
                req["ops"] = case["ops"]
            else:
                req["hex"] = replay.input_bytes(case).hex()
                if "reply_capacity" in case:
                    req["capacity"] = case["reply_capacity"]
            yield group, case["name"], req
    yield (
        "control",
        "EL 0 at column two",
        {"size": [2, 2, 2], "hex": b"abc\x1b[1;2H\x1b[K".hex()},
    )
    yield (
        "control",
        "EL 0 at column one",
        {"size": [2, 2, 2], "hex": b"abc\x1b[H\x1b[K".hex()},
    )
    for index, data in enumerate(grammar()):
        yield "grammar", str(index), {"size": [12, 4, 4], "hex": data.hex()}


def unmapped(req):
    for op in req.get("ops", []):
        if op[0] == "c":
            return "primary clip policy"
        if op[0] == "z" and op[1] == 1:
            return "one-column resize"
    if req["size"][0] < 2:
        return "one-column geometry"


def snapshot(raw, req):
    lines = raw.decode("ascii").splitlines()
    idx = next(i for i, line in enumerate(lines) if line.startswith("active "))
    active = lines[idx].split()[1]
    width, height = req["size"][:2]
    for op in req.get("ops", []):
        if op[0] == "z":
            width, height = op[1:]
    idx += 1
    for screen in ("primary", "alternate"):
        modes = int(lines[idx].split()[1]) & 127
        idx += 4  # modes/rendition, title, icon, margins
        wraps = []
        while lines[idx].startswith("wrap "):
            wraps.append(int(lines[idx].split()[1]))
            idx += 1
        y, x, _, history = map(int, lines[idx].split())
        idx += 1
        if screen == active:
            cells = {}
            for row in range(-history, height):
                for col in range(width):
                    *cp, count, attr, span = map(int, lines[idx].split())
                    idx += 1
                    if count or attr or span != 1:
                        cells[f"{row},{col}"] = [
                            "".join(map(chr, cp[:count])),
                            span,
                            attr & 255,
                            (attr >> 8) & 0x1FFFFFF,
                            attr >> 33,
                        ]
            return {
                "active": active,
                "history": history,
                "cursor": [y, x],
                "modes": modes,
                "wraps": wraps,
                "cells": cells,
            }
        idx += (height + history) * width


class Oracle:
    def __init__(self, directory):
        self.path = directory / "input"
        replay.verify_pin()
        for tool in ("opt-20", "llc-20", "ld.lld-20"):
            version = subprocess.check_output([tool, "--version"], text=True)
            if "20.1.8" not in " ".join(version.splitlines()[:2]):
                raise RuntimeError(f"{tool} requires 20.1.8")
        # Use both-screen output also for explicit reply capacities.
        source = (TESTS / "replay.npk").read_text()
        marker = "if (golden) {\n        if (p.alternate_active)"
        assert source.count(marker) == 1
        tests = directory / "tests"
        tests.mkdir()
        (directory / "src").symlink_to(TESTS.parent / "src")
        (tests / "replay.npk").write_text(
            source.replace(marker, "if (false) {\n        if (p.alternate_active)")
        )
        replay.TESTS = tests
        self.bins = replay.build(directory)
        if (
            sha256(ARCHIVE.read_bytes()).hexdigest()
            != "b4f1f94f36255d9bf8ed3e04f7453385b0a23b21b0fa5978deda19dacb56c7f2"
        ):
            raise ValueError("unexpected reference package")
        ref = directory / "headless.cjs"
        with tarfile.open(ARCHIVE) as tar:
            ref.write_bytes(
                tar.extractfile("package/lib-headless/xterm-headless.js").read()
            )
        self.node = subprocess.Popen(
            ["node", HERE / "reference.cjs", ref],
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )

    def compare(self, req):
        if "ops" in req:
            data = replay.grid_script(req)
            args = ["G"]
        else:
            data = bytes.fromhex(req["hex"])
            args = ["q", str(req["capacity"])] if "capacity" in req else ["p"]
        self.path.write_bytes(data)
        args += [*map(str, req["size"]), self.path]
        raw = [
            subprocess.check_output([binary, *args], timeout=5)
            for binary in self.bins.values()
        ]
        if raw[0] != raw[1]:
            raise ValueError(f"optimization disagreement {req}")
        if unmapped(req):
            return None
        self.node.stdin.write(json.dumps(req) + "\n")
        self.node.stdin.flush()
        ref = json.loads(self.node.stdout.readline())
        return snapshot(raw[0], req), ref


def differing(pair):
    return [k for k in pair[0] if pair[0][k] != pair[1][k]]


def delta(pair):
    a, b = pair
    changes = {key: [a[key], b[key]] for key in differing(pair) if key != "cells"}
    cells = {
        pos: [a["cells"].get(pos), b["cells"].get(pos)]
        for pos in sorted(a["cells"].keys() | b["cells"].keys())
        if a["cells"].get(pos) != b["cells"].get(pos)
    }
    if cells:
        changes["cells"] = cells
    return changes


def reduce_case(oracle, req, original):
    grid = "ops" in req
    # Preserve the entire observed difference, including coordinates and values.
    # A truncated cluster, for example, must not reduce to a different orphan mark.
    target = delta(original)
    active = original[0]["active"]
    pattern = rb"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]|\x1b[ -/]*[0-~]|[\xc2-\xf4][\x80-\xbf]+|[\s\S]"
    tokens = req["ops"] if grid else re.findall(pattern, bytes.fromhex(req["hex"]))

    def request(parts):
        probe = dict(req)
        if grid:
            probe["ops"] = parts
        else:
            probe["hex"] = b"".join(parts).hex()
        return probe

    def test(parts):
        pair = oracle.compare(request(parts))
        return pair[0]["active"] == active and delta(pair) == target

    step = max(1, len(tokens) // 2)
    while True:
        pos = 0
        while pos < len(tokens):
            parts = tokens[:pos] + tokens[pos + step :]
            if test(parts):
                tokens = parts
                pos = 0
            else:
                pos += step
        if step == 1:
            break
        step = max(1, step // 2)
    if not grid:
        # Minimize operands and payloads as well as whole control sequences.
        raw = b"".join(tokens)
        tokens = [raw[i : i + 1] for i in range(len(raw))]
        index = 0
        while index < len(tokens):
            smaller = tokens[:index] + tokens[index + 1 :]
            if test(smaller):
                tokens = smaller
                index = 0
            else:
                index += 1
    reduced = request(tokens)
    return reduced, oracle.compare(reduced)


def run(record):
    path = HERE / "findings.jsonl"
    baseline = {}
    if not record:
        header, *entries = map(json.loads, path.read_text().splitlines())
        baseline = {(entry["corpus"], entry["case"]): entry for entry in entries}
    with TemporaryDirectory(dir=campaign.prepare_scratch()) as scratch:
        oracle = Oracle(Path(scratch))
        counts = Counter()
        results = []
        try:
            for group, name, req in cases():
                pair = oracle.compare(req)
                if group == "control" and name == "EL 0 at column two":
                    assert pair[0]["wraps"] == pair[1]["wraps"] == [0]
                fields = differing(pair) if pair else []
                status = "different" if fields else ("equal" if pair else unmapped(req))
                counts[group, status] += 1
                if fields:
                    results.append((group, name, req, pair))
            print(sorted(counts.items()), flush=True)
            ledger = []
            for group, name, req, pair in results:
                if record:
                    reduced, (a, b) = reduce_case(oracle, req, pair)
                else:
                    entry = baseline.get((group, name))
                    if entry is None:
                        raise ValueError(f"new difference in {group} {name}")
                    reduced = entry["input"]
                    a, b = oracle.compare(reduced)
                    if pair[0]["active"] != a["active"] or delta(pair) != delta((a, b)):
                        raise ValueError(f"witness no longer reproduces {group} {name}")
                ledger.append(
                    {
                        "corpus": group,
                        "case": name,
                        "input": reduced,
                        "nitty": a,
                        "xterm": b,
                    }
                )
        finally:
            oracle.node.stdin.close()
            if oracle.node.wait(timeout=5):
                raise RuntimeError("reference failed")
        counts = {f"{g}/{s}": n for (g, s), n in sorted(counts.items())}
        rows = [counts, *ledger]
        if record:
            path.write_text(
                "".join(
                    json.dumps(row, ensure_ascii=True, separators=(",", ":")) + "\n"
                    for row in rows
                )
            )
        elif rows != [header, *entries]:
            raise SystemExit("comparison differs from committed findings")
        print(f"{len(ledger)} differing cases verified", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true")
    run(parser.parse_args().record)
