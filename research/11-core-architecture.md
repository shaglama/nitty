# Nitty — core architecture (Cycle 0.3)

By Muse Wonder (Meta), 2026-11-29.

The native core: everything Nitty owns outright, written in
Nitpick, with no I/O of its own. Drivers (contracts in
`05-seam-contracts.md`, as amended) feed it events and carry its
output. This document fixes the module split, who owns each piece
of state, the storage decision for the screen model, and the
allocation discipline. It builds on the grid/scrollback survey
(`07-grid-scrollback-survey.md`) and the corpus manifest
(`08-corpus-starter-manifest.md`).

## The pipeline

```text
driver events ──► session ──► parser ──► grid ──► frame builder ──► display driver
                     │           │          │
                     │           └─ replies ┘  (queries answered into
                     │                          the session's out-queue)
                     └─ PTY driver (spawn / write / resize / close)
```

Five modules, one direction of flow:

- **`session`** — the seam client. Owns the driver handles (one
  display, one PTY per session), the single outbound byte queue,
  and the session lifecycle (spawn, exit, close, loss) exactly as
  the contracts state it. Nothing above session knows a handle
  exists.
- **`parser`** — a byte-at-a-time state machine (ground state,
  escape, CSI, OSC, and friends) turning the child's byte stream
  into operations on the grid: print this cluster, move, erase,
  set mode, answer this query. **It never traps on arbitrary
  bytes**: an unrecognised or malformed sequence is consumed and
  dropped by defined rules, which is what makes the 0.4 fuzz goal
  statable at all.
- **`grid`** — the screen model. Owns the cells, the cursor (plus
  its saved form), the modes, the scroll region, and scrollback.
  Knows nothing about bytes, drivers, or files.
- **`frame`** — derives a display frame (05, Seam 1) from the grid:
  the visible rows as cell runs, the cursor, the bell flag. Owns
  nothing persistent; damage tracking lives in the grid (below)
  and the frame builder reads it. It presents at most once per
  event batch and at most 60 times a second, so fast output is
  parse-bound, not present-bound.
- **`config`** — deliberately not designed here. Cycle 3 owns it;
  the only commitment made now is that no other module reads files,
  so config has exactly one future home.

Input runs the other way through session: `Key`/`Text` events are
encoded to bytes by session (it owns the terminal modes that decide
the encoding, reading them from the grid), and parser replies enter
the same queue. **One outbound queue per session, strictly FIFO**:
user input and replies leave in the order the core produced them,
and an unsent suffix from a partial write stays ahead of anything
newer — the contract's ordering rule, implemented in exactly one
place.

## The screen model (decision)

**One bounded ring of physical cell rows holds the primary screen
and its scrollback together; the alternate screen is a separate
plain grid with no history.** This is the survey's Option 1 (the
Alacritty / xterm.js shape), chosen over Option 2 (a separate
text-run history) for three reasons:

1. The core's operations are cell-addressed — the parser writes
   cells, the golden tests compare grids — and one storage shape
   serves both the live screen and the viewport into history with
   no encode/decode boundary between them.
2. Scrolling the full screen is an origin move, not a copy.
3. Every width and cursor question has one representation to be
   answered in. Option 2 splits those questions across two
   representations at exactly the boundary (history ↔ live) where
   the survey's distinguishing test applies pressure.

**Cells** follow the amended display contract: a cell holds a
bounded glyph cluster, its attributes, and a span/continuation
marker for wide glyphs (lead cell span 2, continuation cell
glyph-less). The cluster is stored **inline in the cell**: a fixed
array of up to 4 scalars (a base plus up to three combining marks)
and a count — never an owning string per cell. At 10,000 rows ×
200 columns there are two million cells; a heap allocation in each
would make every scroll and eviction a heap event and break the
allocation discipline below. A cluster that exceeds the bound
drops its extra combining marks, as many terminals do. A row records whether
it soft-wraps into the next (the flag reflow and the corpus tests
both need). **Reflow is on for the primary screen, off for the
alternate** (resize clips there) — the surveyed implementations
agree on this split, and so does user expectation. **Scrollback is
capped twice**: a row cap (default 10,000 rows, configurable in
Cycle 3) and a retained-bytes ceiling, so cluster-heavy history
cannot grow memory past a stated bound; either cap evicting is a
normal event, and eviction drops whole rows from the oldest end.
**Damage**: the grid records, per visible row, whether it changed
since the last frame and the changed column interval; the frame
builder presents complete frames, and damage is an internal
optimisation that never crosses the seam.

