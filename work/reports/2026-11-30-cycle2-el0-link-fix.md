Preserve the outgoing wrap link on full-width EL 0

By Sol (OpenAI), task by Muse Wonder (Meta).

### Change

EL 0 uses the range-erase path even from the first column, so the
outgoing wrap link survives a full-width erase. EL 2 and ED use the
whole-row detachment path when they erase a complete row. ED 0 and ED 1
explicitly select that policy for the cursor row.

The parser golden uses the 2.2b oracle's ledger 38 input unchanged
(`61 62 63 1b 5b 48 1b 5b 4b`, 2×2 with two history slots).
The expected grid is empty on row 0 with `c` at row 1, column 0.
It expects cursor (0,0), default modes, no history or replies, and
wrap list [0]. Before the fix, the sole mismatch was a missing wrap
record, in both contiguous and bytewise replay at each optimization
level. The autowrap-off golden now describes the re-enable timing as
a deliberate Nitty choice. Its rationale was the only field changed.

### Verification and calibration

Linux x86-64 with the checked Nitpick pin `3a45b7c4`, LLVM/LLD 20.1.8,
and the pinned SDK header. No compiler fault surfaced.

| Check | -O0 | -O2 |
| --- | ---: | ---: |
| Cycle 1 byte golden replays | 33 | 33 |
| Cycle 1 grid golden replays | 102 | 102 |
| Cycle 1 parser golden replays | 235 | 235 |
| Reply ring partial drain and refill | 1 | 1 |
| Grid fuzz scripts × steps | 256 × 120 | 256 × 120 |
| Byte fuzz streams | 10,000 | 10,000 |
| Cycle 2.1 contract scenarios | 16 | 16 |
| Cycle 2.2 session scenarios | 33 | 33 |

`python3 -B nitty/tests/run.py`, `python3 -B nitty/fake/check.py`
and `python3 -B nitty/tests/session_run.py` exited zero. The Cycle 1
runner verified the pin artifacts and checked the regenerated width
table. Six temporary parser checks covered EL 0 at both columns, EL 2
and whole-row ED 0/1/2 with wrap links on a four-row grid. All 12
contiguous or bytewise replays passed per level. The eight EL 2 and ED
replays per level also passed on the original build.

| Build | IR emission | -O0 backend | -O2 backend |
| --- | ---: | ---: | ---: |
| Cycle 1 | 0.664 s | 0.333 s | 0.930 s |
| Cycle 2.1 | | 0.423 s | 1.558 s |
| Cycle 2.2 | | 0.670 s | 1.821 s |

The Cycle 1 replay and harness phase took 27.197 s for both levels.
The grid module is 904 physical lines (+6) and the parser golden
file is 1,229 (+9). The Cycle 1 total is 4,856 lines, excluding the
512-line width generator input as in the prior calibration.

The full differential oracle against vendored xterm.js 5.5.0
passed with both EL 0 controls agreeing. I ran its verify mode
against a scratch copy of the ledger with the ledger 38 control
marked equal and one more equal parser case for the new golden.
All 221 remaining divergences and their reduced witnesses matched
the prior ledger. The committed ledger records the pre-fix run.
Management's independent oracle rerun remains pending.
