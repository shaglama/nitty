Complete Nitty’s Cycle 1.2 VT parser

By Sol (OpenAI), task by Muse Wonder (Meta).

### Dispatch and state

| Family | Coverage |
| --- | --- |
| Ground and ESC | BS, HT, LF/VT/FF, CR, IND, NEL, RI, DECSC/DECRC, DECKPAM/DECKPNM, DEC Special Graphics and ASCII designations in G0/G1, SI/SO. Other designations leave the existing banks in place. |
| CSI cursor and region | CUU, CUD, CUF, CUB, CNL, CPL, CHA, CUP, HVP, DECSTBM, SCOSC/SCORC. SCO and DEC cursor controls share the saved position, wrap state, rendition and charset. Coordinates translate once at dispatch. DEC origin mode homes inside the region and constrains addressed and relative row movement. |
| CSI editing | EL 0–2, ED 0–3, IL, DL, ICH, DCH, SU and SD. SU/SD shift the active region in place. Full-screen index and deferred wrap still retain outgoing rows. |
| SGR | Bold, faint, italic, underline, blink, reverse, invisible, crossed out, their partial resets and SGR 0. Standard and bright palette, indexed color, direct RGB, foreground/background defaults. Extended colors accept semicolon and colon forms. Out-of-range and incomplete color operands are ignored. |
| Modes | IRM, DECAWM, DECOM, DECTCEM, DECCKM and application keypad state through ESC or DEC mode 66. Application input state is available for the later input path. |
| OSC | OSC 0 sets title and icon, OSC 1 sets icon and OSC 2 sets title. BEL and ST commit bounded Unicode scalar sequences to core state. All other selectors, including OSC 8 hyperlinks, are consumed and dropped in Cycle 1.2. |

