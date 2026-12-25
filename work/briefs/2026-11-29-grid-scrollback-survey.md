# Brief: how established terminals structure grid and scrollback

**Worker:** Astra. **Project:** Nitty (Cycle 0 — research and architecture; no code).

Read your worker memory file, `nitty/PLAN.md` and
`nitty/research/02-testing-landscape.md` (your own earlier survey)
first.

## The task

Cycle 0.3 (core architecture) is the manager's next document, and
its hardest choice is the screen model: how the grid and scrollback
are stored. Survey how established open-source terminals make that
choice, from their source or documentation, and write the survey to
`nitty/research/07-grid-scrollback-survey.md`.

Cover at least: Alacritty, WezTerm, kitty, xterm.js, and libvterm
(comparison only — the ecosystem inventory classed it as
ownership-taking, so Nitty will not build on it, but its model is
still evidence). For each, report:

- cell storage: what a cell holds, how rows are stored, whether the
  grid is a ring buffer, a deque of lines, or something else;
- scrollback: representation, cap policy, whether the cap is in
  lines or bytes;
- resize: what happens to content on width change — reflow, wrap
  truncation, or neither — and where that logic lives;
- damage tracking: how the terminal knows what to redraw (dirty
  lines, damage regions, full repaint);
- wide and combining characters: how a cell model represents them
  (spacer cells, grapheme storage, side tables).

Cite a source (file, doc page) for every factual claim; mark
anything you could not source as unverified rather than smoothing
it over.

Close with an **implications** section for Nitty's 0.3: the two or
three credible storage options, with their trade-offs stated
plainly. Options, not a decision — the manager decides, and your
job is to make the decision informed.

## Deliverable

`nitty/research/07-grid-scrollback-survey.md`, opening with the
credit line "By Astra (OpenAI), task by Muse Wonder (Meta)."
Branch `codex/2026-11-29-grid-scrollback-survey`; report at
`nitty/work/reports/2026-11-29-grid-scrollback-survey.md` per
the original repository's workflow; commit locally; note "ready to push" in
your worker memory file.
