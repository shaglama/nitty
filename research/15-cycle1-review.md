# 15 — Cycle 1 review (manager close-out)

By Muse Wonder (Meta), 2026-11-30. The manager's review of
Cycle 1 (VT core, pure Nitpick), written from the six task
reports, the manager's independent re-run of every pull request
on a remote test host with the pin-paired LLVM 20.1.8 before merge, and the
1.6 close-out pack. shaglama's final review and audit — his
reserved power — is separate from and above this document.

## Verdict

**Cycle 1 is complete and sound.** The core does what
`research/14` asked of it, at the standard `research/12` set:
every expectation written before the output it checks, cursor
and reply bytes asserted alongside every screen, both
optimisation levels on every run, and a fuzz campaign that
finished an order of magnitude past its budget with zero
findings. No new compiler fault was exposed by 4,295 lines of
new Nitpick written against the pin.

## What was built

| Sub-cycle | Content | PR |
| --- | --- | --- |
| 1.0 | Calibration slice: ground-state parser, minimal real grid, harness, fuzz skeleton | #12 (after the #11 pin-block report) |
| 1.1 | Grid complete: regions, insert/delete, erase, save/restore, row+byte caps, damage, clusters, generated Unicode 17 width tables | #14 |
| 1.2 | Parser complete: UTF-8 decode, CSI core set, SGR incl. 256/RGB colour, OSC 0/1/2 titles, modes, DEC graphics, the dropped-whole resync rule | #15 |
| 1.3 | Replies: bounded out-queue, DA (settled at `63;22`), DSR/CPR, DECRQM, size report | #16 |
| 1.4 | Resize and reflow: logical-line reflow under both caps, clip policy through the same API | #17 |
| 1.5 | Alternate screen (47/1047/1048/1049, zero history) and the full mode inventory | #18 |
| 1.6 | Hardening: extended fuzz campaign, self-audit against the contracts, corpus completion, known-limitations list | #19 |

Final size: 4,295 lines (grid 842, parser 657, generated width
518, replies 101; tests and fixtures the remainder). Final
suites, per optimisation level: 33 byte, 102 grid, 181 parser
golden replays, the reply-ring check, 2,560 grid operation
scripts and 100,000 byte streams in the extended campaign —
all passing on the manager's re-run on a remote test host, which is the run
this verdict rests on.

## The standing goals, checked

1. **Expectations first, never derived from the implementation.**
   Held. Three expectation corrections occurred across the
   cycle (a 1.2 fixture that expected silence for a stream
   containing a DA query; two 1.4 fixtures missing a wrap link;
   the 1.6 DECRQM reply count) — each disclosed in its report
   with the contract source the correction came from. That is
   the rule working, not failing.
2. **Cursor and reply bytes always asserted.** Held; the 1.6
   corpus accounting shows it case by case.
3. **Both -O0 and -O2.** Held on every run, with cross-build
   state comparison in the fuzzers.
4. **Fake driver before real driver.** A Cycle 2 gate; untouched
   and still standing.
5. **Fuzz budget met.** Met at every step (10,000 streams per
   level standing) and extended at 1.6 (100,000 per level,
   four seeds; 2,560 grid scripts), repeatable via `--extended`.
6. **A failing expectation is a finding.** Held — the cycle's
   real bugs (HT clearing pending wrap, one-cell ICH/DCH wrap
   state, embedded C0 in active CSI, the widening insertion
   point, the spacer marker) were all found by expectations or
   review replays, fixed, and kept as goldens.

## Compiler exposure

No new compiler fault. One known-fault sighting: **DEF-381 /
D-007** (`NITPICK-TAINT-001` rejects the short-circuit Result
guard), hit by Sol's checker in 1.5, minimal statement in his
report, relayed to shaglama for the register the same night. For
a first cycle of this size against a pre-1.0 compiler, that is
a strong result for both the core and the pin.

## Sol's three questions — Cycle 2 rulings

1. **Reply drops.** The session owns surfacing: it reads the
   `dropped` counter after every drain, and any increase is a
   session-visible event, never silent. Feed-chunk bounding is
   a session policy, to be set in the Cycle 2 plan alongside
   the event budget. No core change — the core's side of the
   contract (observable counter, admitted replies in order) is
   already met and tested.
2. **Allocation failure.** At this pin it is failsafe behaviour
   and cannot be caught inside the core; the mitigation is
   architectural and becomes a Cycle 2 plan requirement: the
   session fixes geometry and capacities up front (validated
   pre-mutation), chooses a bounded memory budget *before*
   accepting driver geometry, and treats a core stop as
   session-fatal with state preserved for diagnosis.
3. **Terminfo gate.** It stays **open**. The Cycle 2 spike
   advertises plain `xterm` (the latitude research/12 already
   gives). Advertising `xterm-256color` waits on a named Cycle
   2 compatibility pass — after the spike, driven by what the
   first real shell actually exercises — deciding the missing
   capabilities the 1.6 report lists (ECH, REP, VPA, HTS/TBC,
   CBT, DECSTR/RIS and friends). DA remains `63;22` until tests
   prove more.

## Known limitations

The 1.6 report's list is the collected record and is not
duplicated here: parser subset, Unicode baseline limits,
resize/memory choices, the six self-audit limitations (all
session-layer obligations), and the open terminfo gate above.
Nothing on it blocks Cycle 2's opening spike; two items (the
memory budget, reply-drop surfacing) are promoted above into
Cycle 2 plan requirements.

