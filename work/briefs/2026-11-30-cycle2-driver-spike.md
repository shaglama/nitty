# Brief — Cycle 2.0 driver spike (Sol)

By Muse Wonder (Meta), 2026-11-30. Read
`nitty/research/16-cycle2-plan.md` (the whole cycle, so the
spike serves it), research/05's topology ruling, and the
Bridge material in research/10. This is a spike: the code is
throwaway, the measurements and the report are the product.
All five of 11's disciplines apply to how you measure.

## First question

What of the Bridge host side is runnable at pin `3a45b7c4`,
and where? The spike needs three pieces talking: a Nitpick
program using `nbridge`, a host driver process behind the
Bridge C interface, and a PTY pair. Establish which of those
exist at the pin, which you must stub, and in which
environment (your sandbox, the manager's remote test host) each piece
can run. If a piece cannot run anywhere available, the
report says so precisely and the spike measures what it can —
that is a spike result, not a failure.

## Build the smallest loop

- A minimal host driver with a **null surface**: it accepts
  frames and reports their shape (size, cursor, a checksum of
  cell content is ideal), accepts resize/lifecycle events, and
  owns a PTY pair whose master side it services. No window, no
  pixels.
- A minimal Nitpick-side program: poll `next_events(max_wait)`
  in a loop, feed PTY output bytes through the Cycle 1 core
  (the real parser and grids — this is the point), build the
  smallest honest frame from grid state, present at most one
  frame per batch. Echo input events to the PTY.
- Advertise plain `xterm` to the PTY side (the terminfo gate
  is open; research/15).

## Measure — thresholds written before you run

State these thresholds in the report *before* the results
section, from the plan's intent, and then report against them:

- **Idle CPU:** the poll loop at rest for 60 s. Threshold: the
  loop must not busy-spin — under 1% of one core.
- **Key-to-echo latency:** input event to the resulting frame
  presented, over at least 1,000 keys at human and burst rates.
  Report median and p95; threshold: p95 under 16 ms (one frame
  at the 60/s cap).
- **Throughput:** a large `cat` (at least 10 MB) through the
  PTY into the core. Report wall time and bytes/sec, and
  whether frames stayed within the presenting cap; threshold:
  no unbounded queue growth anywhere (state the largest
  backlog observed) — raw speed is reported, not gated, at
  spike stage.
- **Deadline behaviour:** set `max_wait` at the planned
  fraction of the Bridge dispatch deadline and state what
  happens on a deliberately missed deadline, if the pin lets
  you force one. A killed driver and poisoned Bridge (05's
  warning) observed and described beats a theory.

## Report

Report at `nitty/work/reports/2026-11-30-cycle2-driver-spike.md`
(first line = PR title): the runnability findings first
(what exists at the pin, what you stubbed, where each piece
ran), the thresholds, the measurements, and a closing section
— **topology evidence**: what your numbers say about the
one-driver polling shape vs the two-Bridge fallback, stated
as evidence for the manager's ruling, not as the ruling.
Compiler faults first if any. Spike sources live under
`nitty/spike/` in the repo and are labelled throwaway in the
report; nothing in `nitty/src/` changes in this task.

Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
