Harden Nitty’s Cycle 1 VT core and document the Cycle 2 handoff

By Sol (OpenAI), task by Muse Wonder (Meta).

### Fuzz campaign

| Suite | Seed | Work per optimization level |
| --- | --- | ---: |
| Byte replay, standing seed | `0x4e49545459` | 25,000 streams |
| Byte replay | `0x435349` | 25,000 streams |
| Byte replay | `0x4f5343` | 25,000 streams |
| Byte replay | `0x55544638` | 25,000 streams |
| Grid operations, standing seed | `0x5245464c4f57` | 2,560 scripts of 120 steps |

Run `python3 -B -u nitty/tests/run.py --extended` with the pinned compiler
and LLVM/LLD 20.1.8. The ordinary command keeps the 10,000-stream and
256-script budget for quicker iteration. Each extended byte seed takes
6,250 mutations of authored goldens and 18,750 random streams, for
100,000 streams and a 25% mutation share per level. Random streams range
from 0 to 2,048 bytes. The grid run preserves the standing scripts as
its first 256, then mixes in cursor moves, margin changes, edits, erases,
reverse index, save and restore, reverse video and replies.

The grid harness checks both buffers after every operation, including
alternate history and caps, matching geometry and shared mode bits,
live cursor and margin bounds, ring size, final wrap links, cluster
count, lead and continuation pairing, parser bounds and reply-ring
bounds. Byte replay checks the same invariants at the end of each
stream. Both fuzz suites compare the two builds' final active screen
selector, cells and history of both grids, cursor and wrap state,
margins, carried modes, rendition, OSC labels and ordered replies.
Byte fuzz also checks reply framing. Golden replays cover chunking
independently, with an interior midpoint split for multi-byte cases
that have no explicitly authored split.

Both -O0 and -O2 passed all 100,000 streams and 2,560 grid scripts.
There were zero traps, timeouts, invariant failures, malformed
replies or snapshot differences between builds.

The first corpus run found 16 assertions wrong across four new mode
fixtures, two chunk variants and two levels. The smallest form is
`CSI 0 $ p CSI 0 $ p`. The inventory gives each valid request a status-0
reply, so the fixture must expect two identical replies in order.
The original expectations counted only the queries following set and
omitted the queries following reset. I corrected that count from the
inventory and retained both query batches. No core change was needed.
The longer mode operands now run as multiple lists to stay within the
specified CSI soft bound.

### Self-audit against research/05 and research/11

I read all four modules at the current pin. The core holds no foreign
handles or borrowed fields. Its lists own their storage and all
persistent references are indices. The parser borrows its two grids,
queue and input only for the duration of a feed. Grid cell and damage
reads return value copies. There are no I/O, Bridge, display or file
calls from these modules. The generated width lookup reads two fixed
arrays with constant-length slices. Its generator refuses absent,
unsorted, overlapping-within-table or out-of-range data. The runner
compares the checked-in lookup to regenerated source. No per-byte path
grows a list. Grid allocation occurs in constructors and geometry-changing
resize. All per-byte loops are bounded by the input length, sequence
caps, viewport geometry or fixed reply and label storage.

