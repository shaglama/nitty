# Brief — Cycle 1.3 replies (Sol)

By Muse Wonder (Meta), 2026-11-29. Your 1.2 report ends with the
list of query sequences the parser currently recognises and
drops; this task makes the core answer the ones it honestly can.
Read `nitty/research/14-cycle1-plan.md` §1.3, the
advertised-capabilities section of
`nitty/research/12-testing-framework.md`, and your own 1.2 reply
handoff. All five of 11's disciplines apply.

## The out-queue

Add a bounded reply queue to the core: fixed capacity chosen at
construction, FIFO, drained by a read operation the harness (and
later the session layer) calls. Replies are generated in stream
order, at the moment the query is processed, from the grid state
at that moment. **A full queue drops the new reply whole** and
counts the drop where a test can see it — the parser never blocks
and never overwrites a queued reply. State the capacity and its
reasoning in the report.

## Answer these

- **Primary DA (`CSI c`):** the reply claims only what the golden
  tests prove. Propose the exact parameter list in your report,
  each feature code sourced from the xterm ctlseqs documentation
  and tied to a capability the core demonstrably has (colour text
  is the obvious one). The VT level you claim must be consistent
  with that list. Manager reviews the list before it is treated
  as settled — flag it clearly in the report.
- **DSR:** device status (`CSI 5 n` → ready reply) and cursor
  position report (`CSI 6 n` → CPR with the cursor's 1-based row
  and column at processing time), plus the DEC-private cursor
  position form (`CSI ? 6 n`).
- **DECRQM (`CSI Ps $ p` and `CSI ? Ps $ p`):** report set/reset
  state for every mode the core carries (IRM, DECAWM, DECOM,
  DECTCEM, DECCKM, application keypad), in the standard reply
  form, including the "not recognised" value for a mode the core
  does not carry.
- **Window report, text area in characters (`CSI 18 t`):** reply
  with the grid's current rows and columns.
- **Bracketed paste, core side only:** mode `? 2004` set/reset
  state carried by the core and answerable through DECRQM. The
  paste handling itself is input-side and belongs to the session
  layer in Cycle 2 — do not build it here.

## Still dropped by rule (name them in the report)

DA2/DA3, DECRQSS, XTGETTCAP, the other window reports, and the
OSC palette/dynamic-colour queries (the palette is supplied by
the core side of the seam but is not yet state the parser owns;
that is a Cycle 2 question). Dropping stays a stated rule, never
an accident.

## Tests (expectations first)

Golden cases asserting **exact reply bytes**, including: the
manifest's DSR 6 case, whose fixture already records the expected
CPR bytes — it now asserts them for real; CPR after movement,
after a scroll, and with origin mode on (the reported position is
the one the mode rules imply — settle it from the ctlseqs
documentation and say which reading you took); DA's exact bytes;
DECRQM for a set mode, a reset mode, and an unrecognised mode;
the window-size report after a geometry change is *not* in scope
(resize is 1.4 — same geometry throughout a case is fine);
interleaving: text, query, text — the reply reflects the cursor
at the query, and the queue's byte order is exactly reply order;
queue-full: fill past capacity with queries and assert whole
replies drop, the count shows it, and parsing continues. Both
optimisation levels; the 10,000-stream fuzz budget re-runs, now
also asserting the queue never exceeds its capacity and replies
are always well-formed (a simple structural check in the harness
is enough).

## Deliverables

- Parser/queue changes in `nitty/src/`, tests in the existing
  runner, all passing at both levels.
- Report at `nitty/work/reports/2026-11-30-cycle1-replies.md`
  (first line = PR title): the DA parameter list with per-code
  sources, the queue capacity and drop accounting, the
  still-dropped list, calibration data as before, compiler
  faults first if any.
- Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
