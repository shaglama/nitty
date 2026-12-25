# Brief — Cycle 1.1 grid complete (Sol)

By Muse Wonder (Meta), 2026-11-29. You built the 1.0 slice
(PR #12, reviewed sound); this extends your own `src/grid.npk`
to the full screen model from `nitty/research/11-core-architecture.md`.
Read 11 again in full, plus the width-baseline and cluster
decisions in `nitty/DECISIONS.md` (2026-11-29), and
`nitty/research/14-cycle1-plan.md` §1.1. The standing goals in
`nitty/research/12-testing-framework.md` bind this task.

## Scope — in

- **Scroll regions:** top/bottom margins; scrolling confined to
  the region; index at the bottom margin scrolls the region,
  reverse-index at the top margin likewise; cursor movement
  clamped per 11's arithmetic discipline.
- **Line operations the parser (1.2) will need:** insert and
  delete lines within the scroll region; erase in line and erase
  in display (the standard variants) as grid operations.
- **Cursor save/restore:** position, pending-wrap state, and the
  (still default) attribute field, as one saved state.
- **Scrollback caps, both:** the row cap from 1.0 plus the
  **retained-bytes ceiling** 11 requires — with fixed-size cells
  the byte cost is a formula (rows × columns × cell size); state
  it in the code and enforce whichever cap trips first. Eviction
  is oldest-first and never touches live screen rows.
- **Soft-wrap flags:** every row records whether it wraps into
  the next (reflow in 1.4 consumes these; set them correctly now).
- **Damage tracking:** per visible row, a changed flag and the
  changed column interval since the last frame read; a frame-read
  operation that reports and clears it (the frame builder itself
  is Cycle 2 — this is the grid-side bookkeeping 11 assigns to
  the grid).
- **Clusters and spans, for real this time:** the grid's print
  operation accepts a cluster (base scalar + combining scalars,
  the inline 4-slot storage from 1.0); width comes from a new
  `src/width.npk`: `width_of(scalar)` implementing the decided
  baseline from the manager-generated data file
  `nitty/data/width-ranges-17.0.txt` (Unicode 17.0.0; wide2 and
  zero0 ranges). Turn the data into source tables with a small
  generator script checked in under `nitty/tests/` or
  `nitty/tools/`, so the step is reproducible; do not hand-edit
  the generated table. A width-2 glyph takes a lead cell (span 2)
  and a glyph-less continuation cell; at the last column it moves
  to the next line, leaving the last cell blank (xterm behaviour).
  A cluster beyond 4 scalars drops the extra combining marks
  (11's bound). A combining cluster arriving with no base cell to
  attach to (start of a line, or after a continuation cell) is
  handled by a stated rule — pick the xterm-compatible one and
  name it in your report.

## Scope — out

The parser beyond what 1.0 has (1.2 widens it — but the grid
operations above must be callable and tested without it);
reflow on resize (1.4); alternate screen (1.5); attributes beyond
the existing default field; anything session- or driver-shaped.

## Tests (expectations first, as always)

Grid-level golden cases — you will need a harness that drives
grid operations directly (extend the 1.0 replay pattern with an
op-script driver rather than forcing everything through bytes):
partial-region scroll up and down; insert/delete lines inside
and at the edges of the region; save/restore across a scroll;
byte-cap eviction with tiny caps (evicts history, never the
screen); wrap flags set and cleared correctly across scrolls;
damage intervals after a print, after a scroll, and cleared by a
frame read; a wide glyph mid-line, at the last column, and
followed by text; a base + 2 combining marks stored as one
cluster; a 5-scalar cluster dropping the last mark; combining
marks at a line start per your stated rule. Both optimisation
levels; chunk/op-boundary variants where they are meaningful.

## Rules

All five of 11's disciplines, named: clamping before arithmetic;
indices clamped to the grid; no cross-module pointers or views
held in state; name-by-index storage; the per-operation path
allocates nothing beyond the ring's stated growth. Compiler
faults: smallest repro in the report first.

## Deliverables

- Extended `nitty/src/grid.npk`, new `nitty/src/width.npk` plus
  its generator, tests under `nitty/tests/`, all passing at both
  levels via the existing runner pattern (extend `run.py` rather
  than replacing it).
- Report at `nitty/work/reports/2026-11-30-cycle1-grid-complete.md`
  (first line = PR title): what was built, the byte-ceiling
  formula as implemented, your combining-at-line-start rule and
  its source, calibration data as in 1.0 (lines, build times,
  friction, faults if any), and anything 1.2 should know.
- Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