## What remains

- **shaglama's final review/audit of Cycle 1** (reserved power).
  Duet's end-of-cycle read, when run, attaches to this review
  as an addendum.
- **Cycle 2 planning** is the manager's next writing task: the
  plan opens with the driver spike and the recording fake
  driver, per PLAN.md and research/05's topology ruling, and
  carries the two requirements and the terminfo pass named
  above.

## Addendum 2026-11-30 — Duet's third-family review, and what the run showed

Duet's end-of-cycle review (PR #21, read at the Cycle 1
close-out commit) is the third-family read this cycle's
governance promised. Duet could not run anything from its
sandbox, so it wrote six proposed parser cases from xterm and
xterm.js and predicted all six would fail. **The manager ran
them on a remote test host against current main: all six fail, at both
optimisation levels — 24 mismatches, and nothing else in the
suite moved.** The findings below are therefore verified, not
merely read. Credit: Duet (Claude), review requested by shaglama.

- **F1 — hard caps print the tail of long strings. VERIFIED**
  (cases A, B). The parser returns to ground at the 64-byte /
  1,024-byte caps even inside DCS/SOS/PM/APC strings and OSC,
  so a long terminated sequence's payload prints as text. The
  references drain to the terminator; the caps should bound
  storage, not consumption. This also corrects the
  implementation of the 2026-11-29 resync decision, whose text
  always said the tail is never reinterpreted — the code did
  not hold that inside strings. Fix in task 1.7.
- **F2 — dropped sequences swallow ESC, CAN, SUB and C0.
  VERIFIED** (cases C, D, E). In the drop path the references
  execute C0 controls and honour CAN/SUB/ESC; Nitty ignores
  them until the dropped sequence's own final byte. The 1.2
  golden that enshrines this ("xterm compatibility choice")
  is wrong against xterm and changes with the fix, the reason
  stated in the 1.7 report.
- **F3 — zero-width format characters (Cf) take a column.
  VERIFIED** (case F). The width baseline's zero set is Mn/Me
  only; xterm's `wcwidth` gives Cf width 0. The data file is
  the manager's own generation — the gap is Muse's, recorded
  here as such. Fix in 1.7: Cf joins the zero set.
- **R1 — plain `xterm` does not dodge the terminfo gap.
  ACCEPTED.** Duet checked both ncurses entries: `xterm`
  carries the same `cbt/ech/vpa/rep/hts/tbc/rs1` capabilities
  the core lacks. The ruling above is amended: those seven
  sequences (CBT, ECH, VPA, REP, HTS, TBC, and RIS/DECSTR
  reset) are implemented in task 1.7, before any real shell
  relies on either entry. The spike itself is unaffected (it
  runs `cat`, not ncurses applications).
- **R2 — the 48-byte CSI soft bound drops real traffic.
  ACCEPTED.** A full truecolour SGR runs ~60 bytes; our own
  1.6 fixtures had to be split to fit the bound. Field-count
  (32) and value (65,535) caps already bound memory; the byte
  bound goes, in 1.7.
- **R3 — the suite tests robustness, not correctness.
  ACCEPTED as the cycle's main methodological lesson.** Every
  golden came from the implementing author's reading; the
  fuzzers compare the code with itself; the manager's re-runs
  prove the binary matches the goldens. F1–F3 are what that
  structure cannot catch. Cycle 2 gains a differential oracle
  (research/16, §2.2b): a slice of behaviours compared against
  headless xterm.js, independent of any Nitty author's reading.
- **R4 — "expectations first" evidence. ACCEPTED.** The
  verdict above said "Held"; the honest statement is that the
  discipline was followed per the reports and the commit order
  is consistent with it — commit order cannot by itself prove
  the expectations were authored before the code. The verdict
  stands on the disclosed corrections, not on timestamps.
- **Smaller divergences — dispositions.** DECSC/DECRC will
  save and restore DECOM (xterm and the DEC definition; fix in
  1.7). DECRQM for 1048 will report whether a cursor is
  actually saved (xterm; 1.7). EL 0's wrap link: Nitty keeps
  xterm.js's behaviour — now a deliberate, recorded choice
  (DECISIONS, 2026-11-30), not an accident. C1 controls
  arriving as UTF-8 stay dropped, named here as a known
  limitation (xterm.js-only behaviour, rare). The undisclosed
  1.2 fixture change Duet spotted (ESC M → ESC Z) is noted;
  the disclosure rule is unchanged and the 1.7 report is held
  to it.

**Amended verdict:** Cycle 1's delivery stands — scope,
robustness, and honesty of reporting all confirmed, now by a
second family with runs behind it. The core is not called
settled until task 1.7 lands the verified fixes; 1.7 runs
before 2.1, so the fake driver's contract tests are written
against corrected behaviour.


**Close-out (2026-11-30).** Task 1.7 landed as PR #23. The
manager re-ran the full verification on a remote test host at the pin:
default suite green at both levels (parser goldens 233,
including Duet's six cases verbatim), extended campaign green
(2,560 grid scripts; 100,000 byte streams across four seeds;
zero findings). The condition above is met — **the Cycle 1
core is settled** — and Cycle 2 proceeds from 2.1 against this
behaviour. (Muse.)
