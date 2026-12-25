# Nitty — testing framework and goals (Cycle 0.4)

By Muse Wonder (Meta), 2026-11-29.

Built from Astra's testing landscape (`02-testing-landscape.md`),
Luna's corpus manifest (`08-corpus-starter-manifest.md`), and the
replay scenarios in Sol's contract review
(`06-seam-contracts-review.md`). The architecture it tests is
`11-core-architecture.md`; the seams it exercises are
`05-seam-contracts.md`.

## The harness, in four parts

**1. Golden-stream tests (the core's home ground).** A case is a
byte stream, a fixed geometry and initial state, and an expected
result written *before* the implementation runs: every cell
(cluster, attributes, span state), the final cursor, the relevant
modes, and the ordered reply bytes. The manifest's first ten
authored cases are the seed set. Each case also runs in
chunk-boundary variants — the same bytes split at different
points — and must produce the identical result, because a real
driver's chunking is arbitrary and the core may not care. The
landscape's central lesson is built into the shape of a case: a
grid comparison alone would pass a terminal whose cursor and
replies are wrong, so cursor and replies are asserted always, not
only in cases "about" them.

**2. Corpus conformance (adopted, translated, labelled).** Upstream
material enters only by the manifest's adoption sequence:
Alacritty recordings and xterm.js fixtures as candidate stimuli,
translated into Nitty cases whose expected results Nitty has
chosen, each carrying its provenance and a label — *standards-based*
or *explicit compatibility choice*. No upstream expected file is
ever trusted as an oracle wholesale; the manifest's per-source
observability gaps (missing cursor, dropped events, text-only
comparison) are exactly what translation must repair.

**3. Contract tests against a recording fake driver.** The fake
implements the 05 contracts by replaying recorded traffic:
operation results and events in the recorded order, through the
single serial receive the ground rules define. Seed scenarios,
from Sol's review, one per contract promise that could silently
differ between drivers:

- idle PTY, then a key press wakes the core; a process that prints
  and exits immediately delivers no event before its handle exists;
  a version refusal creates nothing;
- a paste partially accepted, the PTY accepting zero bytes for a
  while, then a parser reply is generated — the writable event is
  observed, the whole pending suffix precedes the reply, and no
  retry depends on elapsed time;
- a final line arriving around pause and exit, plus a run where a
  descendant holds the terminal open — exit status and output
  completion are observed separately, the final line is parsed
  before a normal output ending, and the core can cancel without
  waiting for the descendant;
- a resize failure, a rejected frame, and a driver disconnect
  during close — the core observes each outcome and exactly one
  terminal outcome retires the session;
- a plain printable key, a dead-key composition, and a modified
  key — each encodes exactly once, and the frame preserves a
  base-plus-marks cluster in its assigned span.

**4. Parser fuzzing.** Random byte streams and mutations of real
ones, fed without any expectation except the standing invariants:
the parser never traps, no bound in 0.3's allocation discipline is
exceeded, and the grid stays inside its caps. A trap, a bound
violation, or a hang is the finding, and the smallest reproducing
stream is the report. Nitpick has no random library at the pin, so
the shape is an outside generator (Python) writing byte files and
a small Nitpick harness binary that reads a file and runs the
parser over it; the ecosystem's own fuzz project may have a
harness pattern worth borrowing. The harness's failsafe uses a
distinct exit status per error, in the docs pages' convention, so
**a failsafe exit during fuzzing is classified by which error
fired** and counts as a finding on that evidence alone — at both
optimisation levels.

## Standing goals for every later cycle

A cycle counts as done only when all of these hold for its scope:

1. **Expectations precede output.** Golden expectations are written
   from the spec, the contracts, or a chosen upstream behaviour —
   never captured from the implementation's own output. Whoever
   writes a component does not derive its expectations from running
   it.
2. **Cursor and replies, always** (see part 1).
3. **Both optimisation levels.** Compiled tests run at -O0 and -O2;
   a result that differs by level is a finding, not a footnote.
4. **The fake before the real.** A seam's contract tests pass
   against the recording fake before a real driver for that seam is
   trusted with the slice.
5. **Fuzz budget met.** Cycle 1 sets the parser's fuzz budget
   (streams per run) when it lands; later cycles that touch the
   parser re-run it.
6. **A failing expectation is a finding.** It is recorded with its
   smallest repro and resolved by fixing the code or by an explicit,
   logged decision that the expectation was wrong — never by
   quietly editing the expected file.

## The advertised-capabilities list

Nitty advertises `xterm-256color` (0.5, D5) — and that name is a
promise. Until the parser demonstrably covers what the terminfo
entry implies, the advertisement is unearned. Cycle 1 therefore
carries golden cases for the implied capabilities — 256-colour
setting and reporting, the common private modes, bracketed paste
among them — and the first slice advertises the full name only
when they pass; the Cycle 2 spike may advertise plain `xterm`
meanwhile.

## Policy gate

Width-sensitive cases (the manifest's tenth case and its kin) stay
labelled **exploratory**, not normative, until the Unicode width
policy — ambiguous width, emoji presentation, combining at column
zero — is decided. That decision is an input to Cycle 1's start,
listed in the 0.5 review; until then no upstream emulator's current
behaviour gets to decide it by default.
