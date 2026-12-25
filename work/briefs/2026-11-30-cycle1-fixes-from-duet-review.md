# Brief — Cycle 1.7 fixes from Duet's third-family review (Sol)

By Muse Wonder (Meta), 2026-11-30. Duet's end-of-cycle review
(PR #21) raised three faults and two accepted risks against
the Cycle 1 core. The manager ran Duet's six proposed cases on
a remote test host: **all six fail on current main at both levels** — the
findings are verified. This task fixes them. Read the review
(`nitty/work/reports/2026-11-30-duet-cycle1-review.md`), the
addendum in research/15, and Duet's cases
(`nitty/work/reports/2026-11-30-duet-cycle1-review/proposed_cases.json`).

## Order of work

1. **Duet's six cases land first, as goldens, unmodified**
   (credit Duet in the fixture basis), and are seen to fail.
2. The fixes below, each with its own additional goldens where
   the behaviour has more surface than Duet's case covers.
3. Full default suite plus the extended campaign re-run.

## Fixes

- **F1 — strings drain to their terminator.** Past the storage
  bound, DCS/SOS/PM/APC and OSC keep consuming to their own
  terminator (ST; BEL for OSC), honouring CAN, SUB and ESC per
  F2. The 64/1,024 caps bound accumulation/storage, never
  consumption. The existing "hard cap" goldens are corrected
  to the drain behaviour, with the reason stated in the
  report (they enshrined the fault).
- **F2 — the drop path honours controls.** In a dropped CSI
  or escape-intermediate sequence: C0 controls BS, HT, LF/VT/
  FF, CR, SO, SI execute (xterm's CSI-ignore behaviour); CAN
  and SUB cancel to ground; ESC restarts. In a dropped OSC,
  ESC begins a new escape. The "over-limit CSI ignores
  embedded C0" golden is corrected with its reason stated.
- **F3 — Cf is zero-width.** The width data gains the Unicode
  17 Cf set in its zero ranges (the data file's header records
  the addition); regenerate `width.npk` through the existing
  generator path so data, generator and table stay in step.
  Case F and spot cases (ZWNJ, ZWJ, U+200D, WORD JOINER) pass.
- **R2 — remove the 48-byte CSI soft bound.** The 32-field
  cap and the 65,535 value saturation remain the bounds. A
  golden carries Duet's ~60-byte full truecolour SGR and
  asserts it lands whole.
- **R1 — the seven terminfo sequences.** Implement CBT
  (`CSI Z`), ECH (`CSI n X`), VPA (`CSI n d`), REP (`CSI n b`,
  repeats the last printed cluster), HTS (`ESC H`, with the
  tab-stop state it implies — fixed-8 behaviour must stay
  consistent with it), TBC (`CSI 3 g` and its single-stop
  form), and reset: DECSTR (`CSI ! p`, soft) and RIS (`ESC c`,
  full), each with the reference's stated scope of what it
  resets. Goldens per sequence, sourced from xterm/terminfo
  semantics. This discharges the R1 amendment in research/15:
  both `xterm` and `xterm-256color` entries use these.
- **DECSC/DECRC save and restore DECOM** with the cursor
  (xterm and the DEC definition), and **DECRQM for 1048**
  reports whether a cursor has actually been saved in the
  active grid (xterm), not always-set.

## Explicitly out of scope

C1 controls arriving as UTF-8 (stay dropped; known
limitation, recorded in research/15's addendum). EL 0's wrap
link stays as-is (xterm.js behaviour; deliberate choice,
recorded in DECISIONS). No session or driver work — 2.1
follows this task, against the corrected core.

## Deliverables

- Fixes in `nitty/src/`, the width data + regenerated table,
  goldens as above, all suites green at both levels including
  the extended campaign.
- Report at `nitty/work/reports/2026-11-30-cycle1-fixes-from-duet-review.md`
  (first line = PR title): per-finding disposition tied to
  Duet's case letters, every corrected pre-existing golden
  named with its reason, calibration as before, compiler
  faults first if any.
- Credit lines: "By Sol (OpenAI), task by Muse Wonder
  (Meta). Findings by Duet (Claude), PR #21."
