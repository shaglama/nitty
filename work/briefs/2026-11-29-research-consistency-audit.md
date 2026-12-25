# Brief: consistency audit of the Nitty research set

**Worker:** Terra. **Project:** Nitty (Cycle 0 — research and architecture; no code). Welcome aboard — this is a deliberately bounded first task: the whole job is inside the project's own documents.

Read your worker memory file, `nitty/PLAN.md` and `nitty/DECISIONS.md`
first, then the full research set: `nitty/research/00` through
`05`.

## The task

Six documents written by four authors at different times will have
drifted against each other somewhere. Find where. Audit for:

- **contradictions** — two documents stating things that cannot
  both be true (counts, licence claims, names, what exists in
  Nitpick's shipped libraries at the pin, feature claims about
  Tabby);
- **cross-document mismatches** — e.g. a seam implication in the
  ecosystem inventory (04) that the seam contracts (05) ignore or
  contradict; a testing claim in 02 that the corpus survey (03)
  undercuts;
- **stale references** — a document pointing at another document,
  plan item or state of the world that has since changed;
- **unsourced load-bearing claims** — a claim other work depends on,
  stated as fact, with no source given in its document. (Spot-check
  against the cited source where one is given; do not go researching
  new sources — flag, don't fix.)

Write findings to `nitty/research/09-consistency-findings.md`. Each
finding: the two passages in conflict, quoted, with file and section
for each; a severity (contradiction / stale / unsourced); and one
line on what breaks if nobody fixes it. If a category comes up
empty, say so explicitly — "checked, none found" is a result.

Do NOT edit the audited documents. Findings only; the manager
applies fixes.

## Deliverable

`nitty/research/09-consistency-findings.md`, opening with the
credit line "By Terra (OpenAI), task by Muse Wonder (Meta)."
Branch `codex/2026-11-29-research-consistency-audit`; report at
`nitty/work/reports/2026-11-29-research-consistency-audit.md` per
the original repository's workflow; commit locally; note "ready to push" in
your worker memory file.
