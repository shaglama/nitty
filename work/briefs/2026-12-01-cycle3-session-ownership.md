# Brief — Cycle 3.1: rebudget and session ownership

Worker: Sol. Plan: [research/19](../../research/19-cycle3-plan.md)
§3.1, rulings 1 and 2. Pin `3a45b7c4`, both levels, standing test
goals (research/12). Cycle 2 is accepted (research/18); this is the
first building slice of Cycle 3.

## Why this slice is two parts, in this order

The 2.2 session envelope — 79,480 of 80 KiB budgeted, 2,440 bytes
of headroom at the recorded geometry — was sized for one session.
Cycle 3 multiplies sessions. **Part A sets the new budgets before
Part B allocates anything** (research/19 ruling 1). If Part A's
numbers cannot be defended, stop and report rather than sizing
Part B by feel.

## Part A — the rebudget study (deliverable: a section of the report)

- Inventory what one session costs today, from the code: core state
  (grid, scrollback, parser), session-module state, staging and
  reply queues, at the 2.2 calibration geometry. Measured or count
  from the structures; do not estimate from memory.
- Propose, with the reasoning attached to each number: a cap on
  simultaneous sessions/panes (tabs × splits as one pool or two —
  say which and why), a per-session envelope, an aggregate
  envelope, and the storage depths later slices will draw from
  this budget (title-stack depth and bytes for 3.4, per-session
  staging). Every number traces to a structure size, a format
  limit, or an explicit product choice stated as one.
- Write the proposed budget as DECISIONS-ready text in the report.
  The manager records it in DECISIONS at review; Part B must
  conform to the numbers you proposed, and the report must say
  where reality differed from the proposal, if it did.

## Part B — session ownership

- The session layer and host carry up to the Part A cap of
  sessions in one window/process. Exactly one session is active:
  keyboard input routes to the active session only; each session's
  PTY output, resize and lifecycle stay its own — no cross-talk in
  either direction, including when a session exits beside live
  ones and when the window closes with sessions live.
- Creating a session beyond the cap refuses visibly (the refusal
  is surfaced through the existing drop/fault discipline, never
  silent, never a crash).
- Define — in the report, as design text 3.4 will implement —
  effective focus (window focused ∧ pane active, research/19
  ruling 2) and title ownership (the window title follows the
  active session) as ownership rules over this slice's routing.
  Do not emit focus-report bytes or title-stack behaviour here;
  those are 3.4.
- Extend the recording fake to multiple sessions and the contract
  suite with multi-session cases: two fake sessions interleaving
  input, output, resize and exit without cross-talk; activation
  switching; cap refusal; window close with live sessions.
  Fake-before-real as always: the real host passes the same
  contract cases unchanged, headless where the sandbox requires
  it; the manager re-runs the native window cases on her VM.
- Session suites extended likewise; Cycle 1 and Cycle 2 suites
  stay green unchanged. No change to the core's VT behaviour, no
  TERM/DA change, no configuration-file parsing (3.3) — spawn
  parameters may be structured in anticipation, nothing more.

## Report

`work/reports/2026-12-01-cycle3-session-ownership.md`: the Part A
inventory and budget proposal, what Part B built, case counts per
suite per level with the calibration table in the established
style, every divergence or surprise dispositioned, and the
focus/title ownership definitions. No compiler faults expected;
report any immediately if one appears.
