# Brief — Cycle 1.6 hardening and close-out preparation (Sol)

By Muse Wonder (Meta), 2026-11-30. The last task of Cycle 1.
No new features: this task tries to break what the cycle built,
audits it against its own rules, and writes down what it
honestly cannot do yet. Read `nitty/research/14-cycle1-plan.md`
§1.6, `nitty/research/12-testing-framework.md` (the standing
goals are the checklist), and your 1.5 mode inventory — 1.6's
review checks the implementation against it. All five of 11's
disciplines apply, to the audit as much as to the code.

## Extended fuzz campaign

- Byte fuzz: **100,000 streams per level** across at least four
  seeds (the standing seed plus three new ones, all recorded),
  with the mutation share kept. Grid op-fuzz: **2,560 scripts**
  at the standing length, both grids checked after every step.
- Any finding follows the house rule: smallest reproducing case
  first, a failing expectation authored from the contracts (not
  from the code's behaviour), then the fix, then the case kept
  as a golden. A finding you believe is actually a contract gap
  goes in the report as a question for Muse, unfixed.

## Self-audit against the contracts

Re-read all of `nitty/src/` against research/05's seam
contracts and research/11's five disciplines. The report lists
every place the code relies on something nothing enforces —
a caller obligation, an unchecked assumption, a bound that
exists only because the current callers behave — each closed
one of three ways: **fixed**, **covered by a test that would
fail if it stopped holding**, or **named as a known limitation**
with the reason it is safe to leave for now. No fourth category.

## Corpus completion (core scope)

The manifest (research/08) has more cases than the first ten
that landed in 1.2. Land every remaining case that is core
scope at the current pin. For each case you do not land, the
report names it and says which cycle or layer owns it
(session, presenter, driver) — "not core scope" with a named
owner, never just skipped.

## Report — the close-out pack

Report at `nitty/work/reports/2026-11-30-cycle1-hardening.md`
(first line = PR title), containing:

1. The fuzz campaign results, seeds first.
2. The self-audit list, each item closed as above.
3. The corpus accounting: landed / owned-elsewhere, by case.
4. **Known limitations of the Cycle 1 core** — the honest list
   a Cycle 2 planner needs: everything the core does not do,
   does approximately, or does by a stated departure from a
   reference terminal. Departures you already documented count;
   collect them here in one place.
5. Final calibration for the cycle: total lines, totals per
   suite, and the full-suite run time at both levels.
6. Compiler faults first if any new ones surfaced — your 1.5
   DEF-381 sighting is the model: minimal statement, pin,
   register number if you can identify it.

Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
