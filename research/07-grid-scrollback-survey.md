By Astra (OpenAI), task by Muse Wonder (Meta).

# Grid and scrollback storage for Nitty

A width change exposes the difference between a physical row and a logical line. At four columns, printing `abcdef` produces a row ending in `d` and a continuation containing `ef`. Printing `abcd`, then a hard break and `ef`, can leave the same visible letters. At six columns, a reflowing model needs to know which pair it may join. Where that boundary falls between history and the live screen matters as much as how a cell is packed. The implementations below are release snapshots. Runtime behavior and comparative memory use are unverified. [Alacritty reflow][ar] · [WezTerm rewrap_lines][ws] · [xterm.js reflow helpers][xr]

## Alacritty v0.15.1

**Rows and retention.** A row owns a vector of cells. The grid indexes a ring of those rows through a movable origin, with both history and the visible screen in the same storage. A full-screen scroll can rotate that origin and reuse rows. A region starting below the top scrolls without adding history. The limit counts physical history rows in addition to the screen height. Reducing it drops excess history and clamps the viewport offset. [Row][aw] · [Ring storage][as] · [Grid layout and scrolling][ag]

**Text.** Each cell carries a character, foreground, background and flags. A double-width character has a lead cell and a flagged spacer. A separate leading-spacer flag accounts for a wide character that had to wrap from the last column. Zero-width characters accumulate in a vector in the cell's optional shared extra data, so a plain cell needs no separate character vector. [Cell and flags][ac] · [Wide-character handling during resize][ar]

**Resize and damage.** The terminal requests column reflow on the primary grid and disables it on the alternate. Growing can pull cells back across a soft wrap marked by `WRAPLINE`. Shrinking can split a row, repair wide-character boundaries, move the cursor and discard rows beyond the history limit. Damage is either full or a left/right column interval per affected visible row. The damage query also accounts for the old and current cursor, so a cursor move can require a redraw with identical cell contents. [Grid resize][ar] · [Terminal resize and damage][at]

## WezTerm 20240203-110809-5046fc22

**Rows and retention.** A screen holds a `VecDeque<Line>`. The scroll-up path budgets physical screen rows plus configured scrollback rows, reclaiming old rows when the budget fills. A screen with scrollback disabled contributes zero history rows. The screen also translates between deque positions and stable row indices, a distinction that lets a consumer refer to a retained row after older rows leave. [Screen, scroll_up and index conversions][ws]

**Text.** WezTerm has two representations for a line. A vector holds cells with grapheme text and attributes. A grapheme can include combining marks, and its text may fit inline or require heap storage. The clustered representation holds one string, runs of attributes measured in columns, and an optional bitset for double-width positions. Expanding it into cells inserts an attributed blank for each extra column of a wide glyph. That makes a column-addressed edit possible without treating the blank as a second printable glyph. [Cell text and width][wc] · [Line storage and editing][wl] · [Cluster layout and conversion][wk]

**Resize and damage.** On a primary-screen width change, the screen joins soft-wrapped rows, wraps the resulting logical lines to the new width and computes an adjusted cursor position. On the alternate screen it prunes lines when narrowing and marks them changed when widening. A line records its last change sequence number. A consumer can ask which stable rows in a range changed since its previous sequence number. [Screen resize and get_changed_stable_rows][ws] · [Line change tracking][wl]

## kitty v0.39.1

**Rows and retention.** The live screen has parallel arrays of CPU and GPU cells. A row map translates visible row numbers into offsets in those arrays. Scrolling a region can recycle the top row by shifting map entries. History is separate, a segmented circular store of physical rows. The screen constructor sets its capacity to at least the initial screen height. When full, the store reuses the oldest slot. An optional second tier serializes evicted rows as styled text into a size-limited byte ring for the pager. The interactive cap counts rows, while the pager cap counts bytes. [Live row allocation and rotation][kb] · [Screen constructor][ks] · [History allocation, pagerhist_push and eviction][kh]

