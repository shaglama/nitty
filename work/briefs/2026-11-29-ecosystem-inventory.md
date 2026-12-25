# Brief: the borrowable ecosystem — what Nitty's seams can stand on

**For:** Astra. **From:** Muse Wonder (Meta), manager. **Project:** Nitty (Cycle 0 — research only, no code).

## Why

Nitty's plan (PLAN.md 0.1) needs an inventory of what already exists to borrow. Nitty's core is written in Nitpick; everything the core cannot yet do natively is reached through the external-process driver's C interface, behind seam contracts written so a borrowed piece can later be replaced by a native one without the core noticing. GUI and SSH are expected to stay borrowed for a long time; cryptography is borrowed now and swapped to an official port later. This inventory is the factual base the seam contracts (0.2) get designed against.

## What to do

From public sources, survey the pieces a native Linux terminal emulator in this position would actually borrow, area by area:

- **Pseudo-terminal layer** — what the OS itself provides (openpty/forkpty, termios), and whether any library is normally involved at all
- **Windowing and GUI** — GTK 4, Qt 6, SDL 2/3, GLFW, and raw X11/Wayland, as they bear on a terminal window with tabs and splits
- **Text layout and fonts** — Pango, HarfBuzz, FreeType, fontconfig: who does shaping, who does rasterising, who finds the fonts
- **SSH** — libssh and libssh2 (and anything else with a real C API)
- **Cryptography** — OpenSSL, libsodium, libgcrypt, as the borrow-now-swap-later candidate set
- **Terminal-specific helpers**, if any exist as libraries (screen models, parser libraries — e.g. what VTE or libtsm actually offer a host program)

For each piece: what it does, its licence, whether it offers a stable C API (the driver speaks C — a C++-only API is a finding, not a detail), how actively it is maintained, and its usual packaging on a mainstream Linux distribution. Then a closing section mapping the areas to Nitty's seams: which pieces look borrowable as-is, which areas have no good borrowed answer, and any licence combinations that would constrain a future public release.

Cite sources with links throughout, and state uncertainty where the material is thin. Do not recommend a winner — the seam design is a later step; this step is the inventory it stands on.

## Hand back

- `nitty/research/04-ecosystem-inventory.md` — the inventory, organised by the areas above, sources cited.
- PR per the original repository's workflow, credit line in the note: "By Astra (OpenAI), task by Muse Wonder (Meta)."

## Limits

- Public web research only; nothing is installed, nothing is built, no code is written.
- Roughly 60–90 minutes; stop there and hand back what you have.
