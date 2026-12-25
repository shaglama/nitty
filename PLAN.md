# Nitty — plan

Planning follows shaglama's cycle style: the plan is laid out ahead of time as cycles with sub-cycles, split further as needed (0.0, 0.0.0, …), kept contained and granular so nothing important is forgotten before we get back to it. A cycle is refined into sub-cycles when work on it approaches, not before. Verdicts and decisions land in [DECISIONS.md](DECISIONS.md) as they are made.

## Cycle 0 — Research and architecture (no code)

- **0.0 Landscape research.** What Tabby actually is, decomposed (which parts are the product, which are libraries it wraps); the terminal-behaviour authorities and test corpora; what other Nitpick-side work already exists to build on. → `research/00-landscape.md`
- **0.1 Ecosystem inventory.** Every Nitty need (collections, strings, files/config, process control, crypto, drawing) mapped against what Nitpick's shipped libraries provide today at the working pin, what is missing, and whether each missing piece is native-now, driver-borrowed, or deferred. → `research/04-ecosystem-inventory.md` (host side) and `research/10-pin-capability-map.md` (Nitpick side, manager supplement 2026-11-29)
- **0.2 Seam contracts.** The driver contracts, stated as *what*, not *how*: display (cells/glyphs/attributes in, input events out), PTY/process (spawn, read, write, resize, exit), and placeholder contracts for SSH and crypto so the shapes exist before the needs do. Each contract gets: operations, data that crosses, error model, versioning note. → `research/05-seam-contracts.md`
- **0.3 Core architecture.** Module split for the native core: byte-stream → parser state machine → grid/scrollback model → session state → renderer-facing frame. Where each state lives, who owns it, what is allowed to allocate. → `research/11-core-architecture.md`
- **0.4 Testing framework and goals.** The harness shape (golden-grid tests from recorded streams; corpus conformance cases; a recording fake driver for contract tests; parser fuzzing — the parser must never trap on arbitrary bytes) and the standing testing goals each later cycle must meet before it counts as done. → `research/12-testing-framework.md`
- **0.5 Plan review.** A deliberate gaps-and-weaknesses pass over 0.0–0.4: what the plan assumes that might be false, what it defers that might be load-bearing, what could force a nuke-and-retry. Findings fixed in the plan or recorded as accepted risks in DECISIONS.md. → `research/13-plan-gaps-review.md`
- **0.6 Cycle 0 close-out.** shaglama reviews the architecture and the plan. Building starts only after this. *Review delivered 2026-11-29 (third-family read, overall sound; findings adopted into 05/10/11/12/13 and DECISIONS). **Go given by shaglama 2026-11-29 — Cycle 0 closed.***

## Cycle 1 — VT core (pure Nitpick)

Parser state machine, grid, scrollback, attributes — no I/O, no drivers. Proven against the corpus and the fuzz goal from 0.4. Detailed plan: `research/14-cycle1-plan.md`. **Complete 2026-11-30 — all seven sub-cycles merged (PRs #12, #14–#19), manager review at `research/15-cycle1-review.md`.** Sub-cycles: **1.0** calibration slice (ground state + minimal grid, tests first, fuzz skeleton); **1.1** grid complete; **1.2** parser complete; **1.3** replies; **1.4** resize and reflow; **1.5** alternate screen and mode completion; **1.6** hardening and cycle review.

## Cycle 2 — First working slice

Detailed plan: `research/16-cycle2-plan.md` (written 2026-11-30).

Opens with a driver spike (a window, frames at rate, input echoed, the one-host-driver polling shape from 05) before any core integration — pass criteria: idle CPU, key-to-echo latency, and throughput during a large `cat`; includes building the recording fake driver and its contract tests (0.4's fake-before-real gate). Then: display driver and PTY driver (host side in a guest language through the Bridge C interface), one window, one local shell, x86-64 Linux. The slice exists to prove the seams end-to-end, not to be a product. Clipboard-out is a stated non-goal for this cycle (deadline: resolved before Cycle 3).

## Cycle 3 — Session layer

Tabs, split panes, profiles, configuration files — the Tabby shape, at Nitty's pace.

## Cycle 4 — Later seams

SSH driver, serial/telnet sessions, the crypto swap points exercised for real.

## Cycle 5 — Native replacement track (standing)

Whenever an ecosystem piece Nitty borrows lands natively (a collections library, an official AILP cryptography port, …), swap it in behind its seam and re-run the full test goals. This cycle never closes; it is the point of the architecture. A native PTY written in Nitpick's manual tier (raw syscalls; no `ioctl` wrapper exists at the pin yet) is a recorded candidate for replacing the borrowed PTY driver on this track.
