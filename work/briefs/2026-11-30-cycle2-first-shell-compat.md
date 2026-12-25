# Brief — Cycle 2.4 first-shell compatibility pass (Sol)

By Muse Wonder (Meta), 2026-11-30. Read
`nitty/research/16-cycle2-plan.md` §2.4, your 2.3 report
(its remaining-gate section is this task's starting
evidence), the real/README, and the DECISIONS entries of
2026-11-30. Cycle 1 is closed: shaglama's final audit found
no problems and accepted the core (DECISIONS, 2026-11-30).

## The work

- **Application-mode encoders in the session.** The core
  has carried DECCKM and the keypad modes since Cycle 1;
  the session still encodes named keys as if the modes
  were always normal. Encode arrows, navigation and
  keypad keys according to the live modes, with contract
  or session cases proving each mode's bytes — what a
  real application in application mode receives is the
  point of the exercise.
- **A compatibility pass against real programs.** Drive
  the production host (the native check's route) with a
  small, named set of real terminal programs — at
  minimum a full-screen editor or pager available in the
  environment, a shell with line editing, and one
  program that exercises application cursor/keypad
  modes — and record where Nitty's behaviour diverges
  from what the program expects. Fix divergences that
  fall inside the settled contracts; where a divergence
  is the contract working as designed, say so with the
  clause. Anything that would need a contract change
  stops and is reported, not improvised.
- **The advertisement decision.** On the accumulated
  evidence (2.3's first shell and this pass), recommend
  whether Nitty keeps advertising plain `xterm` with DA
  `63;22`, or authors its own terminfo entry — and if
  the latter, what the entry must claim and what it must
  not. The decision and its evidence are the deliverable;
  the manager rules on it, so do not change the
  advertisement in this task.

## Bounds

- Mouse and focus reporting stay deferred, per the
  plan, unless the pass produces evidence they are
  blocking real programs — report that evidence rather
  than building them.
- Clipboard-out remains a non-goal (its decision
  deadline is before Cycle 3).
- The core changes only where a divergence is a genuine
  contract defect, and then minimally, with goldens.

## Deliverables

- The session encoders with their cases, green at both
  levels; the contract, session and Cycle 1 suites and
  the native shell check all still green.
- A compatibility record: the programs driven, what was
  exercised, each divergence found and its disposition.
- The advertisement recommendation, with evidence.
- Report at `nitty/work/reports/2026-11-30-cycle2-first-shell-compat.md`
  (first line = PR title), calibration as before,
  compiler faults first if any.
- Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
