Implement Nitty’s Cycle 1.4 resize and reflow

By Sol (OpenAI), task by Muse Wonder (Meta).

### Resize behavior

- `grid_resize` accepts 1–512 columns and rows. Invalid geometry returns
  `BadGeometry` before any mutation. All successful resizes reset both scroll
  margins and dirty the full viewport, including same-size requests. A
  same-size resize keeps the current cells, history and live cursor in place.
- The primary grid reflows on width changes. Outgoing soft-wrap flags join
  the history and screen rows into logical lines. Hard breaks remain hard
  breaks. Default trailing blanks on a hard-ended row are padding unless
  needed to locate the cursor. Printed spaces and styled blanks count as
  cells. Unused, unstyled bottom rows below the cursor can supply room for
  reflow. Height-only changes move whole rows.
- The viewport takes the newest rows that fit while keeping the remapped
  live cursor visible. Growing can bring retained rows back above the cursor.
  Short results are padded at the bottom. If too many rows follow the
  cursor for the new height, the excess below it is clipped and the
  last retained row ends the wrap chain. The cursor-biased placement follows
  the terminal behavior surveyed in 07. [Alacritty v0.15.1 resize](https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/src/grid/resize.rs)
- The live cursor follows its logical cell or insertion point. During
  reflow an insertion point at the new right edge uses deferred wrap if
  autowrap is enabled. An insertion point that moves inside a row clears
  deferred wrap. Height-only resize preserves the live horizontal state
  when its cursor row survives. The saved cursor keeps its attributes and
  viewport coordinates clamped to the new dimensions, with its wrap and
  edge-written state cleared. Clamping follows xterm.js's saved-column
  treatment and Alacritty's height-shrink clamp. Nitty applies those
  bounds to the viewport-relative coordinates its save operation stores.
  [xterm.js 6.0.0 buffer resize](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/buffer/Buffer.ts#L205-L229) · [Alacritty v0.15.1 saved-row clamp](https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/src/grid/resize.rs#L78-L97)
- Wide glyphs move as a lead and continuation, including combining
  scalars and style. A wide glyph that will not fit moves whole to the
  next row. The skipped rightmost slot is tracked so widening can recover
  it. Writing to that slot makes it an ordinary cell. A one-column grid
  drops wide glyphs by the existing print rule, so widening cannot
  recover them.
- `grid_set_resize_policy(grid, ResizePolicy.Clip)` selects row-wise
  clipping through the same resize API. Width clipping drops any wide
  glyph cut at the right edge, and height clipping keeps the top rows. On
  widening, an edge-written cursor moves into the new space after the
  old last cell. Cycle 1.5 can use this policy on its zero-history
  alternate grid. The existing parser reads the resized grid directly.
  A replay asserts both the new window-size report and the remapped CPR.

### History and allocation

Resize streams rows into a replacement ring of `new_rows + effective_history_cap`
slots. The effective cap is recomputed as
`min(row_cap, byte_cap / (new_columns × #size_of<Cell>))`. Once the ring is
full, it reuses slots oldest first. The screen consumes its own rows and
the retained history stays within both independently checked limits.
Geometry is validated before allocation arithmetic, and the reflow
addresses both rings by index. A resize holds at most the old and new
rings and fixed-size cursor bookkeeping. Printing and scrolling continue
to use the existing storage without per-byte allocation.

With caps allowing retention, `abcdef` at 4 × 2 goes to 2 × 2 and back to
the original cells, cursor and wrap link. Under a 100-byte cap, `abcdefgh`
at 4 × 2 narrows to lines `ab`, `cd`, `ef` and `gh`. Two rows are visible
and one history row fits. `ab` is evicted, `cd` is retained, and restoring
4 × 2 yields `cdef` and `gh`.

### Verification

- The first expectations were committed before implementation in
  `2d2297f`. The first two-level run found eight mismatches from two
  expectations that omitted the soft-wrap link on a surviving paragraph.
  They were corrected in `4c3a1be` because the two visible rows are still
  one logical line. A later clip test failed four times across both
  levels. Its short reproduction prints `ab` in two columns, grows to
  three, then prints `c`. The fix preserves `abc` by moving the insertion
  point one column right on widening. A review replay also found that
  inserting one cell before `ab` in a three-column row could hide the
  shifted `b` during widening. The edit now clears the spacer marker,
  and the golden asserts both letters and the following wide glyph.
- `python3 -B nitty/tests/run.py` passed with the pin **3a45b7c4** and
  repository-local LLVM/LLD **20.1.8** at **-O0** and **-O2**. All twelve
  staged files matched the supplied archive. The runner checked the pin
  compiler and runtime hashes and rebuilt the Unicode width table for
  comparison. No compiler faults surfaced.
- Per level, 20 byte, 86 grid, 133 parser and two exploratory replays
  passed, along with the partial reply-ring drain and refill.
  The grid fuzzer replayed 256 scripts of 120 print and resize operations
  per level with seed `0x5245464c4f57`, covering both resize policies.
  It checked the cursor, both caps, the final wrap link and wide lead
  and continuation cells after each operation. The unchanged byte fuzzer
  replayed 10,000 streams per level with seed `0x4e49545459`. Neither
  fuzzer found a failure or a difference between optimization levels.
- A separate primary-grid probe resized from 511 × 512 to 512 × 512 with
  all 10,000 history slots preallocated in each ring. It passed in about
  1.5 s at -O0 and 1.4 s at -O2, including process and snapshot overhead.
  This measured allocation and resize with an empty history.

### Calibration

| File | Physical lines |
| --- | ---: |
| `src/grid.npk` | 799 |
| `src/parser.npk` | 609 |
| `src/replies.npk` | 101 |
| `src/width.npk` (generated) | 518 |
| `tests/replay.npk` | 347 |
| `tests/run.py` | 329 |
| `tests/fuzz_inputs.py` | 32 |
| `tests/golden.json` | 169 |
| `tests/grid_golden.json` | 217 |
| `tests/parser_golden.json` | 551 |
| `tests/generate_width.py` | 82 |
| Total | 3,754 |

The final two-level build took 1.724 s, including 0.640 s to emit IR,
0.269 s for the -O0 backend and link, and 0.815 s for the -O2 optimizer,
backend and link. Grid fuzz took 0.684 s and byte fuzz took 14.527 s
across both levels.
