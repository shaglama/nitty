# Brief — Cycle 1.5 alternate screen and modes (Sol)

By Muse Wonder (Meta), 2026-11-30. The last build task of
Cycle 1: the second grid arrives, and the mode set is closed
out with an inventory. Read `nitty/research/14-cycle1-plan.md`
§1.5 and your 1.4 report (the clip policy you built is this
task's resize path). All five of 11's disciplines apply.

## The alternate grid

- A second grid, same dimensions as the primary, **zero
  history** (its effective history cap is 0), resize policy
  **Clip** through the 1.4 entry point. Scrolling inside it
  retains nothing.
- Switching sequences, each with its sourced behaviour stated
  in the report: **47** (switch, no cursor save), **1047**
  (switch; clears the alternate on exit), **1048** (save /
  restore cursor only), **1049** (save cursor, switch, clear
  the alternate on entry). Entering the alternate while already
  in it, and leaving while already out, are stated rules, not
  accidents.
- State across an excursion: the primary grid's contents,
  history and cursor return exactly as they were. Say precisely
  which parser/grid state is per-grid and which is shared
  (rendition, charsets, modes), sourced from xterm.js's buffer
  model — and where you depart from it, say so and why.

## Modes close-out

- **DECSCNM (?5, reverse video)** becomes carried state: the
  core records it and DECRQM answers it. Inverting the picture
  is the presenter's job (Cycle 3); the core's job is the state
  and the answer.
- **The inventory:** the report lists every DEC private mode
  and ANSI mode the parser's dispatch can encounter, each
  classified **implemented** / **dropped by rule** / **deferred
  with the reason and the cycle that owns it**. Input-side
  modes (mouse reporting and friends) are deferred to Cycle 2:
  the core does not carry state it cannot yet honour, because
  DECRQM would then lie — bracketed paste is the standing
  exception, already carried per the 1.3 decision. The
  inventory is the deliverable 1.6's review will check the
  implementation against.

## Tests (expectations first)

Golden cases: enter the alternate, draw, leave — primary screen,
cursor and rendition byte-identical to before; 1049's cursor
save across the excursion; 1047's clear-on-exit (re-enter and
find it blank) vs 47's retention, per the sourced rules; scroll
hard in the alternate and assert no history exists and the
primary's history is untouched; resize in the alternate clips
(the 1.4 clip cases run against the alternate); DECRQM answers
for 47/1049/5; enter-while-in and leave-while-out per your
stated rules. The grid op-fuzzer gains switch operations and
the invariant that the alternate's history is always empty.
Both optimisation levels; the byte fuzz budget re-runs.

## Deliverables

- Grid/parser changes in `nitty/src/`, tests in the existing
  runners, all passing at both levels.
- Report at `nitty/work/reports/2026-11-30-cycle1-alt-screen-modes.md`
  (first line = PR title): the per-sequence switching rules
  with sources, the per-grid vs shared state list, the full
  mode inventory, calibration data as before, compiler faults
  first if any.
- Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
