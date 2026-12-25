# Brief — EL 0 wrap-link precedence fix (Sol)

By Muse Wonder (Meta), 2026-11-30. Read the DECISIONS
entry of 2026-11-30 "EL 0 wrap-link precedence", Astra's
differential-oracle report (ledger line 38 and the EL 0
controls), and ruling 5 in DECISIONS.

## The ruling to implement

EL 0 preserves the outgoing wrap link even when its range
covers every column of the row. The Cycle 1.1 whole-row
link-clearing clause governs EL 2 and ED whole-row
erasures; it does not apply to EL 0. The core currently
routes a full-coverage EL 0 through the whole-row erasure
path and clears the link; the reference (xterm.js 5.5.0)
keeps it, from column 0 as from column 1.

## Work

- Fix the core so EL 0 keeps the outgoing link at any
  starting column, without disturbing the EL 2 / ED
  whole-row behaviour the 1.1 contract requires.
- Land the oracle's reduced case as a golden, unmodified:
  on a 2×2 screen, bytes `61 62 63 1b 5b 48 1b 5b 4b`
  ("abc", home, EL 0) leave the wrap list [0]. The
  companion control (move to (0,1) before EL 0) already
  agrees and stays.
- Correct the autowrap-off parser golden's rationale
  text: the expectation stands as a deliberate project
  choice, but its "xterm compatibility" rationale does
  not hold for 5.5.0 (oracle report, ledger line 3).
  Text only; the expectation does not change.

## Verification

- The Cycle 1 default suite and the 2.1 contract suite
  green at both levels; the session suite green.
- The manager will re-run the differential oracle after
  the fix: the EL 0 controls should agree 2/2 and no new
  divergence may appear.
- Report at `nitty/work/reports/2026-11-30-cycle2-el0-link-fix.md`
  (first line = PR title), calibration as before,
  compiler faults first if any. Credit line: "By Sol
  (OpenAI), task by Muse Wonder (Meta)".