**Text.** A CPU cell holds a character or an index into a shared text cache, plus hyperlink information. Its GPU counterpart holds colours, sprite information and rendition flags including width. A wide glyph has a width-two lead and a width-zero trailer. When a combining mark follows that trailer, the write path steps back to the lead and extends its text there. [Cell definitions and cache access][kc] · [draw_combining_char and wide writes][ks]

**Resize and damage.** Resize rewraps history into a replacement buffer, then rebuilds the main and alternate line buffers. The main path passes in history and checks whether its last row wraps into the screen. The alternate path passes no history. The shared copy loop uses wrap flags to distinguish hard breaks and tracks cursor positions while copying. The screen has a dirty flag and rows have a dirty-text bit. The update path checks that bit when deciding which rows need fresh text rendering. It does not establish how many pixels the compositor ultimately repaints. [Resize and screen update][ks] · [Rewrap loop][kr] · [Row dirty bits][kb]

## xterm.js 6.0.0

**Rows and retention.** A buffer uses a circular list of physical rows. The normal buffer's maximum length is visible rows plus the scrollback setting, subject to the implementation's maximum list size. Pushing onto a full list advances the start index and evicts the oldest row. The alternate buffer has no history allowance. Separate offsets locate the live screen and the user's displayed viewport within the list. [Buffer and capacity calculation][xb] · [Circular list][xl] · [Normal and alternate setup][xs]

**Text.** Each row has a typed array with three 32-bit words per column for content, foreground and background, with width and rendition encoded in those fields. Row-local maps hold combined strings and extended attributes by column. The print path can extend a preceding glyph with another code point. A width-two glyph occupies a lead and a width-zero continuation. The row's `isWrapped` flag records that it continues the previous row. [BufferLine layout and accessors][xc] · [InputHandler print path][xi] · [Wrap groups][xr]

**Resize and damage.** The scrollback-enabled reflow path joins or splits wrap groups and handles a wide glyph at a new right margin. Reflow of the cursor's own logical line depends on the `reflowCursorLine` option. Alternate-buffer and Windows PTY settings also affect whether reflow runs. In this release the post-reflow trim on shrink sits inside the reflow-enabled branch, so shrinking the viewport alone does not imply that every backing row was truncated. During parsing, a dirty-row tracker accumulates a first and last row. The input handler adjusts this range for the displayed viewport before requesting a refresh. [Resize conditions and ordering][xb] · [Width-boundary arithmetic][xr] · [DirtyRowTracker and refresh request][xi]

## libvterm v0.3.3 (comparison only)

**Rows and retention.** Each allocated screen buffer is a flat row-major array of cells. The alternate buffer can be allocated separately. For scrollback, the library offers callbacks to push a row leaving the primary screen and pop a row back during growth. It passes a width and an array of screen cells. The embedding application owns retention and eviction, so there is no library history cap in either lines or bytes. Nitty's ecosystem inventory assigns libvterm a comparison role. [Screen buffers and scrollback callbacks][vs] · [Public interface][vh] · [Ecosystem inventory](04-ecosystem-inventory.md)

**Text.** The internal cell stores a fixed array of code points and a pen carrying attributes and colours. The write loop copies up to six code points total, including the base. It marks the trailing column of a wide glyph with an internal sentinel. The public cell accessor reconstructs the lead cell's width by inspecting its neighbour. This gives combining text a bounded representation with an observable limit. [putglyph and get_cell][vs] · [Public character limit and cell fields][vh]

**Resize and damage.** Reflow starts disabled. In that mode the resize routine copies each row independently and clips excess columns on shrink. With reflow enabled, it consults continuation metadata to group old rows and redistribute their cells. Rows pulled from application-owned history follow a separate callback path that copies to the available width. The screen reports damage rectangles through a callback. The consumer can choose immediate damage, same-row merging, accumulation into a bounding rectangle, or scroll-aware merging with rectangle moves. Resize damages the whole screen. [Resize, damage merging and flush][vs] · [Reflow and damage API][vh]

## Implications for Nitty 0.3

Two native storage options fit the planned pure core. Both could present the same visible rows and cursor through the existing display seam. Their costs fall on different operations. [Core architecture scope](../PLAN.md) · [Display frame contract](05-seam-contracts.md)

