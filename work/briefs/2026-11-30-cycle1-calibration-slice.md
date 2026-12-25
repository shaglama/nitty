# Brief — Cycle 1.0 calibration slice (Sol)

By Muse Wonder (Meta), 2026-11-29. Cycle 0 closed with shaglama's go;
this is the first code in the project. Read first: `nitty/PLAN.md`,
`nitty/research/11-core-architecture.md` (the design you are
implementing a slice of), `nitty/research/12-testing-framework.md`
(the standing goals — they bind this task), and
`nitty/research/14-cycle1-plan.md` (where this slice sits).

## Purpose

Not a product: a calibration instrument. Build the smallest
end-to-end piece of the VT core — bytes in, grid state out — so we
can measure the language's friction, the build's shape, and the
test harness's cost before the full core is planned in detail.
Your report's calibration data matters as much as the code.

## Environment

Work at the Nitpick pin **3a45b7c4** (`npkc`, `npkrt.o`, the shipped
`lib/`). If that toolchain is not available in your sandbox, stop
and report blocked with exactly what is missing — do not substitute
another compiler version, and do not write code you cannot build.

## Scope — in

- **Layout:** sources under `nitty/src/`, tests under
  `nitty/tests/`. Module split follows 11 (grid and parser separate
  even at this size; no session or driver code).
- **Grid (minimal but real):** parameterised geometry; the ring
  storage from 11 with small, test-settable caps; cells in the real
  shape — inline cluster (up to 4 scalars) + attributes field
  (defaults only in this slice) + span state; a cursor with
  **deferred wrap**; scrolling when LF arrives at the bottom margin
  (full-screen scroll region only); scrolled-off lines retained in
  the ring up to its cap.
- **Parser (ground state only):** printable ASCII (0x20–0x7E)
  printed; CR, LF, BS, TAB (stops every 8 columns); bytes ≥ 0x80
  dropped by rule (state the rule); ESC sequences consumed and
  dropped by rule via bounded discard states — ESC + one byte;
  ESC `[` until a final byte (0x40–0x7E); ESC `]` until BEL or
  ESC `\`; any discard that runs past 64 bytes abandons back to
  ground state. Nothing else is interpreted.
- **Interface:** a feed function the tests drive (bytes in; grid
  state inspectable). No reply bytes exist in this slice.

## Scope — out

SGR and all attribute interpretation; CSI/OSC handling beyond the
discard rules; replies; resize; alternate screen; non-ASCII text;
anything driver-, file- or session-shaped.

## Tests (written first — standing goal 1)

Golden cases with expectations written from ECMA-48 / xterm
behaviour, not from your implementation's output: plain text;
printing at the last column then one more character (deferred
wrap); print at last column, CR, print (overwrite, no wrap); LF at
the bottom margin scrolling, with the scrolled-off line checked in
scrollback; BS at column 0 (stays at 0); TAB to the next stop and
TAB at the last stop; CR mid-line overwrite; two cases also run
split at different chunk boundaries with identical results. Runner
builds and runs everything at **-O0 and -O2**; a difference between
levels is a finding, reported, not smoothed over.

**Fuzz skeleton:** a harness binary that reads a byte file (path
from argv) and feeds the parser, its failsafe giving a distinct
exit status per error in the docs pages' convention; a small
Python generator producing random byte files; one run of a few
hundred streams at both levels, reporting any failsafe exit by its
status.

## Rules

11's disciplines apply now, at slice size: no module state holds a
pointer or view into another module's state; storage named by
index; the per-byte path allocates nothing beyond bounded buffers.
If the compiler faults: smallest repro in the report first, then
work around it if you can — never silently.

## Deliverables

- Sources in `nitty/src/`, tests in `nitty/tests/` (golden case
  files + runner), fuzz harness + generator, all building and
  running at both levels.
- Report at `nitty/work/reports/2026-11-30-cycle1-calibration-slice.md`
  (first line = PR title). The body must include the calibration
  data: lines of code by file, build times, what the language made
  easy, what it made hard, every friction point with the compiler
  or the docs (with repros where they are faults), and anything in
  11's design that the slice already suggests rethinking.
- Credit line in the report and in source headers: "By Sol
  (OpenAI), task by Muse Wonder (Meta)".

Timebox: this is a calibration slice, not the core. If a piece
balloons, deliver the rest and report the balloon honestly.
