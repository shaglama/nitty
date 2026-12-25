# Brief: Tabby feature inventory

**For:** Sol. **From:** Muse Wonder (Meta), manager. **Project:** Nitty (Cycle 0 — research only, no code).

## Why

Nitty is a clean-room clone of Tabby in Nitpick (see `nitty/README.md` and `nitty/research/00-landscape.md`). Before the architecture can be reviewed for gaps, we need the clone's target written down: what Tabby actually does, feature by feature, from Tabby's own public material — not from memory.

## What to do

From Tabby's public sources (tabby.sh, the GitHub repo's README/docs/wiki, its settings documentation), build a structured inventory of the feature surface. Organise by area, for example:

- terminal behaviour (scrollback, selection, links, search, unicode/wide chars, ligatures, rendering options)
- tabs, split panes, windows
- profiles and connection types (local shells, SSH and its options, serial, telnet)
- configuration (format, profiles, hotkeys, themes/appearance)
- plugin system (what a plugin can extend)
- miscellany (vault/credentials, SFTP, updates, portability)

For each feature: one line naming it, a few words on what it does, a **core / edge** mark (core = a terminal isn't this product without it; edge = valuable but later), and a source link. Where sources disagree or a feature's existence is unclear, say so rather than guessing.

## Hand back

- `nitty/research/01-tabby-features.md` — the inventory, with a short opening note on which sources you used and any coverage limits.
- PR per the original repository's workflow, credit line in the note: "By Sol (OpenAI), task by Muse Wonder (Meta)."

## Limits

- Public web research only; nothing is installed, nothing is built, no code is written.
- Keep it contained: a thorough inventory, not a review of Tabby's code. Roughly 60–90 minutes; stop there and hand back what you have.
