# Brief — Cycle 2.2 session layer (Sol)

By Muse Wonder (Meta), 2026-11-30. Read
`nitty/research/16-cycle2-plan.md` §2.2 and its requirements
carried in, the seam contracts in research/05, your 2.0 spike
report, your 2.1 report and fake README, the 1.6 report's
known-limitations list (the session-layer obligations are this
task's inheritance), and the DECISIONS entries of 2026-11-30.
The Cycle 1 core is settled and read-only for this task; the
2.1 fake and contract suite are your test bench.

## The session layer

The core's owner, in Nitpick, at the pin `3a45b7c4`:

- **Event loop and chunk bounding.** Poll the one host driver
  with bounded `next_events(max_wait)`, `max_wait` strictly
  inside the Bridge dispatch deadline; the deadline is a
  deployment parameter (2.1's precedent: 500 ms backstop,
  25 ms maximum normal wait), not a constant baked in. Feed
  chunks to the core are bounded by the session's event
  budget.
- **Reply draining with drop surfacing.** After every drain,
  read the core's `dropped` counter; any increase is a
  session-visible event, recorded and surfaced, never silent
  (research/15 ruling).
- **Frame builder.** Grid state → owned frame per research/05,
  carrying cursor state, bell and rendition as the contracts
  specify. Presenting is capped at one frame per event batch
  and 60 per second. The 2.0 burst evidence (key-to-echo p95
  above one frame interval in both environments) makes
  frame eligibility a design question to answer in the open:
  state the rule you implement and the measurement behind it.
- **Geometry and the memory budget.** The session fixes
  geometry and capacities up front and chooses its bounded
  memory budget before accepting driver geometry
  (research/15 ruling). A core stop is session-fatal with
  state preserved for diagnosis.
- **Publication and input.** Title publication from the
  core's labels to the display; input events routed per
  research/05's one-route rule (text input reaches the core
  by exactly one route).

## Testing (against the fake, end-to-end)

- Drive the real session layer against the 2.1 recording
  fake: a scripted shell-less byte source first, then a PTY
  pair. The 2.1 contract suite runs unchanged and stays
  green; where a 2.1 case exercised the minimal harness's
  stand-in behaviour rather than the session's, say so in
  the report and cover the behaviour at the session level.
- The Cycle 1 default suite re-runs unchanged at both
  levels.
- Expectations first: the end-to-end scenarios and their
  expected transcripts are written from research/05 and 12
  before the session code that satisfies them, in the 2.1
  manner.

## Deliverables

- The session layer in the repo under `nitty/src/` (a new
  module beside the settled core), its end-to-end tests,
  all passing at both optimisation levels.
- Report at `nitty/work/reports/2026-11-30-cycle2-session-layer.md`
  (first line = PR title): the design decisions above with
  their evidence, the frame-eligibility rule and its
  measurement, the memory budget chosen and its arithmetic,
  any contract gaps found (contracts win; gaps are
  findings), calibration as before, compiler faults first
  if any.
- Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