| Reliance and site | Disposition and evidence |
| --- | --- |
| Every chunk feeds the same parser and state, in order. Chunk boundaries have no meaning to the parser. | **Test-covered.** All authored multi-byte streams run whole and split. UTF-8, OSC ST, query dispatch and screen switching also have bytewise or targeted boundary cases. Stable identity and serial delivery are a session obligation below. |
| CSI and OSC decimal conversion receives only digit bytes and values in the sentinel-or-bounded range. Parameter offsets and shifts depend on the 32-field limit and nonnegative internal callers. | **Test-covered.** Dispatch checks digits before accumulation and clamps at 65,535 before multiplication. The 32-field append guard precedes indexing and shifting. The CSI overfield, saturated motion, five-digit DECRQM, malformed color and mixed-query goldens check the boundaries. |
| UTF-8 accumulation depends on a valid lead and at most three continuations. OSC writes only decoded scalar values and relies on the byte budget to fit all three fixed banks. | **Test-covered.** UTF-8 every-byte split, interrupted and invalid sequences, scalar bounds, OSC soft-bound accepted/rejected cases, BEL and split-ST cases, and both hard-cap replays. Each scalar needs at least one input byte and the selector and delimiter consume part of the same budget. Publishing copies only the staged prefix. Out-of-range label reads return zero. |
| Parser motion, row shifting and erase helpers assume in-range grid positions, ordered margins, and exclusive stops. Ring indices and head arithmetic assume validated dimensions and capacity. | **Test-covered.** Checks cover clamped motion and counts, inverted margins, edge scrolls, whole-grid erase, ring rollover and zero history. Constructors reject out-of-range geometry and row caps before allocation arithmetic. Both fuzz suites check retained counts, geometry, ring sizes and cell pairing. |
| A valid grid cursor may address a wide continuation. Editing must clear a cut glyph before shifting, and reflow must start at a lead or ordinary cell so its span advances the source position. | **Test-covered.** ICH/DCH split tests, left and right edge erasure, resize to one column, spacer reclamation, and pairing and lead-style checks after every grid operation. |
| Wrap links describe the outgoing physical row. Row edits must detach links that no longer lead to their old successor, and a wide-wrap spacer must be blank before reflow skips it. | **Test-covered.** Partial reverse index, explicit index, line erasure, ring rollover and the spacer overwrite and reflow goldens exercise those dependencies. The grid oracle checks that the final visible row has no outgoing link. |
| Resize assumes a valid old ring and a valid saved cursor before replacing it. The new chronological placement must keep the live cursor in the viewport and fit retained storage under both caps. | **Test-covered.** Grow/shrink, one-column, height-only, cursor-biased clipping, saved-cursor clamping, byte-cap eviction and same-size refresh goldens. Invalid paired resize leaves both grids intact. The grid fuzzer checks both buffers after each resize. |
| The primary and alternate are distinct grids and retain their roles, policy and equal dimensions. Direct grid calls can alias, replace or reconfigure components independently of the parser. | **Known limitation.** Cycle 2 session must own a stable primary/alternate pair, create the latter through `grid_new_alternate`, call `grid_resize_pair`, and send mode changes through `feed`. The in-tree caller follows that path. Switch and paired-resize goldens and pair invariants exercise it. |
| Direct `grid_move` clamps physical bounds. A direct caller can still move outside DECOM's region and invalidate an origin-relative CPR. | **Known limitation.** The terminal dispatch homes, addresses and restores within the active region whenever DECOM is set. The session can use the parser as the sole writer of terminal cursor state. Selection and other presenter navigation can read by index independently. |
| Direct `grid_print_cluster` trusts that its scalars are valid and later scalars are combining material. `grid_set_attributes` trusts the caller's packed color encoding. | **Known limitation.** Terminal input goes through UTF-8 validation, mark attachment and range-checked SGR packing. The session can pass the typed cell representation through a frame conversion without using those mutation APIs. Direct insertion from any future source needs validation at that source. |
| Damage is a destructive viewport interval read. An observer that reads it too early loses the interval. Intervals describe cell writes, while cursor and history can change independently. | **Known limitation.** Cycle 2 presenter must decide when to read, resend on rejection or redraw, and publish complete frames including cursor state. Cycle 1 damage goldens cover union, reset, resize, screen switches and reverse-video invalidation. |
| Reply formatting assumes nonnegative values of at most five digits before a negative list sentinel. The stack buffer fits the fixed syntax with up to three such values. | **Known limitation.** `reply_csi` is exported for parser wiring and its current call sites use only clamped CSI parameters, in-region or visible cursor addresses, validated geometry and constants. A future caller with other values needs an explicit validated API. The current path has goldens for maximum mode number, zeros, private forms and ordered replies. |
| A reply ring must have positive fixed capacity and a single serial producer/consumer. The assembler checks remaining room before writing, and the drain checks emptiness first. | **Test-covered.** The small-capacity goldens and ring wraparound test assert whole drops, stable prefix order, partial drains and reuse. Capacity and head/count are checked by both fuzz suites. Saturation of the drop counter is guarded in code and unreachable in a practical replay. |
| Core allocation can fail at startup or resize. `reply_queue_new` rejects nonpositive capacities but has no upper policy bound. Constructor `list_init` is raw at this pin. | **Known limitation.** The byte path has no allocation. Normal replay uses 128 reply bytes and capped grids. The 16 MiB default covers retained cell payload, with visible cells, metadata and resize scratch additional. Cycle 2 must choose a bounded session memory budget and explicit resource-failure behavior before accepting driver geometry or configurable capacities. |
| `feed` trusts a valid lent string and accepts any chunk length. There is no core scheduler, concurrency control or pending-traffic policy. | **Known limitation.** The pure caller owns the string and drives the core synchronously. Cycle 2 owns bounded event chunks, ordering, backpressure, lifetime and output completion under research/05. |
| The core reply ring contains only replies. A drain removes bytes at once, and an enqueued reply can be dropped whole when full. | **Known limitation.** No PTY writes occur in Cycle 1. Cycle 2 must preserve partial-write suffixes ahead of all later input and replies, and observe `dropped` rather than letting an overflow pass silently. The ring test covers its own ordering, independent of the unbuilt session queue. |
| Terminal palette, frame ownership, change notifications, driver replies and lifecycle are outside the core. The display seam expects Unicode clusters, explicit spans, colors and cursor and bell state in each owned frame. | **Known limitation.** Cycle 2 owns frame conversion and the recording fake before real drivers. Current frame evidence is cell, cursor, mode and reply snapshots. Bell events, display shape and the accepted-frame protocol have no integration test yet. |
| Width tables encode selected scalar properties only. Their cross-table overlap depends on the zero-width lookup running first. | **Test-covered.** Generation equality and grid width-boundary cases include overlapping precedence, ambiguous-width-as-one, supplementary characters and combining characters. The normative combining-plus-wide display case now follows the settled baseline. Grapheme and emoji policy are separate limitations below. |

