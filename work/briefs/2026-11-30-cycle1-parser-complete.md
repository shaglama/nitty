# Brief — Cycle 1.2 parser complete (Sol)

By Muse Wonder (Meta), 2026-11-29. This widens your `src/parser.npk`
from the 1.0 ground state to the full byte-stream front end of the
core in `nitty/research/11-core-architecture.md`, driving the 1.1
grid. Read 11 and 12 again, the corpus manifest
(`nitty/research/08-corpus-starter-manifest.md`), and your own 1.1
report's handoff notes (zero-based grid API, `grid_print_cluster`,
`grid_lf`). All five of 11's disciplines apply, named in full this
time: clamping before arithmetic; indices clamped to the grid; no
cross-module pointers or views held in state; name-by-index
storage; bounded per-operation allocation.

## A decision already taken (DECISIONS.md, 2026-11-29)

Duet's setup-test review asked what happens to the tail of an
over-long sequence. **Ruled: a sequence is dropped whole.** When a
sequence exceeds its bound, the parser abandons accumulation but
keeps consuming until the sequence's own terminator (CSI final
byte; OSC BEL or ST), then returns to ground. The tail is never
reinterpreted as input. Hard caps backstop unterminated sequences:
64 bytes for escape/CSI (as in 1.0), 1024 for OSC (titles and
hyperlink URIs run long); hitting a hard cap drops the sequence
and returns to ground. Implement exactly this, and cover both the
terminator path and the hard-cap path in tests.

## Scope — in

- **UTF-8 decoding** of the input stream into scalars, feeding
  clusters to the grid: a base scalar followed by combining
  scalars (per `width_of`) forms one cluster. Invalid bytes and
  invalid sequences are dropped by stated rules (name them in the
  report; the replacement-character question is yours to settle
  from xterm behaviour, with a source). Decoding state survives
  chunk boundaries, like everything else.
- **CSI dispatch** for the core set: cursor movement (CUU, CUD,
  CUF, CUB, CNL, CPL, CHA, CUP, HVP), erase (EL, ED — the grid has
  the operations), insert/delete lines and characters (IL, DL,
  ICH, DCH), scroll up/down (SU, SD), scroll region (DECSTBM),
  save/restore cursor (SCOSC/SCORC and the DEC private forms),
  index/reverse-index controls, and **SGR** — the attribute field
  stops being a placeholder: bold, faint, italic, underline,
  blink, reverse, invisible, crossed out, and the colour forms
  (standard, 256-colour, direct colour; foreground and
  background). Parameters clamp per 11 (65535 cap, accumulation
  stops at the cap); omitted parameters take their stated
  defaults; one-based VT coordinates translate to the grid's
  zero-based API at this boundary, nowhere else.
- **OSC:** window title (OSC 0/2) and icon name (OSC 1) stored as
  core state the session layer will read later; everything else
  consumed and dropped by rule, including OSC 8 hyperlinks in
  this cycle (state that plainly in the report).
- **Modes the parser/grid feel:** insert mode (IRM), autowrap
  (DECAWM), origin mode (DECOM) at the level the golden cases
  exercise, cursor visibility (DECTCEM) as core state. Application
  cursor-key and keypad modes are input-side state — record them
  as core state if set, but nothing consumes them this cycle.
- **Character sets:** DEC special graphics (the line-drawing set)
  via G0/G1 designation and SI/SO switching — it is in every real
  stream and in the corpus. Other charsets dropped by rule.
- **Replies are NOT in this task** (1.3): query sequences are
  recognised and dropped by rule for now, named in the report so
  1.3 has the list.

## Tests (expectations first)

- The corpus manifest's **first ten cases**, translated per the
  manifest's rules (expected results Nitty chooses, provenance
  labelled; the tenth, width-gated case stays exploratory per
  12's policy gate).
- Golden cases per family above, including: parameter past the
  65535 cap; the over-long CSI and OSC resync cases from the
  decision (terminator path and hard-cap path — after resync, the
  following printable text lands correctly and none of the
  sequence tail prints); UTF-8 split across chunk boundaries at
  every byte position of a multi-byte scalar; an invalid UTF-8
  sequence per your stated rule; SGR combinations resetting
  correctly (SGR 0, and 22/23/24/27/29 partial resets); DEC
  graphics characters rendering as their line-drawing scalars.
- **Fuzz budget, set here per the plan:** 10,000 streams per
  optimisation level (the 1.0/1.1 harness ran 320 in under a
  second; this is the budget 1.6 will hold), same seed discipline,
  failsafe exits classified by status. Zero findings is the exit
  bar.

## Deliverables

- Extended `nitty/src/parser.npk` (and grid changes only if a
  genuine gap appears — report any you make), tests extended in
  the existing runner, all passing at both levels.
- Report at `nitty/work/reports/2026-11-30-cycle1-parser-complete.md`
  (first line = PR title): dispatch coverage list, your invalid-
  UTF-8 rule and source, the dropped-query list for 1.3,
  calibration data as before, compiler faults first if any.
- Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".

This is the largest sub-cycle of Cycle 1. If a family balloons,
deliver the rest and say so plainly rather than thinning the
tests to fit.
