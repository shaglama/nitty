# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Replay seeded session workloads through the fake and the Linux Bridge host."""

import argparse
from contextlib import nullcontext
from dataclasses import dataclass, field
import random
import struct
import subprocess
from time import monotonic

from check_shell import read_log, xvfb
from launch import build, command, NITTY, PIN, workspace, wrapper
from check import EVENT_IDS, expect, records

SEEDS = (20261201, 0x25F00D, 0x71DE, 0xC0FFEE)
DA = b"\x1b[?63;22c"
DEADLINE_MS = 500


@dataclass
class Workload:
    steps: list = field(default_factory=list)
    writes: bytearray = field(default_factory=bytearray)
    output: bytearray = field(default_factory=bytearray)
    resizes: list = field(default_factory=list)
    checkpoints: list = field(default_factory=list)

    def emit(self, data):
        self.steps.append(f"output {data.hex()}")
        self.output.extend(data)

    def resize(self, cols, rows):
        self.steps.append(f"resize {cols} {rows}")
        self.resizes.append(f"{cols} {rows} applied")


def mixed(seed, rounds, paced, real):
    rng = random.Random(seed)
    load = Workload()
    size = (8, 2)
    up, keypad_enter = (0xff52, 0xff8d) if real else (0x110002, 0x110022)
    for index in range(rounds):
        cursor, keypad, bracketed = (rng.getrandbits(1) for _ in range(3))
        modes = (b"\x1b[?1" + (b"h" if cursor else b"l")
                 + (b"\x1b=" if keypad else b"\x1b>")
                 + b"\x1b[?2004" + (b"h" if bracketed else b"l"))
        split = rng.randrange(1, len(modes))
        text = rng.choice(("x", "界", "e\u0301", "Ω")).encode()
        paste = bytes(rng.choices(b"abcdefghijklmnopqrstuvwxyz0123456789", k=rng.randrange(1, 65)))
        screen = (rng.choice(("abcd", "a界b", "e\u0301fg", "Ωab")) + "\r\n").encode()
        partial = index % 8 == 0
        if partial:
            load.steps.append(f"limit {rng.randrange(3)}")
        load.steps.append("batch 8")
        load.emit(modes[:split])
        load.emit(modes[split:])
        load.steps.extend((f"key {up} 0", f"text {text.hex()}", f"key {keypad_enter} 0",
                           f"paste {paste.hex()}"))
        load.emit(screen + b"\x1b[c")
        cols = rng.randint(1, 16)
        if cols == size[0]:
            cols = 1 + cols % 16
        size = cols, rng.randint(1, 8)
        load.resize(*size)
        load.writes.extend((b"\x1bOA" if cursor else b"\x1b[A") + text
                           + (b"\x1bOM" if keypad else b"\r")
                           + (b"\x1b[200~" + paste + b"\x1b[201~" if bracketed else paste) + DA)
        if partial:
            load.steps.append("writable")
        if index % 32 == 31 or index == rounds - 1:
            load.steps.append("batch 8")
            for offset in range(7):
                cols = 1 + (size[0] + offset) % 15
                if cols == size[0]:
                    cols = 1 + cols % 15
                size = cols, 1 + offset
                load.resize(*size)
            size = 16, 8
            load.resize(*size)
            token = f"R{index:06}"
            load.emit(b"\x1b[2J\x1b[H" + token.encode())
            load.checkpoints.append(token)
            load.steps.append("after 40000000")
        if paced:
            load.steps.append("after 20000000")
    return load


def finish(load, ending):
    if ending == "normal":
        load.steps.extend(("exit 7", "end normal"))
        return "closed", "normal", ("7",)

    load.steps.extend(("resize-error", "resize 15 6", "drop-frame", "redraw", "after 40000000"))
    load.resizes.append("15 6 previous 16 8")
    load.steps.append("pause")
    if ending in ("overflow", "overflow-then-loss"):
        for index in range(7):
            load.emit(bytes([ord("a") + index]))
        load.steps.append("output 7a")
        if ending == "overflow":
            load.steps.extend(("exit 7", "resume"))
            return "closed", "errored", ("7",)
        load.steps.extend(("resume", "after 40000000", "die"))
        return "lost", "errored", ()
    load.steps.append("output 7a")  # Undelivered when the paused session ends.
    load.steps.extend({"close": ("close",), "close-loss": ("die-close", "close"),
                       "deadline": ("hold",)}[ending])
    return {"close": ("closed", "cancelled", ()),
            "close-loss": ("lost", "cancelled", ()),
            "deadline": ("deadline", "cancelled", ())}[ending]


