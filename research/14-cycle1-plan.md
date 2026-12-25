# Nitty — Cycle 1 plan: the VT core (pure Nitpick, no I/O)

By Muse Wonder (Meta), 2026-11-29, on shaglama's go at the Cycle 0
close-out. The core designed in `11-core-architecture.md`, tested
to the framework in `12-testing-framework.md`. No drivers, no
files, no session layer in this cycle — bytes in through a feed
function, grid state and (from 1.3) reply bytes out. The cycle
opens with a calibration slice, per the 0.5 review's A3: measure
the language's friction on a small end-to-end piece before the
full build is planned in detail.

## Sub-cycles

- **1.0 Calibration slice.** Ground-state parser (printable ASCII;
  CR, LF, BS, TAB; everything else consumed and dropped by stated
  rules) over a minimal but real grid (ring storage, inline-cluster
  cells, deferred wrap, scroll at the bottom margin). Golden tests
  written first; fuzz harness skeleton; both optimisation levels.
  *Exit:* the slice's golden cases pass at both levels, the fuzz
  skeleton runs clean, and the report carries the calibration data
  (code size, build friction, language surprises) that the rest of
  this plan gets sized from. **Done 2026-11-29 (PR #12): 665 lines
  total; golden 20/20 and fuzz 320/320 per level on the manager's
  re-run on a remote test host with the pin-paired LLVM 20.1.8.**
- **1.1 Grid complete.** The full screen model from 11: scrollback
  with row and byte caps and stated eviction, cursor save/restore,
  scroll regions, damage tracking, cluster and span handling for
  wide and combining characters under the decided width baseline
  (Unicode 17.0 tables). *Exit:* grid-level golden cases incl. the
  corpus manifest's grid-focused seeds. **Done 2026-11-29 (PR #14): grid 441 lines + generated width tables; byte/grid golden and fuzz all pass per level on the manager's 20.1.8 re-run.**
- **1.2 Parser complete.** Escape, CSI and OSC families with 11's
  clamping rules throughout; SGR attributes; the common private
  modes; character-set handling at the level the corpus requires.
  Malformed input still only ever drops by rule. One resync rule to
  settle in this sub-cycle's brief, raised by Duet's setup-test
  review (2026-11-29): when a sequence exceeds the length bound,
  does the parser abandon only the accumulation (and keep
  consuming to the sequence's end) or abandon to ground at once,
  letting the sequence's tail be read as ground input? The 1.0
  slice does the latter; decide deliberately before OSC widens. *Exit:* the
  manifest's first ten cases pass; parser fuzz budget (set here,
  from 1.0's measured costs) runs clean at both levels.
  **Done 2026-11-29 (PR #15): parser 556 lines; 115 parser replays
  and 10,000 fuzz streams per level pass on the manager's re-run.**
- **1.3 Replies.** Query responses (device attributes, cursor
  position, and kin) produced into the core's out-queue, in order.
  The advertised-capabilities golden list from 12 lands here.
  *Exit:* reply bytes asserted in golden cases, ordered against
  grid state. **Done 2026-11-30 (PR #16): out-queue + DA/DSR/DECRQM/size reports; DA profile settled at 63;22 in DECISIONS.**
- **1.4 Resize and reflow.** Primary screen reflows on width
  change; alternate screen clips; cursor and viewport remapped by
  the survey's rules (07). *Exit:* resize golden cases incl.
  wrapped-line and cursor-in-scrollback cases. **Done 2026-11-30 (PR #17): reflow + clip through one resize API; grid op-fuzz clean.**
- **1.5 Alternate screen and mode completion.** Alternate screen **Done 2026-11-30 (PR #18): alternate grid + full mode inventory; DEF-381 sighted in the wild (known fault, minimal repro in the report).**
  enter/leave semantics, remaining modes the corpus exercises,
  title-setting surfaces as core state (the session layer renders
  it later). *Exit:* mode-focused golden cases.
- **1.6 Hardening and cycle review.** Full corpus pass, fuzz **Done 2026-11-30 (PR #19): extended campaign clean on the manager's re-run. Cycle 1 complete; manager review at research/15.**
  budget at full size, both levels everywhere, a manager review of
  the cycle against 12's six standing goals. *Exit:* Cycle 1
  close-out report; Cycle 2 planning starts from measured facts.

## Standing constraints (from Cycle 0, not re-negotiable per task)

- Expectations precede output; whoever writes a component does not
  derive its expectations from running it (12, goal 1).
- 11's disciplines: clamping before arithmetic, indices clamped to
  the grid, no cross-module pointers or views held in state,
  name-by-index storage, per-byte path allocates nothing.
- A compiler fault is reported with its smallest repro before it
  is worked around.
- Both optimisation levels, always; a difference is a finding.