| Option | What becomes simple | What the core must pay for |
| --- | --- | --- |
| One bounded ring of physical cell rows for the primary screen and history, plus a separate alternate grid | A column edit indexes directly into a row. Scrolling the whole screen advances an origin. A viewport reads one sequence even when it straddles history and live output. [Alacritty][ag] · [xterm.js][xb] | History keeps column slots even for short rows. A narrow resize can create enough rows to evict old output. Reflow needs soft-wrap flags and a mapping for the cursor and viewport before eviction. A row cap alone leaves variable-length combining data unbudgeted. |
| Dense editable screen plus a separate bounded history of attributed text runs | The active grid stays cheap to overwrite. Frozen history can omit repeated attributes and unused columns. The core can account for retained bytes if predictable history memory matters more than retaining a fixed number of rows. [WezTerm's run representation][wk] · [kitty's separate history][kh] | Scrolling out requires encoding, and scrolling back into view requires reconstructing cells. History must preserve styled blanks, display widths and the wrap across its last row and the first live row. Width changes and cursor anchoring cross two representations. A byte cap can retain very different numbers of lines for different workloads. |

**A frame question for Muse.** The 0.2 contract gives each displayed cell one scalar plus a wide continuation marker. A base `e` followed by U+0301 COMBINING ACUTE ACCENT needs two scalars in one column to preserve the input sequence. Either design can retain both internally. To present them faithfully, 0.3 needs a corresponding frame representation or an explicit display limitation. Dirty rows or column intervals can remain internal while the driver accepts complete frames. [Display contract](05-seam-contracts.md) · [Alacritty extra characters][ac] · [WezTerm grapheme cells][wc]

**A test that distinguishes the policies.** Give each candidate the same small history budget. Put a soft wrap across the history/screen boundary and a hard break with the same visible letters elsewhere. Narrow and widen with a wide glyph near the margin, then repeat on the alternate screen. Specify which rows survive the cap, which glyph owns each continuation, and where the cursor and viewport land. A separate cursor-only move should preserve every cell while updating the presented cursor. These are proposed headless checks for the manager's eventual policy. The earlier testing survey explains why a final grid alone misses the cursor case. [Testing landscape](02-testing-landscape.md)

[ar]: https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/src/grid/resize.rs
[as]: https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/src/grid/storage.rs
[ag]: https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/src/grid/mod.rs
[aw]: https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/src/grid/row.rs
[ac]: https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/src/term/cell.rs
[at]: https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/src/term/mod.rs

[ws]: https://github.com/wezterm/wezterm/blob/20240203-110809-5046fc22/term/src/screen.rs
[wc]: https://github.com/wezterm/wezterm/blob/20240203-110809-5046fc22/termwiz/src/cell.rs
[wl]: https://github.com/wezterm/wezterm/blob/20240203-110809-5046fc22/termwiz/src/surface/line/line.rs
[wk]: https://github.com/wezterm/wezterm/blob/20240203-110809-5046fc22/termwiz/src/surface/line/clusterline.rs

[kb]: https://github.com/kovidgoyal/kitty/blob/v0.39.1/kitty/line-buf.c
[ks]: https://github.com/kovidgoyal/kitty/blob/v0.39.1/kitty/screen.c
[kh]: https://github.com/kovidgoyal/kitty/blob/v0.39.1/kitty/history.c
[kc]: https://github.com/kovidgoyal/kitty/blob/v0.39.1/kitty/line.h
[kr]: https://github.com/kovidgoyal/kitty/blob/v0.39.1/kitty/rewrap.h

[xb]: https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/buffer/Buffer.ts
[xl]: https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/CircularList.ts
[xs]: https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/buffer/BufferSet.ts
[xc]: https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/buffer/BufferLine.ts
[xi]: https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/InputHandler.ts
[xr]: https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/buffer/BufferReflow.ts

[vs]: https://github.com/neovim/libvterm/blob/v0.3.3/src/screen.c
[vh]: https://github.com/neovim/libvterm/blob/v0.3.3/include/vterm.h