def check_run(directory, binary, driver, load, ending, timeout):
    outcome, output_end, exits = finish(load, ending)
    directory.mkdir()
    (directory / "scenario").write_text("\n".join(load.steps) + "\n")
    (directory / "expected-input").write_bytes(load.writes)
    (directory / "expected-output").write_bytes(load.output)
    start = monotonic()
    with (directory / "session.trace").open("w") as core_log:
        result = subprocess.run([binary, driver, str(DEADLINE_MS)], cwd=directory, stdout=core_log,
                                stderr=subprocess.PIPE, text=True, timeout=timeout)
    elapsed = monotonic() - start
    core = read_log(directory / "session.trace")
    host = read_log(directory / "driver.trace")
    try:
        expect("exit status", result.returncode, 0)
        expect("stderr", result.stderr, "")
        expect("session outcome", records(core, "session "), (outcome,))
        expect("output end", records(core, "output "), (output_end,))
        expect("child exit", records(core, "child exit "), exits)
        events = records(host, "event ")
        expect("serial event IDs", records(core, "seen "),
               tuple(EVENT_IDS[event.split()[0]] for event in events))
        expect("resize outcomes", records(host, "op resize "), tuple(load.resizes))
        output = b"".join(bytes.fromhex(chunk) for chunk in records(host, "event output "))
        expect("child output matches", output == load.output, True)
        if ending.startswith("overflow"):
            resume = events.index("resume")
            expect("paused overflow drain", events[resume + 1:resume + 9],
                   tuple(f"output {byte:02x}" for byte in b"abcdefg") + ("end errored",))
            expect("explicit discard", records(host, "op discard "), ("7a",))
            if ending == "overflow":
                assert events.index("exit 7") < resume
        elif ending == "normal":
            assert events.index("exit 7") < events.index("end normal")
        if outcome == "lost":
            expect("poisoned after loss", records(core, "bridge "), ("poisoned",))
            expect("one display loss", core.count("display lost"), 1)
        writes = [(bytes.fromhex(data), int(size)) for data, size in
                  map(str.split, records(host, "write "))]
        assert all(0 <= size <= len(data) <= 64 for data, size in writes)
        actual = b"".join(data[:size] for data, size in writes)
        expect("accepted PTY input matches", actual == load.writes, True)
        assert not any(line.startswith(("reply dropped ", "input unsupported")) for line in core)
        polled = False
        for line in host:
            if line.startswith("time poll "):
                _, _, wait, count = map(int, line.split()[2:])
                assert 0 <= wait <= 25_000_000 and 0 <= count <= 8, line
                polled = True
            elif line.startswith("time frame "):
                assert polled, "frame submitted without an intervening receive"
                polled = False
        times = tuple(map(int, records(host, "time frame ")))
        assert all(b - a >= 16_666_667 for a, b in zip(times, times[1:])), "frame pacing"
        headers = records(host, "frame ")
        next_token = iter(load.checkpoints)
        token = next(next_token, None)
        for header, payload in zip(headers, records(host, "frame_bytes "), strict=True):
            frame = bytes.fromhex(payload)
            cols, rows, y, x, *_ = struct.unpack_from("<7q", frame)
            assert 1 <= cols <= 16 and 1 <= rows <= 8 and 0 <= x < cols and 0 <= y < rows
            assert len(frame) == (7 + cols * rows * 6) * 8
            if token and header.startswith("accepted ") and (cols, rows) == (16, 8):
                cells = tuple(struct.unpack_from("<Q", frame, (9 + i * 6) * 8)[0]
                              for i in range(len(token)))
                if cells == tuple(map(ord, token)):
                    token = next(next_token, None)
        expect("all frame checkpoints reached", token, None)
        if ending != "normal":
            expect("forced frame drop", sum(frame.startswith("dropped ") for frame in headers), 1)
        if outcome == "closed":
            expect("close order", records(host, "op ")[-2:], ("close pty", "close display"))
        if ending == "deadline":
            expect("deadline backstop", records(core, "bridge "), ("poisoned", "SIGKILL"))
            assert DEADLINE_MS / 1000 <= elapsed < timeout
        if directory.name.endswith("-soak"):
            assert elapsed >= 60, elapsed
    except AssertionError as error:
        raise AssertionError(f"{directory}: {error}") from error
    print(f"{directory.name}: {len(load.resizes)} resizes, {len(writes)} writes, "
          f"{len(times)} frames, {elapsed:.3f} s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xvfb", action="store_true", help="use a native test window for the real adapter")
    parser.add_argument("--only", choices=("mixed", "faults", "soak"))
    args = parser.parse_args()
    root = workspace("nitty-campaign-")
    print(f"Transcripts {root}", flush=True)
    host, binaries = build(root, ("O0", "O2"))
    fake = root / "fake"
    command("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2", "-I", PIN / "sdk",
            NITTY / "fake/driver.c", "-o", fake)
    with xvfb(root) if args.xvfb else nullcontext():
        real = wrapper(root / "real", host, ("--contract" if args.xvfb else "--headless-contract",))
        for level, binary in binaries.items():
            for driver in (fake, real):
                base = f"{level}-{driver.name}"
                if args.only in (None, "mixed"):
                    for seed in SEEDS:
                        load = mixed(seed, 512, False, driver == real)
                        check_run(root / f"{base}-{seed}", binary, driver, load, "normal", 30)
                if args.only in (None, "faults"):
                    for index, ending in enumerate(("close", "close-loss", "deadline", "overflow",
                                                    "overflow-then-loss")):
                        load = mixed(SEEDS[index % len(SEEDS)], 8, False, driver == real)
                        check_run(root / f"{base}-{ending}", binary, driver, load, ending, 5)
                if args.only in (None, "soak"):
                    load = mixed(SEEDS[0], 3000, True, driver == real)
                    check_run(root / f"{base}-soak", binary, driver, load, "normal", 150)


if __name__ == "__main__":
    main()
