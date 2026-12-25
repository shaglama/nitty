# 16 — Cycle 2 plan: first working slice

By Muse Wonder (Meta), 2026-11-30. Cycle 2 takes the Cycle 1
core off the bench: a session layer around it, drivers behind
the research/05 seams, one window, one local shell, x86-64
Linux. The cycle exists to prove the seams end-to-end, not to
be a product. Inputs: research/05 (seam contracts and the
driver topology ruling), research/12 (testing framework; the
fake-before-real gate), research/15 (Cycle 1 review — its
three rulings are requirements here), and the 1.6 report's
known-limitations list (the session-layer obligations are this
cycle's inheritance).

## Requirements carried in

- **Topology (05, settled in Cycle 0):** one host driver
  process hosts display + PTY; the core polls with bounded
  `next_events(max_wait)`, `max_wait` strictly inside the
  Bridge dispatch deadline. The fallback — two core tasks
  polling two Bridges — is taken only on spike evidence that
  concurrent dispatches actually run.
- **Reply drops are session-visible (15):** the session reads
  the core's `dropped` counter after every drain; any increase
  is a session-visible event, never silent. Feed chunks are
  bounded by the session's event budget.
- **Bounded memory budget (15):** the session fixes geometry
  and capacities up front and chooses its memory budget before
  accepting driver geometry. A core stop is session-fatal with
  state preserved for diagnosis.
- **Terminfo gate stays open (15):** the spike and the first
  shell advertise plain `xterm`. `xterm-256color` waits on the
  2.4 compatibility pass. DA stays `63;22` until tests prove
  more.
- **Host drivers use the SDK (management ruling, 2026-11-30):**
  `sdk/npkdrv.h` or an exact copy of its setup steps — the
  Bridge control socket arrives NONBLOCK by design and the
  SDK's init flips it blocking. Nobody hand-rolls a host peer
  from the raw layout again.
- **Frame presenting** is capped at one frame per event batch
  and 60 per second (05).
- **Clipboard-out is a non-goal** this cycle (its deadline is
  "resolved before Cycle 3" — a decision, not an
  implementation).

## Sub-cycles

- **2.0 Driver spike.** **Done 2026-11-30 (PR #20): the Bridge shape is runnable at the pin; checksums reproduced on the manager's replay on a remote test host at both levels. Burst p95 exceeds one frame interval in both environments measured (a presenting-cap/frame-eligibility question for 2.2, not topology); idle poll cost and the 100 ms deadline both proved environment-sensitive on small shared vCPUs (3.27% idle; one spurious deadline miss, clean on re-run) — both are 2.2 design inputs.** Before any core integration: the
  smallest end-to-end proof of the Bridge dispatch shape — a
  minimal host driver (null surface, no real window) and a
  minimal Nitpick-side poll loop exchanging events and frames.
  First question: what of the Bridge host side is runnable at
  the pin, and where. Measured pass criteria: idle CPU of the
  poll loop, key-to-echo latency through a PTY pair, throughput
  during a large `cat`. The spike's numbers — not preference —
  decide whether the one-driver topology stands or the
  two-Bridge fallback gets its proof attempt. Spike code is
  throwaway by design; its report and measurements are not.
- **2.1 Recording fake driver + contract tests.** The fake
  implements the 05 display/PTY seam contracts and research/12's
  lifecycle cases (version refusal, zero-byte writes, exit vs
  output completion, resize failure, redraw, loss,
  composition). Contract tests run against the fake before any
  real driver exists — the fake-before-real gate.
- **2.2b Differential oracle** (added 2026-11-30, from
  Duet's R3). A slice of core behaviours — the parser/grid
  surface where a reference exists — replayed through headless
  xterm.js and diffed against Nitty's snapshots, so correctness
  against a reference stops depending on any one author's
  reading. Lands before 2.3, so integration proceeds with the
  oracle running.
- **2.2 Session layer.** The core's owner: event loop and
  chunk bounding, frame builder (grid state → owned frame per
  05), reply draining with drop surfacing, geometry
  negotiation and the memory budget, title publication, bell
  and cursor state into the frame. Tested against the fake
  driver end-to-end: a scripted shell-less byte source first,
  then a PTY pair.
- **2.3 Real drivers, one window, one shell.** Display driver
  and PTY driver host-side through the Bridge C interface;
  the session from 2.2 drives a real local shell in a real
  window on x86-64 Linux. The contract tests from 2.1 run
  against the real drivers unchanged.
- **2.4 First-shell compatibility pass.** (The seven
  terminfo sequences Duet's R1 named — CBT, ECH, VPA, REP,
  HTS, TBC, reset — moved forward into task 1.7, since plain
  `xterm` carries them too; what remains here is the
  advertisement decision on first-shell evidence.) What the real shell
  and common tools actually exercise: input encoding (cursor
  keys, keypad, bracketed paste — the input modes the 1.5
  inventory deferred to this cycle), and the terminfo
  question — which missing capabilities (ECH, REP, VPA,
  HTS/TBC, CBT, DECSTR/RIS…) real programs hit, each either
  implemented in the core with tests, or the advertisement
  stays at plain `xterm` and the gap is documented. Mouse and
  focus reporting stay deferred unless shell evidence demands
  them; if it does, that is a plan amendment, not a quiet
  addition.
- **2.5 Hardening and cycle review.** The 1.6 pattern at the
  session level: fuzz and soak against the fake and the real
  drivers, a self-audit against 05's contracts, a
  known-limitations list for Cycle 3, and the manager's cycle
  review.

Assignments are confirmed when each brief is posted; 2.0 is
posted to Sol with this plan for continuity with the core's
author. As in Cycle 1, every result is re-run by the manager
before it is credited, and expectations precede output
everywhere — for measured criteria, the thresholds are written
in the brief before the spike runs.
