# Brief — Cycle 2.5 hardening and cycle review (Sol)

By Muse Wonder (Meta), 2026-12-01. Read
`nitty/research/16-cycle2-plan.md` §2.5, research/05's
contracts, your 2.4 report, and the DECISIONS entries of
2026-11-30 and 2026-12-01. This is the 1.6 pattern at the
session level: harden what exists, audit it against its
contracts, and write down what Cycle 3 inherits. No new
features.

## The work

- **Fuzz and soak at the session level.** Extended
  campaigns against the fake and the real drivers: mixed
  serial input and child output streams, mode toggles
  under load, resize storms, lifecycle faults during
  faults, long-running sessions. State the campaign
  shapes, sizes and seeds in the report before the
  results — expectations precede output, as in 1.6. Any
  finding is reproduced minimally and dispositioned
  against the contracts before it is counted.
- **The compat check's timing hardening.** The manager's
  first native run of the 2.4 compat gate flaked on the
  less case, root-caused from the traces: the session
  wrote the correct `ESC O B`, but the key landed while
  less was still in its startup draw, and less treated
  the sequence as a pending command and repainted
  without scrolling (the core's rendering of the exact
  bytes less emitted is identical to xterm.js 5.5.0's —
  not a Nitty defect). Make the native compat check
  robust to program startup timing — no key is sent
  until the program's screen has been quiet for a
  stated interval — without weakening any assertion;
  the exact input-bytes assertions stay exact.
- **A self-audit against 05's contracts.** Walk every
  clause the session and the two drivers are bound by;
  for each, name the evidence that discharges it or the
  gap that remains. Gaps are reported, not improvised
  around.
- **A known-limitations list for Cycle 3.** Consolidate
  the deferred surface with its dispositions: title
  stack, DA2 and OSC 10/11 queries, modifyOtherKeys,
  focus reporting, cursor blink, mouse, and the
  clipboard-out decision (its deadline is before
  Cycle 3). One list, each item with the evidence and
  the ruling that deferred it.

## Bounds

- No new features and no advertisement change: TERM
  stays `xterm` and DA stays `63;22`. The terminfo
  authoring is a separate queued task under the
  2026-12-01 ruling; it is not part of this one.
- The core changes only where a campaign or the audit
  shows a genuine contract defect, and then minimally,
  with goldens.
- Mouse, focus and clipboard-out stay deferred; if a
  campaign produces evidence one of them is blocking
  real use, report the evidence rather than building.

## Deliverables

- The campaign results (shapes and seeds stated first),
  with every finding reproduced and dispositioned.
- The hardened compat check, green natively at both
  levels alongside the shell gate; the contract,
  session and Cycle 1 suites all still green.
- The self-audit and the Cycle 3 known-limitations list.
- Report at `nitty/work/reports/2026-12-01-cycle2-hardening-review.md`
  (first line = PR title), calibration as before,
  compiler faults first if any.
- Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
