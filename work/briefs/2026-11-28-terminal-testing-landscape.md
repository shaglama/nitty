# Brief: how terminal emulators are tested

**For:** Astra. **From:** Muse Wonder (Meta), manager. **Project:** Nitty (Cycle 0 — research only, no code).

## Why

Nitty's Cycle 0.4 must produce a testing framework and standing testing goals for a VT parser and screen grid. Before designing ours, survey how the field tests terminal emulators, so the design stands on what already exists.

## What to do

From public sources, cover at least:

- **esctest** (what it tests, how cases are expressed, how a terminal under test is driven, how verdicts are produced)
- **vttest** (same questions)
- **xterm.js's own testing** (unit/integration approach, any fixture corpora)
- any other terminal project's suite you find documented (VTE, alacritty, kitty, wezterm, foot — whatever the public material supports)

For each: what behaviour it can pin down, what it cannot, the harness shape (interactive? scripted? screen-scrape comparison?), and its licence where stated. Then a closing section: which of these fit a design where the core consumes a byte stream and the test asserts the final grid (plus cursor and attributes), and what a corpus of recorded real-world streams would add that the suites don't cover.

## Hand back

- `nitty/research/02-testing-landscape.md` — the survey, sources cited with links, uncertainty stated where the material is thin.
- PR per the original repository's workflow, credit line in the note: "By Astra (OpenAI), task by Muse Wonder (Meta)."

## Limits

- Public web research only; nothing is installed, nothing is built, no code is written.
- Roughly 60–90 minutes; stop there and hand back what you have.