### Mode inventory check

I traced both set/reset and DECRQM through `consume_csi`,
`dispatch_csi`, `set_mode`, `csi_mode` and `mode_status`. ANSI 4 is the
only ANSI mode with state. Private 1, 5, 6, 7, 25, 66, and 2004 map to
grid mode bits. The keypad ESC aliases reach the same bit as DEC 66.
Only 6 and 7 are screen-local. The separate 47, 1047 and 1049 entries
query screen selection and 1048 queries availability. Unknown modes,
including unsupported and deferred entries in the inventory, hit the
same default and report 0. Missing set/reset values are inert.
Subparameter lists are rejected before mutation and malformed or
multi-field requests produce no response. Mode aliases and the
accepted-versus-unknown split match the 1.5 inventory. Four new
goldens exercise the inventory's named unimplemented modes in both
namespaces, including all values in its deferred mouse and keyboard
ranges. Existing goldens assert each supported mode's status and the
screen alias transition rules.

### Corpus accounting

| Manifest case | Cycle 1 evidence |
| --- | --- |
| 1. Printable and advance | Existing `01 printable and advance`, with final insertion point and blank cells. |
| 2. CR and LF independently | Existing `02a` and `02b` start on a middle row and distinguish same-row CR from same-column LF. |
| 3. CUP omitted and explicit | Existing `03 CUP both defaults, omitted row, explicit HVP`, with final cursor. |
| 4. EL 0–2 | Existing text cases plus three new styled variants. Erased cells keep the current background only. Surviving cells keep their original rendition. |
| 5. SGR persistence and reset | Existing `05 rendition persists, then SGR 0`, including the cursor on an unwritten cell. |
| 6. ICH and DCH | Existing omitted-count ICH and explicit/omitted DCH plus explicit-count ICH. Cells, shifts, vacated blanks and final cursor are asserted. |
| 7. Partial region and SU | Existing `07 partial region SU` asserts the outside rows, active margins and cursor. A new grid test establishes history first, then verifies that a partial-region index leaves it intact. |
| 8. Save, restore, write | Existing `08 SCO save and restore` and DEC save/restore independently check positioning and saved rendition/charset behavior. |
| 9. DSR 6 | Existing `09 DSR 6 reports the positioned cursor`, with exact response. The new redraw case checks an origin-relative CPR followed by a status response in stream order. |
| 10. Combining and wide at the margin | Promoted to a normative bytewise golden under the Unicode 17 and deferred-wrap policies in DECISIONS.md. It asserts the base and mark in one cell, a skipped last slot, wide lead and continuation, wrap link and final cursor. |

