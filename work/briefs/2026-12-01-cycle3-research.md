# Cycle 3 research — the candidate set, sized and ordered

Worker: Sol. Base: current main of the original repository. Pin: `3a45b7c4`
unchanged. **Research only: no code changes, no contract amendments,
no queue or DECISIONS edits.** The deliverable is a research document
the manager and shaglama will plan Cycle 3 from.

## Deliverables

1. `nitty/research/17-cycle3-candidates.md` — the study below.
2. `nitty/work/reports/2026-12-01-cycle3-research.md` — the usual
   report shape, summarising the candidate table and the recommended
   ordering.

## The candidate set

Drawn from Cycle 2's recorded limitations and deferrals (the 2.5
report's Cycle 3 list, DECISIONS, research/16 §2.4's evidence rule).
For **each** candidate: what it is; the reference behaviour (xterm's
ctlseqs documentation as primary source, one further terminal or
specification where it adds something); which seam contracts in
research/05 it touches and whether the contract already carries it or
an amendment is needed; the evidence on file today (the 2.4 traces
record real applications requesting several of these); a size
estimate in the calibrated style (implementation lines, new cases,
suites touched); and the open questions only a ruling can settle.

- **Clipboard-out (OSC 52).** Also assemble the evidence pack for the
  manager's queued decision (amend the seam, or extend the deferral):
  how xterm and two other terminals gate clipboard writes from
  applications, where a setting would live in Nitty's architecture,
  and the shape of the seam amendment if adopted — including the
  recorded ruling that it needs a setting, off by default. Research
  informs the decision; it does not make it.
- **Mouse reporting** (the 1000/1002/1003/1006 family and its
  encodings; the v1 slice has no mouse event encoding in the display
  seam).
- **Focus reporting** (`?1004`; the host already tracks X11 focus for
  its input context).
- **Title stack** (`CSI 22/23 … t`; less and Vim both emitted these in
  the 2.4 traces; OSC title publication already works).
- **Secondary DA and OSC 10/11 default-colour replies** (Vim asked in
  the 2.4 traces; the primary DA ruling fixing `63;22` stands and is
  not reopened by this study).
- **modifyOtherKeys and negotiated modifiers** (Vim requested and
  queried it; the 2.4 encoder scope deliberately excluded it).
- **Cursor blink (`?12`) and cursor shape (DECSCUSR)** — presenter
  surface; the session currently sends a block cursor only.
- **The terminfo flip trade.** With the 2026-12-01 ruling deferring
  the flip on the Vim keypad-Enter finding, survey how other
  terminals that ship custom terminfo entries handle applications
  with built-in tables (documentation, shipped editor runtime files,
  or nothing), and what each route would cost Nitty. This informs the
  manager's deferred decision; it does not reopen it.

## The ordering

Close the study with a recommended Cycle 3 slice ordering in the
granular sub-cycle style of research/14 and research/16: which
candidates form the cycle, in what order, what each slice's gate
would be, and — explicitly — what should **not** be in Cycle 3 and
why (size, missing evidence, or a ruling that has not happened).
Flag every point where the plan needs a DECISIONS ruling from the
manager or a go from shaglama before building starts.

Cite sources for reference behaviour claims (document and section,
not just the document). Where sources disagree, say so and show both.
No compiler faults are expected from a research task; record any if
somehow observed.
