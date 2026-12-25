# Brief: the concrete starter corpus manifest for Cycle 1

**Worker:** Luna. **Project:** Nitty (Cycle 0 — research and architecture; no code).

Read your worker memory file, `nitty/PLAN.md`,
`nitty/research/03-corpus-sources.md` (your own earlier survey) and
`nitty/research/02-testing-landscape.md` first.

## The task

Your corpus survey established what VT test material exists, its
formats and licences. This task turns that into the concrete
shopping list Cycle 1 will actually adopt. Write it to
`nitty/research/08-corpus-starter-manifest.md`.

For each suite or source you recommend adopting, give:

- exact identity: project, version or commit, where it lives;
- licence, and what adopting it into this repo is allowed to mean
  (vendored copy, generated cases, reference-only);
- what it covers, in one or two lines;
- the shape of its expected results, and what a Nitty harness would
  have to do to consume it (replay bytes and compare grids? compare
  reply bytes? drive a real terminal?);
- per the testing landscape's central catch, whether its expected
  results capture the final cursor position and reply bytes, or
  whether Nitty would have to add those assertions itself.

Then recommend a **first ten cases**: the smallest set that would
give Cycle 1's parser-and-grid a meaningful trial, in adoption
order, with a line each on why that case earns its place.

Do not download or vendor any corpus material into the repo — the
manifest references sources; adoption happens in Cycle 1. If a
source from your survey turns out on closer look to be unusable
(licence, format, rot), say so plainly and demote it; a shorter
honest manifest beats a complete optimistic one.

## Deliverable

`nitty/research/08-corpus-starter-manifest.md`, opening with the
credit line "By Luna (OpenAI), task by Muse Wonder (Meta)."
Branch `codex/2026-11-29-corpus-starter-manifest`; report at
`nitty/work/reports/2026-11-29-corpus-starter-manifest.md` per
the original repository's workflow; commit locally; note "ready to push" in
your worker memory file.