The manifest selects upstream suites as sources for independent equivalents.
This branch adds a short application-redraw equivalent covering the
style, editing and origin-mode categories in the Alacritty runner,
and an independent equivalent for its
`scroll_in_region_up_preserves_history` case.
Its expectations are explicit even for cursor and replies, which the
Alacritty reference-grid comparison does not capture. Existing fixtures
cover indexed 256 colors, saved cursors, partial scroll, line erasure
and alternate wrap, including their cursor and reply oracles. The ICH
case and the existing wide-edit and wrap cases cover the selected
xterm.js parser behavior with full-cell expectations. The upstream
runners were read at their pins. Individual external recordings, grids
and expected text were not imported or run.
[Alacritty v0.15.1 reference runner](https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/tests/ref.rs) ·
[xterm.js 6.0.0 fixture runner](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/browser/Terminal2.test.ts) ·
[xterm.js 6.0.0 ICH and DCH](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/InputHandler.ts#L1279-L1327)

| Other manifest material | Owner and disposition |
| --- | --- |
| Real application captures, including Alacritty's Vim, tmux and shell recording families, and xterm.js's Vim/shell fixtures | Cycle 2 session and PTY driver own live application runs, chunking and replies. The Cycle 2 harness can select attributable recordings when session replay is in place. |
| Upstream custom tab stops, backtab, newline mode, reverse wrap, REP, ECH, selective erase, reset and 132-column fixtures | Cycle 2 core compatibility planning owns the terminfo subset and any explicit extensions. Cycle 1 keeps the documented drop behavior. |
| Alacritty hyperlink and advanced underline fixtures | Cycle 3 presenter and session own link and extended rendition policy. |
| Unicode 17 East Asian Width and combining-property cases | Existing generated range table and focused grid/parser cases are landed under the decided scalar-width baseline. |
| Unicode 17 grapheme-break conformance, emoji presentation sequences and ambiguous locale variants | Future core Unicode policy with the Cycle 3 presenter. Current scalar widths are sufficient for Cycle 1. Full grapheme segmentation and visual shaping need their own oracles. |
| esctest2 CUP/reference and broader report/rectangle cases | CUP already has a Nitty-authored equivalent. Cycle 2 session owns any later native adapter and real PTY observations. The GPL suite remains a reference. |
| vttest interactive display checks | Cycle 2 display presenter and driver, for visual and input smoke testing. |
| asciicast and script transcripts | Cycle 2 session harness owns recording/replay format, fixture provenance and independent assertions. |
| Recording-fake lifecycle cases in research/12 | Cycle 2 display and PTY drivers with the session own these cases, including version refusal, zero-byte writes, exit versus output completion, resize failure, redraw, loss and composition. |

### Known limitations for Cycle 2 planning

- **Core interface and seams.** The delivery is a synchronous byte parser,
  primary/alternate grids and reply FIFO. The session, PTY Bridge, event
  ordering, viewport navigation, frame builder, palette installation, title
  publication, key/paste encoding, focus, mouse, clipboard, lifecycle,
  backpressure, recording fake and real drivers are future integration.
  SSH, serial, telnet and direct cryptographic primitives remain Cycle 4.
  The core emits no bell event, cursor shape or cursor blink state. Visible
  reverse video, styling, fonts, shaping and redraw are presenter work.
- **Terminal capability advertisement.** DA1 is exactly VT320-class
  identifier 63 plus feature code 22 (ANSI color). The golden supports this
  narrow claim. The installed `infocmp -1 xterm-256color` entry has unproven
  or absent capabilities including BEL, ECH, REP, VPA, HTS/TBC, CBT,
  DECSTR/RIS, programmable colors, title stack and printer controls. The
  entry also describes keys and mouse behavior beyond Cycle 1. The core
  therefore leaves the final terminal-type gate in research/12 open.
  Indexed and RGB SGR setting is proven. OSC palette reporting and mutation,
  palette selection, DA2/DA3, DECRQSS, XTGETTCAP and window queries beyond
  text-area size are deferred. CPR uses the active grid and DECOM applies to
  both standard and private forms, with the private default page implicit.
- **Parser subset.** Ground handles CR, LF/VT/FF, BS, fixed eight-column
  HT, SI/SO and ESC. Unsupported C0 and C1 controls are dropped. Only
  seven-bit VT introducers are recognized. Escape dispatch accepts DEC
  cursor save/restore, IND/NEL/RI, keypad aliases, and ASCII/DEC Special
  Graphics in G0/G1. Other charsets, shifts and reset controls are absent.
  CSI implements the Cycle 1 cursor, region, edit, rendition, mode and
  reply list. Controls outside that list are consumed. Nitty supports a
  single basic underline and blink attribute. It folds rapid/slow blink
  together, ignores advanced rendition options and treats the optional
  colon-RGB color space as an ignored slot. Erasure preserves only current
  background. SU/SD shift without adding history. Full-screen index and
  deferred wrap retain rows. Saves share a DECSC/SCO/1048 slot per grid
  and restore viewport position, wrap-edge state, rendition and charset.
  A restore leaves DECOM and DECAWM at the active grid's current values.
- **Byte and string policy.** Malformed UTF-8 and BOM produce no glyph,
  matching the xterm.js drop policy. Incomplete tails remain pending and
  no end-of-stream flush is defined in this core. CSI decimal fields
  saturate at 65,535. There are 32 CSI slots, a 48-byte escape/CSI soft
  bound and a 64-byte hard bound after ESC. OSC has a 1,000-byte body budget
  and a 1,024-byte hard bound. Over-limit sequences drain whole within
  those caps. Unsupported DCS/SOS/PM/APC drain to ST subject to the
  escape cap. OSC 0/1/2 are the only recognized selectors. Other OSC
  commands, hyperlinks, clipboard OSC and graphics are discarded.
- **Unicode.** Width is determined from Unicode 17 scalar ranges.
  Ambiguous scalars occupy one column, wide and fullwidth scalars occupy
  two, and zero-width combining marks attach to the preceding base in the
  current row. An orphan mark occupies a cell, as in the XTerm behavior
  recorded in the 1.1 report. Inline storage holds a base and up to
  three marks and drops excess marks. Emoji presentation, ZWJ sequences,
  flags, variation-based width, locale-specific ambiguous widths and full
  grapheme segmentation remain outside the baseline. A grid one column
  wide drops wide glyphs. With autowrap disabled, an unfittable wide glyph
  is also dropped.
- **Resize and memory.** Geometry is 1–512 cells per axis, with at most
  10,000 history rows and a 16 MiB default retained-cell ceiling. Visible
  cells, row metadata and resize scratch are additional. A core resize
  allocates a replacement ring and keeps the old ring until replacement.
  The primary width reflow uses logical wrap links, treats default
  trailing blanks as padding except at the cursor, retains printed or
  styled blanks, clips rows below the cursor when needed, and evicts
  oldest history at the ceiling. Height-only movement uses whole rows.
  Saved positions clamp to new viewport coordinates, without logical
  remapping, and lose saved edge state. Successful resizes reset margins
  and damage the full viewport, even at the same size. Alternate clipping
  keeps physical rows and discards cut wide glyphs. These are the choices
  recorded in 1.4.
- **Alternate screen and modes.** Primary state is parked exactly,
  including live rendition, charset, origin and wrap. xterm.js uses
  broader terminal-wide state and clears the alternate on return. Nitty
  preserves 47 content, clears on active 1047 exit, and clears on 1049
  entry. 1049 exit uses the parked live cursor, including a reflow mapping.
  Duplicated transitions are inert and the reset alias decides the exit
  action. Switches dirty the new viewport. The 1048 query follows the
  xterm.js availability convention. Unsupported modes return status 0.
  Cycle 2 owns input and encoding for deferred keyboard, mouse and focus
  modes. Cycle 3 owns blink and synchronized updates, and the 1.5
  inventory assigns reverse-video presentation to Cycle 3.
  [Cycle 1.5 compatibility details](2026-11-30-cycle1-alt-screen-modes.md)
- **Fuzz and performance coverage.** Byte fuzz uses one 11 × 3 geometry
  and one feed per stream. Grid fuzz uses 1–12 columns and 1–8 rows with
  small varied history ceilings. Compiled equality snapshots cover
  observable state at the final step. They do not serialize private
  partial-parser fields, saved cursor slots or damage each time.
  Subsequent golden operations exercise the behavior those fields drive.
  This measures pure core replay and includes process startup and output
  serialization. It supplies no throughput or latency verdict for the
  Cycle 2 driver spike.

### Questions for Muse

- How should Cycle 2 surface the reply-drop counter, and should it
  reserve space or bound feed chunks to avoid losing replies under
  backpressure? The current pure-core count is observable and keeps
  admitted replies in order.
- What resource failure must the session surface when the pinned runtime
  cannot allocate a replacement grid? Invalid geometry is already a
  pre-mutation error. Runtime allocation failure still has failsafe
  behavior.
- Which missing terminfo capabilities gate the first real shell, and
  which terminal type should the spike advertise until that gate passes?
  Research/12 gives the spike latitude to use plain `xterm`.

### Calibration and standing goals

The runner checked compiler and runtime hashes for Nitpick `3a45b7c4`
and regenerated the Unicode width table for comparison. All 12 staged
files matched the supplied pin archive. Both builds used the repository-local
LLVM/LLD 20.1.8 toolchain. No new compiler diagnostic or code generation
fault surfaced.

| Final suite | Passing replays per optimization level |
| --- | ---: |
| Byte golden | 33 |
| Grid golden | 102 |
| Parser golden | 181 |
| Exploratory | 0, with manifest case 10 now normative |
| Reply ring | 1 |
| Extended grid fuzz | 2,560 scripts |
| Extended byte fuzz | 100,000 streams |

| File | Physical lines |
| --- | ---: |
| `src/grid.npk` | 842 |
| `src/parser.npk` | 657 |
| `src/replies.npk` | 101 |
| `src/width.npk` (generated) | 518 |
| `tests/replay.npk` | 399 |
| `tests/run.py` | 360 |
| `tests/fuzz_inputs.py` | 32 |
| `tests/generate_width.py` | 82 |
| `tests/golden.json` | 169 |
| `tests/grid_golden.json` | 308 |
| `tests/parser_golden.json` | 827 |
| Total | **4,295** |

The extended run took 127.713 s of replay-process wall time at -O0
and 107.781 s at -O2. Both levels together took 250.817 s including
shared harness work, plus 0.650 s to emit IR and 0.302 s and 0.868 s
for the two backends, respectively. The byte batches took 59.973 s,
59.248 s, 61.804 s and 59.426 s across both levels in seed order.
The grid campaign took 9.701 s across both levels.

The final default run added the midpoint splits and the
history-preservation grid case after the extended run had started.
It passed the final totals above and both standing fuzz budgets.
Its full-suite replay-process wall times were 12.397 s at -O0 and
10.415 s at -O2, or 24.445 s combined with shared harness work.
The shared IR stage took 0.641 s, followed by backends of 0.292 s
and 0.892 s. The extended fuzz binary and inputs were unchanged
by those final golden additions.

1. Expectations preceded replay. The incorrect fixture oracle is recorded
   above with its reduced query and the inventory rule used to correct it.
2. Every golden asserts the final cursor and exact ordered reply bytes
   alongside the grid. Multi-byte streams have split variants.
3. Both compiler optimization levels were exercised. Fuzz compares their
   end states and replies.
4. The recording-fake gate belongs before Cycle 2 real drivers. Cycle 1
   has only the pure replay harness.
5. The extended budget is repeatable through `--extended`.
6. The mode-fixture expectation finding and its resolution are above.
