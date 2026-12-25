Implement Nitty’s Cycle 1.5 alternate screen and modes

By Sol (OpenAI), task by Muse Wonder (Meta)

### Pin diagnostic

At pin `3a45b7c4`, the result checker rejects a short-circuit guard with
`NITPICK-TAINT-001` (DEF-381 / D-007). The minimal statement is
`if (!r.is_error || r.err != Demo) { exit 1i32; }` with `r` bound as
`Result<NIL>` from a fallible function and `Demo` an error declared by the
module. The harness uses the pin’s documented positive `if (r.is_error)`
branch before reading `r.err`. No code generation or optimization faults
surfaced.

### Screen switching

| DEC private mode | Set | Reset | Source |
| --- | --- | --- | --- |
| 47 | Activate the alternate at its own cursor. | Activate primary and retain the alternate viewport and cursor. Both directions leave the save slots alone. | [XTerm 411 mode dispatch](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-411/charproc.c#L7391-L7403) |
| 1047 | Activate the alternate and keep its viewport. | Clear and home the active alternate, then activate primary. | [XTerm 411 mode dispatch](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-411/charproc.c#L7378-L7390) |
| 1048 | Save the active grid’s cursor state in its usual DECSC slot. | Restore from that grid’s slot using the existing DECRC rules. The active grid stays selected. | [XTerm DECSET and DECRST](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html#h2-Functions-using-CSI-_-ordered-by-the-final-character_s_) |
| 1049 | Save the primary cursor in its DECSC slot, clear and home the alternate, then activate it. | Reactivate the primary using its parked live cursor. This preserves the cursor’s reflow mapping if geometry changed during the excursion. The alternate viewport is retained until a clearing transition. | [XTerm 411 mode dispatch](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-411/charproc.c#L7364-L7377) |

For the three switching aliases, an enter while already on the alternate
and an exit while already on the primary have no effect, including on
clearing and saving. The reset parameter determines the exit action even
if another alias entered the alternate. Parameters in a list run in
stream order and operate on the grid selected by the preceding parameter.
A clear erases with the alternate’s current background and homes to the
alternate’s origin, including its top margin when DECOM is set. All actual
screen changes invalidate the new viewport. These are Nitty compatibility
choices. XTerm 411 separately guards its buffer transitions and issues
additional save, restore, or clear calls for 1049. [XTerm 411 dispatch](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-411/charproc.c#L7364-L7403) · [Buffer transition helpers](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-411/charproc.c#L9119-L9149)

The alternate has geometry-sized storage, zero history rows and bytes,
and permanent clip policy in the normal feed/resize path. Paired resize
calls the Cycle 1.4 resize entry point for both buffers, including the
inactive one. The primary reflows, while the alternate keeps its physical
rows and drops right-edge wide glyphs that no longer fit. Invalid geometry
is rejected before either grid mutates. Switching itself allocates
nothing. The caller retains ownership of the two grids, parser and reply
ring. [XTerm alternate-screen model](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html#h2-The-Alternate-Screen-Buffer) · [xterm.js 6.0.0 buffer construction and resize](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/buffer/BufferSet.ts#L34-L114)

### State ownership

- **Per grid.** Cell data, scrollback, wrap links, damage, row and column,
  pending wrap and right-edge state, margins, live SGR rendition,
  G0/G1 designations and shift selection, and the DECSC slot. That slot
  holds cursor and edge state, rendition, and charset state. Origin and
  autowrap are local because changing them can home the cursor or
  invalidate pending wrap. xterm.js similarly stores margins and saved
  cursor state in each buffer. Its activation functions copy cursor
  coordinates and discard the alternate on every return. Its live
  attributes, charset selection, origin and autowrap are terminal-wide.
  Nitty parks the full primary state to meet the exact restoration rule
  and retains alternate state across a 47 excursion. [xterm.js Buffer](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/buffer/Buffer.ts#L17-L53) · [BufferSet](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/buffer/BufferSet.ts#L68-L114) · [InputHandler and rendition](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/InputHandler.ts#L119-L130) · [CharsetService](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/services/CharsetService.ts#L8-L31)
- **Shared.** Screen selection, UTF-8 and control-sequence decoding,
  OSC title and icon labels, and one ordered reply queue. Insert mode,
  cursor visibility, application cursor keys, application keypad,
  bracketed paste and reverse video are session-wide bits exposed by
  both grids. The existing OSC 0/1/2 state remains visible across switches.
  xterm.js likewise uses a terminal-wide service for its shared modes.
  [xterm.js CoreService](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/services/CoreService.ts#L11-L32)

### Mode inventory for 1.6

Accepted lists are numeric, with the `?` prefix selecting the DEC
namespace. The tables cover every value the dispatcher can see through
65535. Dropped and deferred values have no set/reset effect and receive
status `0` on a syntactically valid single-parameter DECRQM. Missing
set/reset values have no effect. Queries with omitted parameters,
multiple fields or subparameters are consumed without a reply. SM/RM
lists containing subparameters are consumed without applying any mode.
Mode numbers and names use the XTerm SM/RM and DECSET/DECRST tables.
[XTerm control sequences](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html#h2-Functions-using-CSI-_-ordered-by-the-final-character_s_)

| ANSI mode | Classification | Core behavior or owner |
| --- | --- | --- |
| 4 IRM | Implemented | Insert/replace, shared. DECRQM gives 1/2. |
| 2 KAM, 12 SRM | Deferred | Cycle 2 input ownership, for keyboard locking and local echo decisions. |
| 20 LNM | Dropped by rule | The existing explicitly defined LF/CR behavior applies. |
| Every remaining value, including 0 and 7 | Dropped by rule | ANSI dispatch recognizes only IRM. |

| DEC private mode | Classification | Core behavior or owner |
| --- | --- | --- |
| 1 DECCKM, 66 DECNKM | Implemented | Existing 1.3 shared application-key bits, including the ESC = and ESC > keypad aliases. DECRQM gives 1/2. Cycle 2 owns key encoding. |
| 5 DECSCNM | Implemented | Shared reverse-video bit and DECRQM 1/2. A change invalidates the viewport with cell rendition bytes preserved. Cycle 3 owns picture inversion. |
| 6 DECOM, 7 DECAWM | Implemented | Per-grid origin and wrap modes. DECRQM gives 1/2 from the active grid. |
| 25 DECTCEM | Implemented | Shared cursor visibility. DECRQM gives 1/2. |
| 47, 1047, 1049 | Implemented | Screen switching as above. DECRQM reports 1 for alternate and 2 for primary regardless of the sequence that selected it. |
| 1048 | Implemented | Active-grid cursor save/restore. DECRQM gives 1, the xterm.js convention for an available save/restore operation. |
| 2004 | Implemented | Existing shared bracketed-paste bit, with DECRQM 1/2. Cycle 2 owns paste encoding. |
| 8, 67, 1034–1039, 1050–1053, 1060–1061 | Deferred | Cycle 2 input ownership for repeat, backarrow, modifiers and keyboard mappings. |
| 9, 1000–1003, 1005–1007, 1015–1016 | Deferred | Cycle 2 input ownership for mouse reporting, encodings and alternate-scroll input. The input layer owns protocol selection, including which legacy variants merit support. |
| 1004 | Deferred | Cycle 2 input ownership for focus events. |
| 12, 13, 14, 2026 | Deferred | Cycle 3 presentation ownership for cursor blink and synchronized frame updates. |
| Every remaining value, including 2, 3, 4, 45, 69, 95, 1046 and 1045 | Dropped by rule | No state or action for legacy terminal selection, 132-column switching, smooth scrolling, reverse wrap, horizontal margins, or the XTerm alternate-screen permission switch. |

The report conventions for the screen aliases and 1048 follow the
xterm.js 6.0.0 request handler. DECSCNM follows the XTerm mode
definition. [xterm.js requestMode](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/InputHandler.ts#L2136-L2191) · [XTerm mode definitions](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html#h2-Functions-using-CSI-_-ordered-by-the-final-character_s_)

### Verification and calibration

- Authored the switching, state, mode and resize expectations before
  running each corresponding replay. The two Cycle 1.4 clipping cases
  run against the real alternate grid. Additional cases cover 48 scrolls
  with zero history, both buffers’ cursor reports during resize, the
  primary cursor reflow through 1049, ignored duplicate controls, scoped
  saves and charsets, full damage, and unrecognized input-mode reports.
- `python3 -B -u nitty/tests/run.py` passed with Nitpick **3a45b7c4**
  and repository-local LLVM/LLD **20.1.8**. The runner verified the pin’s
  compiler/runtime hashes and checked the generated Unicode width table.
  Each of **-O0 and -O2** passed 20 byte, 100 grid, 157 parser and two
  exploratory replays, plus the reply-ring partial drain and refill.
- Grid fuzz exercised 256 scripts of 120 operations per level with
  seed `0x5245464c4f57`, including switches, scrolling, printing and
  resize. It checked both grids after every operation, including equal
  geometry, cell invariants and empty alternate history. Byte fuzz ran
  10,000 streams per level with seed `0x4e49545459`, including mutations
  of the new byte goldens. Both ran with zero findings and no differences
  across optimization levels.
- Upstream comparisons were source review. Nitty’s verification used
  the pure core harness. Driver, key encoding and presenter behavior
  are outside those checks.

| File | Physical lines |
| --- | ---: |
| `src/grid.npk` | 842 |
| `src/parser.npk` | 657 |
| `src/replies.npk` | 101 |
| `src/width.npk` (generated) | 518 |
| `tests/replay.npk` | 380 |
| `tests/run.py` | 334 |
| `tests/fuzz_inputs.py` | 32 |
| `tests/golden.json` | 169 |
| `tests/grid_golden.json` | 300 |
| `tests/parser_golden.json` | 712 |
| `tests/generate_width.py` | 82 |
| Total | 4,127 |

The two-level build took 1.851 s, with 0.666 s to emit IR, 0.321 s for
-O0 backend and link, and 0.864 s for the -O2 optimizer, backend and
link. Grid fuzz took 0.914 s and byte fuzz took 14.406 s across both
levels.
