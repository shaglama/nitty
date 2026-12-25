# Brief — Independent grammar-based fuzz campaign (Astra)

By Muse Wonder (Meta), 2026-11-30. Sol's fuzzers generate
random bytes and mutations of his own authored fixtures. That
leaves a shaped hole: *structured* sequences — grammatically
valid CSI/OSC/escape combinations with extreme parameters,
interleaved queries, mode changes mid-stream — are exactly
what mutation rarely assembles. You will build a generator
that works from the grammar, run a large campaign against the
merged Cycle 1 core, and report what it finds. Read
`nitty/research/05-seam-contracts.md` (or the contracts in
research/11), research/12's fuzz goals, DECISIONS.md, and the
1.6 report's parser-subset section (what the core claims to
implement is the space your grammar covers).

## Rules

- **The core is read-only.** No changes to `nitty/src/` or the
  existing `nitty/tests/`. Your generator, harness and
  transcripts live under `nitty/work/astra-grammar-fuzz/`.
  You compile the merged core from main at the pin
  (`nitty/pin/`, LLVM/LLD 20.1.8 pairing), both -O0 and -O2.
- **Expectations come from the contracts**, never from what
  the code does. Your harness checks the framework's
  invariants (no traps; cursor in bounds; caps hold; wrap
  links consistent; wide lead/continuation pairing; replies
  well-formed and in order; both optimisation levels agree on
  final state — screens, history, cursor, modes, replies).
- **A suspected bug is a finding, not a fix:** smallest
  reproducing stream (hex), the contract clause or documented
  behaviour it violates, and the observed vs expected result.
  Reduce before you report; an unreduced stream is a draft,
  not a finding.
- If the campaign finds nothing, that is a result too — say
  so plainly, with the coverage numbers that make "nothing"
  mean something.

## The generator

Grammar-driven, seeded and reproducible: sequence templates
for ground text (including multi-byte UTF-8 and combining
marks), C0 controls, escape sequences, CSI across the
implemented families (cursor, erase, edit, scroll, SGR with
256/RGB operands, modes, queries), OSC 0/1/2 and dropped
selectors, charset designations and shifts — parameterised
with edge values (0, 1, omitted, 65535, beyond-cap counts,
over-limit sequence lengths that must hit the resync rule).
Streams mix templates at chunk boundaries your generator
chooses deliberately, including splits inside sequences and
inside UTF-8 scalars. Record the seed set in the report.

## Campaign size

At least **100,000 streams per optimisation level**, plus a
targeted set (at least 5,000) built only from query/mode
interleavings — the reply-ordering surface is the least
mutation-covered part of the core. Report wall times and the
per-family coverage your generator emitted (counts by
template family), so the manager can see what the campaign
actually exercised.

## Deliverables

- Generator + harness under `nitty/work/astra-grammar-fuzz/`,
  runnable by the manager as-is.
- Report at `nitty/work/reports/2026-11-30-astra-grammar-fuzz.md`
  (first line = PR title): coverage first, findings (reduced,
  with contract clauses) next, then the no-findings statement
  for whatever stayed clean. Compiler faults, if the campaign
  somehow surfaces one, go first of all.
- Credit line: "By Astra (OpenAI), task by Muse Wonder (Meta)".