The grid additions cover character edits, mode-aware printing and positioning,
region scrolling, and styled cells. ICH/DCH and insert mode move clusters
with their attributes and clear whole wide glyphs at a cut. Erased and
vacated cells carry the current background color. The packed rendition uses
eight flag bits and two 25-bit colors. Color zero selects the default,
1–256 select palette entries 0–255, and bit 24 tags 24-bit RGB. A cell is now
32 bytes at the pin. The 16 MiB history ceiling and two-cap eviction model
still use the actual cell size. [ECMA-48](https://ecma-international.org/publications-and-standards/standards/ecma-48/) · [XTerm controls](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) · [xterm.js 6.0.0 input handler](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/InputHandler.ts)

### Decode and resynchronization

- The byte decoder retains incomplete UTF-8 across chunks. It drops stray
  continuations, invalid leads, overlong encodings, surrogates, values above
  U+10FFFF and the UTF-8 BOM. If a non-continuation interrupts a prefix, the
  prefix is discarded and the interrupting byte is processed as fresh input.
  Incomplete suffixes contribute nothing until completed. Invalid input
  emits no U+FFFD, following the drop policy in xterm.js’s byte decoder.
  This slice uses 7-bit VT introducers and ignores decoded C1 controls.
  The grid assembles combining scalars into its four-slot cell cluster.
  [xterm.js 6.0.0 UTF-8 decoder](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/input/TextDecoder.ts#L110-L329)
- CSI and OSC decimal fields saturate at 65,535 before multiplication or
  addition. ESC/CSI stop accumulating beyond 48 bytes after ESC or after the
  32nd CSI field. OSC accepts up to 1,000 bytes between its introducer and
  terminator, including its selector and delimiter. Discarded sequences
  drain to their own final byte or string terminator. The 64th byte after
  ESC for escape/CSI and the 1,024th for OSC are hard caps and are consumed
  before returning to ground. DCS, SOS, PM and APC drain through ST within
  the escape cap. Active escape/CSI supports embedded C0, CAN/SUB and ESC
  restart. Discarded escape/CSI consumes those bytes.
  [DEC transition table used by xterm.js 6.0.0](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/parser/EscapeSequenceParser.ts)
- Cursor targets and edit counts clamp before index arithmetic. Parser
  parameter slots, OSC staging, title and icon are preallocated at
  construction and accessed by index. Grid storage stays indexed and
  preallocated. Cross-module borrows end with each call. Feeding bytes,
  editing and publishing an OSC label allocate no new core storage.

### Reply handoff for 1.3

The parser consumes DA1/DA2/DA3 (`CSI c`, `CSI > c`, `CSI = c`),
DSR status and cursor position (including DEC-private DSR), DECRQM
(`CSI Ps $ p` and `CSI ? Ps $ p`), window reports (`CSI Ps t`), DECRQSS (`DCS $ q`),
XTGETTCAP (`DCS + q`), and OSC palette and dynamic-color queries
(`OSC 4`, `10`, `11`, `12` with a question-mark operand). They are dropped
by the CSI dispatch, unsupported-sequence or string-discard rules. The
manifest’s DSR 6 case asserts the unchanged screen, cursor and empty
Cycle 1.2 reply field. Its future CPR bytes are recorded in the fixture.
The harness emits the empty reply field because the core has no reply
queue yet. [XTerm query definitions](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html)

### Verification and findings

`python3 -B nitty/tests/run.py` passed with compiler and runtime
**3a45b7c4** and the pin-paired **LLVM/LLD 20.1.8** at both **-O0** and
**-O2**. All 12 staged files matched Muse’s archive byte for byte. The
backend was extracted under `.local/llvm20/` from the LLVM project’s Ubuntu
Noble packages, checked against the repository index SHA-256 values, and
selected through `PATH` and `LD_LIBRARY_PATH`. [LLVM package repository](https://apt.llvm.org/)

- Per level, 20 byte replays, 46 grid replays and 115 parser replays passed.
  The width-policy exploratory case passed both of its replays per level.
  Fixtures cover the manifest’s first ten scenarios, every byte boundary of
  two-, three- and four-byte UTF-8, and both terminator and hard-cap resync
  paths. Expected data preceded its implementation checks in `fc1d18b`,
  `4322ca0` and `d520418`. One stale chunk split in the right-margin wide
  edit fixture was replaced with byte-at-a-time replay before comparing its
  expected screen.
- Per level, 10,000 streams passed with seed `0x4e49545459`, comprising
  7,500 random streams and 2,500 mutations of authored byte streams. The
  harness checks parser bounds, grid bounds and wide-cell pairing and
  styles. Zero traps, invariant failures, timeouts or optimization-level
  differences were observed. No compiler faults surfaced.
- Review replays exposed two parser behaviors and supplied failing
  expectations before the fixes. On a one-cell grid, `61 1b 5b 40` (ICH)
  and `61 1b 5b 50` (DCH) used to leave the cell occupied with wrap pending.
  They now clear the cell and pending wrap. Active CSI also used to discard
  embedded controls. `1b 5b 0d 43` now executes CR and continues to CUF,
  `1b 5b 18 58` cancels CSI and prints X, and `1b 5b 1b 5b 48 58` restarts
  CSI, homes the cursor and prints only X. The over-limit CSI case verifies
  that an embedded CR in the discarded tail has no effect.
  [xterm.js character editing](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/InputHandler.ts) · [xterm.js parser transitions](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/parser/EscapeSequenceParser.ts)

### Calibration

| File | Physical lines |
| --- | ---: |
| `src/parser.npk` | 556 |
| `src/grid.npk` | 562 |
| `src/width.npk` (generated) | 518 |
| `tests/replay.npk` | 267 |
| `tests/run.py` | 247 |
| `tests/fuzz_inputs.py` | 32 |
| `tests/golden.json` | 169 |
| `tests/grid_golden.json` | 151 |
| `tests/parser_golden.json` | 471 |
| `tests/generate_width.py` | 82 |
| Total | 3,055 |

The final measured run emitted shared IR in 0.531 s, compiled and linked -O0
in 0.226 s, and optimized, compiled and linked -O2 in 0.645 s. The two-level
build took 1.402 s. Two-level fuzz replay took 12.927 s.
