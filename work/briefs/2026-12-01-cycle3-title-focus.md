# Brief — Cycle 3.4: title stack and focus

Worker: Sol. Plan: [research/19](../../research/19-cycle3-plan.md)
§3.4 and ruling 2, on 3.1's ownership definitions, 3.2's layout and
3.3's configuration. Pin `3a45b7c4`, both levels, standing test
goals (research/12). Sequenced after 3.3; do not start until 3.3
is merged.

## Scope

- **Title stacks, per session.** Each session owns a window-title
  stack and an icon-title stack, driven by the window-ops controls
  (push `CSI 22 ; 0/1/2 t`, pop `CSI 23 ; 0/1/2 t`), seeded from
  the session's current title at session start. Indexed access is
  out (ruling 3). The stacks allocate inside the 32,064 bytes 3.1
  reserved for them in the per-session envelope — four saved
  labels per stack, each up to a full 1,000-scalar label; no
  envelope grows. Behaviour at the boundaries is part of the
  work: pushing onto a full stack and popping an empty one each
  get a defined, fixture-tested behaviour, matching the reference
  (xterm) unless the reserved depth forces a divergence, which
  the report names.
- **Settle the initial label.** 3.1 recorded that the parser
  represents a startup label and an explicit empty label with the
  same zero length. With a stack seeded from the current title,
  that distinction is now observable. Settle the model (a
  has-label state, or startup-is-the-empty-label), document it,
  and fixture the difference.
- **Focus reporting.** Mode 1004 (`CSI ? 1004 h/l`) is per
  session: a child that enables it gets `CSI I` / `CSI O` for its
  own session's effective focus — window focused ∧ pane active
  (ruling 2) — under 3.1's recorded rules: serial event order,
  loss to the old pane before gain to the new on an activation
  switch, transitions only, no synthetic event at enable, and a
  session whose child never enabled it hears nothing. Window
  focus itself arrives from the host as it does today.
- **Title ownership, as defined in 3.1.** The active session owns
  the window title; a background session's label updates are
  stored against that session and become eligible when it is
  activated; the 3.2 tab strip reads the same per-session labels.
  A stack pop restores that session's saved label, never another
  session's.

## Bounds

- The 32,064-byte title reserve is the budget: stack storage,
  label bytes and focus state are accounted against it and the
  per-session envelope in the report. The shared envelope had
  1,136 bytes outside its reserve after 3.3 — this slice should
  need none of it; if it does, stop and report rather than
  growing silently.
- Any wire or contract change is append-only with the standing
  VERSION/feature-bit discipline, fake-before-real.
- No OSC 10/11 (3.5), no user copy (3.6), no configuration
  changes, no third session.

## Gates

- Fixtures at both levels, stimulus and oracle shared across
  drivers: push/pop on window and icon stacks independently,
  seeding, full-stack and empty-stack behaviour, the settled
  initial-label cases, a background session's title update
  becoming visible on activation, a pop restoring the owning
  session's label only.
- Focus cases: enable per session independently (one child
  enables, the other does not), window focus loss/gain, tab
  switch and split focus switch ordering (loss before gain),
  no event at enable, no repeats on a non-transition.
- Native: a real program in each pane setting titles, pushing
  and popping, and toggling mode 1004, through the production
  window at both levels.
- All prior suites green unchanged; the campaign runs on the
  final code.

## Report

`work/reports/2026-12-01-cycle3-title-focus.md`: what was built,
the boundary behaviours chosen and their reference basis, the
initial-label model as settled, the accounting against the
32,064-byte reserve, case counts per suite per level with the
calibration table, and every surprise dispositioned. No compiler
faults expected; report any immediately if one appears.