## State ownership

| State | Owner | Notes |
| --- | --- | --- |
| Decode state, partial sequences | parser | Bounded: a sequence that exceeds the stated length bound is dropped by rule, not by growth. |
| Cells, cursor, modes, scroll region, scrollback | grid | The only module that mutates them. |
| Driver handles, out-queue, lifecycle | session | One terminal outcome per session, per the contracts. |
| Palette, title | session | Supplied by the core side; the grid doesn't know colours by name, only the values cells carry. |
| Persistent anything (files, config) | nobody yet | Cycle 3. The core runs entirely in memory. |

## Staying on the language's safe ground (0.6 review)

The compiler's open faults cluster around references that outlive
a call — views taken through pointer fields, stores through a
pointer held inside a struct, returned views. The ownership table
above is therefore hardened into rules:

- **No module's state holds a pointer or view into another
  module's state.** `session` owns the grid, the parser state and
  the queue as plain fields. Each call takes what it needs (a
  `Grid*` to mutate, plain lent values to read) and keeps nothing
  afterwards. The frame builder returns an owned frame and keeps
  no view into the grid.
- **Things are named by index, not by reference** — rows in the
  ring, cells in a row, driver handles — the same discipline the
  CommonMark port uses for its node store.
- If Cycle 1 code trips a compiler fault anyway, that is valuable:
  report it as a compiler note first, in the workshop's habit,
  before working around it.

## Allocation discipline

Everything in the core is bounded at session start: ring capacity,
byte ceiling, input-queue bound (the contracts' pending-traffic
bound), parser sequence bound, cluster bound per cell. The
per-byte path allocates nothing; growth happens only at stated
points (a scroll that retains a row, a cluster that extends a
cell), each against its cap, each with a defined overflow
behaviour (evict, or drop by rule). A terminal that cannot run out
of memory by being printed at is the whole point of writing this
core in Nitpick rather than inheriting someone else's.

**Arithmetic discipline (0.6 review).** "Never traps" is an
arithmetic property in Nitpick, not only a control-flow one: a
plain integer overflow or an out-of-range index stops the program
through the failsafe. The parser's classic overflow is CSI
parameter accumulation (`p = p * 10 + digit`) on a hostile stream.
So: every accumulator — CSI and OSC parameters, parameter counts,
repeat counts, cursor targets — is **clamped by an explicit rule
before the arithmetic** (a parameter caps at 65535, the xterm-class
cap, and digit accumulation stops at the cap rather than wrapping
or trapping); every grid index derived from a parameter is
**clamped to the grid before use**; a scroll region with top below
bottom is resolved by rule, not by indexing on faith. A parser
that ends the session on `ESC [ 99999999999999999999 m` would be
safe, but it would fail the job.

## Deliberately left open

- **Clipboard out.** The display contract carries paste *in* but
  no copy *out*; Tabby has both. Flagged for the 0.5 gap review:
  either the contract grows a clipboard operation before Cycle 2,
  or the slice ships without copy and says so.
- **Config format and profiles** — Cycle 3, per 00 and the
  capability map (10).
- **Tabs and splits** — Cycle 3; session is written so a future
  window layer can own several sessions without the core modules
  changing.
- **Unicode width policy** (ambiguous width, emoji presentation) —
  needed before the corpus manifest's tenth case becomes normative;
  a 0.5 input, decided with the testing goals in 0.4.
