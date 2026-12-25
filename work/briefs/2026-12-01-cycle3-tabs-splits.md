# Brief — Cycle 3.2: tabs and split panes

Worker: Sol. Plan: [research/19](../../research/19-cycle3-plan.md)
§3.2, on 3.1's merged ownership layer (PR #33) and the budget
recorded in DECISIONS 2026-12-01. Pin `3a45b7c4`, both levels,
standing test goals (research/12).

## Scope

3.1 proved two sessions under one host with one visible pane.
This slice gives them their visible shape:

- **Tabs.** Both sessions presented as tabs in one window: a
  one-row tab strip drawn by the host, the active session's pane
  filling the rest of the window. A tab's label is its session's
  current window label (the parser's existing label; stack and
  focus semantics are 3.4, not here).
- **One split.** The two sessions side by side in one window —
  a vertical divider, equal halves — both panes visible, each
  rendering its own session. Split and tab presentation are two
  layouts over the same two slots, switchable at runtime; going
  back to tabs keeps both sessions and their state.
- **Geometry.** Window resize distributes by layout: in tabs, the
  active pane takes the new geometry and a hidden pane is resized
  when it next becomes active, not while hidden; in split, both
  panes take their halves in the same batch. A pane's child is
  told its own geometry only (the per-session negotiation from
  3.1, unchanged). When a session exits: in split, the survivor
  expands to the full window; in tabs, the survivor becomes the
  single tab. Closing order and activation follow 3.1's rules.
- **Frames.** The presenter composites what is visible: the
  active pane in tabs, both panes in split. The 60/s shared limit
  and the frame-eligibility rule stand; a hidden session submits
  no frame. Frame state stays inside the existing retained-frame
  and Bridge arrangements — if compositing needs more than the
  shared envelope's reserve holds, stop and report rather than
  growing the budget silently.
- **Keys.** Existing bindings stand (Ctrl+Shift+T new session,
  Ctrl+Shift+Tab switch). Add bindings for entering/leaving the
  split and for moving pane focus within it, of your choosing;
  document them in the report and exercise them through the
  native probe. No mouse interaction with tabs or the divider in
  this slice (mouse reporting is out of Cycle 3 entirely).

## Bounds

- The two-session cap and the 208 KiB aggregate envelope stand.
  Layout state is accounted in the report against the shared
  envelope, byte by byte, as 3.1 accounted its state.
- Any wire or contract change is append-only with VERSION
  discipline as in 3.1, and fake-before-real applies to it.
- No configuration or profiles (3.3), no title-stack or focus
  bytes (3.4), no third session, no second window, no detachable
  panes, no adjustable split ratio — equal halves is this slice's
  recorded simplification.

## Gates

- New layout cases in the established style, stimulus and oracle
  shared across drivers: split geometry distribution, tab switch
  with geometry restore, window resize in both layouts, session
  exit in split (survivor expands) and in tabs, layout switching
  with state preserved, hidden pane receiving no frame and no
  resize.
- Native: a shell check with two shells in a split — typing
  routes to the focused pane, output stays in its own pane — and
  across tabs, at both levels, through the production window.
- All Cycle 1 and Cycle 2 suites and the 3.1 ownership cases stay
  green unchanged; the campaign runs on the final code.

## Report

`work/reports/2026-12-01-cycle3-tabs-splits.md`: what was built,
the layout state accounting against the shared envelope, case
counts per suite per level with the calibration table, the key
bindings chosen, and every surprise dispositioned. No compiler
faults expected; report any immediately if one appears.
