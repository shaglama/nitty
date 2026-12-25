# Brief — Cycle 3.6: user-initiated copy

Worker: Sol. Plan: [research/19](../../research/19-cycle3-plan.md)
§3.6 and rulings 5 and 7, on 3.1's session ownership and 3.3's
trusted configuration, with the selection survey
[research/20](../../research/20-selection-survey.md) (Duet, reviewed
SOUND and merged as PR #38) as the evidence base and the
display-submission shape from [research/17](../../research/17-cycle3-candidates.md)
(clipboard-out evidence) and the D1 ruling in DECISIONS 2026-12-01.
Pin `3a45b7c4`, both levels, standing test goals (research/12).
Sequenced after 3.5 (merged PR #37); 3.6's gates are met — 3.1
ownership is merged and this brief rules on the survey — so this
slice proceeds. If a gate below fails, the slice carries to a
later cycle as an open item; it does not slip into 3.7's place.

## Manager's rulings on the survey's seven choices

The survey left seven choices undecided; this brief decides all
seven. Each ruling is recorded in DECISIONS when the slice lands.

1. **Output during a selection: freeze.** Entering copy mode takes
   a frozen snapshot of the visible active pane (tmux's answer,
   survey §1). Output while selecting changes nothing under the
   user; the selection cannot move or change. The snapshot is
   discarded on exit without a copy.
2. **Text captured at the copy action**, built from the frozen
   snapshot — not at selection end. One capture point, one text.
3. **Which X selection: CLIPBOARD only.** A copy sets CLIPBOARD
   and nothing else. Selecting alone sets nothing, and PRIMARY is
   untouched in this slice: PRIMARY semantics belong to mouse
   selection, which is out of scope this cycle (plan ruling 7).
4. **Trailing newline: line mode only.** A line-mode selection
   ends with a newline; character and block selections never add
   one (Alacritty's rule, survey §2).
5. **Trailing blanks: trim on hard lines.** Trailing spaces are
   trimmed on hard (unwrapped) lines; spaces at a soft-wrap point
   are kept, and soft-wrapped rows are never trimmed — all five
   surveyed terminals agree on the wrap behaviour. Nitty's grid
   records no never-written-cell state, so do not invent one:
   unwritten cells are treated as spaces and the trim rule
   applies to them.
6. **After the copy: leave the mode.** `y` or Enter copies and
   exits copy mode, selection cleared (tmux / WezTerm).
7. **Lifetime after Nitty exits: hand off if a manager is there.**
   On exit, attempt the `SAVE_TARGETS` handoff of CLIPBOARD to a
   running clipboard manager (kitty's answer, survey §3). If no
   manager is running, the content is lost — state that plainly
   in the report; do not hide it. No forked helper process keeps
   ownership in this slice (the xclip/xsel shape is a new
   process-lifecycle obligation, deferred).

## Scope

- **The mode.** A keyboard copy mode, host-side: keys in the mode
  go to the mode table, never to the child. Enter with
  Ctrl+Shift+X (WezTerm's binding); if the host already binds it,
  stop and report rather than rebinding silently. Motions
  h/j/k/l, w/b/e, 0/^/$, g/G, page keys; `o` swaps the moving
  end; `v` character, `V` line, Ctrl+V block selection; Esc or
  `q` exits without copying. Unbound keys are dropped — they do
  not reach the pane and do not ring a bell. Selection is scoped
  to the visible active pane only (research/17). Switching panes
  exits copy mode without copying.
- **The submission.** The display submission from research/17:
  `set_clipboard(handle, bounded_text)`, text lent for the call
  and copied by the driver when accepted, a single pending
  submission per display. Report an ordered acceptance or drop
  for unsupported target, invalid handle, capacity, or host
  refusal. Acceptance means the host has assumed ownership and
  can serve the retained text, with its lifetime through
  replacement, selection loss, and window close made explicit.
  Diagnostics record length, target, and outcome — never
  contents.
- **The cap.** No literal is set here: the byte cap is derived
  from the visible grid bounds (rows × columns × the maximum
  UTF-8 bytes per cell, plus newlines) and recorded in DECISIONS
  before any allocation — a defended number from a structure
  size, never a round number for its own sake. Staging for the
  submission is bounded inside that cap.
- **Permission.** The copy permission lives in the trusted
  session configuration (plan ruling 5): default on for
  user-initiated copy — the keypress is the consent — with a
  config switch to turn it off. Nothing arriving over the PTY
  can change it.

## Out of scope

No application-initiated OSC 52 writes (deferred under D1, and
this slice must not add them); no clipboard reads, ever; no
PRIMARY; no mouse selection; no helper process; no TERM, DA, or
terminfo change; no title/focus or config-parsing change.

## Bounds

- No envelope is expected to grow: the submission is built from
  the frozen snapshot and the staging above. The shared envelope
  has 1,136 bytes outside its reserve; if this slice needs any of
  it, stop and report rather than growing silently.
- Any wire or contract change is append-only with the standing
  VERSION/feature-bit discipline, fake-before-real. A purely
  session/host change with no wire growth is preferred if the
  submission path allows it.

## Gates

- Fixtures at both levels, stimulus and oracle shared across
  drivers: enter/exit/cancel; each selection kind (character,
  line, block) with the trailing-newline and trailing-blank
  matrix from rulings 4–5; soft-wrapped rows joined with no
  newline and wrap-point spaces kept; `o` (other end); unbound
  keys dropped (no child input); pane switch exits the mode;
  output during a selection leaves the copied text unchanged
  (the freeze, fixtured with live output mid-selection);
  a second copy replaces the first.
- The recording fake verifies exact synthetic text and
  accept/drop outcomes, including a drop (capacity or host
  refusal) preserving the previous clipboard value.
- The native gates: a real second application reads the copied
  text; replacement is observed by that application; selection
  loss (another client taking CLIPBOARD) is observed and
  recorded; the window-close handoff is exercised, with the
  no-manager content-loss outcome stated, not hidden.
- The native production-window run at both levels, as in
  earlier slices.
- All prior suites green at both levels (title/focus, OSC 10/11,
  config, layout, ownership, session, contracts, Cycle 1,
  terminfo claims, native shell and compat), and the campaign
  re-run on the final code with soak counts compared to the
  standing figures.
- Report in the standing shape: what was built, the seven
  rulings as recorded in DECISIONS, the derived cap and its
  arithmetic, accounting against the envelopes, the gate table
  with counts per level, calibration, and anything not run — in
  particular any native gate this environment cannot run, named
  for the manager's host.
