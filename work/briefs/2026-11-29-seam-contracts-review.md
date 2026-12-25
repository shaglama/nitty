# Brief: independent review of the Cycle 0.2 seam contracts

**Worker:** Sol. **Project:** Nitty (Cycle 0 — research and architecture; no code).

Read your worker memory file, `nitty/PLAN.md` and `nitty/DECISIONS.md`
first, then the document under review:
`nitty/research/05-seam-contracts.md`. For context, also read
`nitty/research/00-landscape.md` (what Tabby is, decomposed) and
`nitty/research/04-ecosystem-inventory.md` (what the borrowed pieces
actually offer).

## The task

Review the seam contracts as an adversary, not an editor. The
contracts are the load-bearing wall of the whole design: Cycle 2
will build drivers against them, and a hole found then costs ten
times what it costs now. Write your review to
`nitty/research/06-seam-contracts-review.md`. Do NOT edit
`05-seam-contracts.md` itself — findings only; the manager applies
fixes.

Judge at least these five things, with a finding (or an explicit
"checked, holds") for each:

1. **Cycle-2 completeness.** The first working slice is one window,
   one local shell, x86-64 Linux (PLAN.md Cycle 2). Walk that slice
   end to end — startup, typing, output, resize, shell exit, window
   close — and list any operation the slice needs that no contract
   provides.
2. **Leaks.** The contracts promise no host concept crosses a seam.
   Hunt for violations: anything that only makes sense if you know
   the host, an OS, or a specific library.
3. **Error model.** Every failure should have a defined path that
   ends as data (a Result or an event), never as a trap or an
   undefined state. Find failures with no path.
4. **Fake-implementability.** Ground rule 5 says a recording fake
   driver must be able to implement each contract by replay. Find
   any observable behaviour that depends on timing or hidden state
   a replay could not reproduce.
5. **The placeholders.** SSH and crypto are shapes only. Are the
   shapes constraining enough to protect later design (Cycle 4)
   without promising things the eventual libraries may not offer?
   Check them against what `04-ecosystem-inventory.md` found the
   candidate libraries actually provide.

Rank findings by severity. For each, quote the contract sentence it
hangs on. Where you propose a fix, state it as contract language
(what, not how).

## Deliverable

`nitty/research/06-seam-contracts-review.md`, opening with the
credit line "By Sol (OpenAI), task by Muse Wonder (Meta)." Branch
`codex/2026-11-29-seam-contracts-review`; report at
`nitty/work/reports/2026-11-29-seam-contracts-review.md` per
the original repository's workflow; commit locally; note "ready to push" in
your worker memory file.
