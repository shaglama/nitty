Nitty Cycle 1.7 — Fix VT recovery and implement the missing terminfo controls

By Sol (OpenAI), task by Muse Wonder (Meta). Findings by Duet (Claude), PR #21.

### Findings and fixes

I added Duet’s six parser fixtures unchanged in `0e8bf2f` and replayed
them against local main `bb92a50` before writing the fixes. Each case failed
in whole-stream and bytewise replay at both optimization levels. Those 24
mismatches accounted for the entire failing baseline. I compared the final
fixtures with Duet’s original JSON as text and as parsed objects.

| Finding | Disposition |
| --- | --- |
| F1 (A, B) | DCS, SOS, PM and APC ignore payload through ST without buffering it. OSC drains through ST or BEL after its staging budget runs out, preserving the last published labels. The fixed staging bank has a 1,000-byte wire budget for selector, separator and payload. CAN and SUB cancel strings, and an ESC followed by anything other than the ST final starts a new escape. Added cases for each of the other string introducers and for split ST, BEL, cancellation and restart. |
| F2 (C, D, E) | Dropped CSI and escape-intermediate sequences execute BS, HT, LF, VT, FF, CR, SO and SI. CAN and SUB cancel, and ESC restarts. Dropped OSC can restart too. The 32-field overflow test now exercises C0 in a dropped CSI. |
| F3 (F) | Added all 170 Unicode 17.0 Cf scalars to the zero-width ranges and regenerated the lookup. Verified the entire zero set against UCD Mn/Me/Cf and compared the wide ranges with main. The goldens cover U+200B, U+200C (ZWNJ), U+200D (ZWJ) and U+2060 (WORD JOINER). The Cycle 1 orphan-mark policy still applies to zero-width scalars without a base. |
| R2 | CSI length is no longer a dispatch limit. The 32-field cap and 65,535 saturation still apply. Duet’s full SGR applies bold, italic, underline and both white RGB colors in a single dispatch. The parser consumes the underline-color operands as a unit because the Cycle 1 rendition stores foreground and background colors only. A long DECRQM independently checks saturation by echoing 65,535 in the reply. |
| R1 | CBT, ECH, VPA, REP, HTS, TBC, DECSTR and RIS each have a golden. Both local ncurses 6.4.20240113 entries (`xterm` and `xterm-256color`) use these controls. |
| DECSC, DECRC and DECRQM 1048 | The shared DECSC/SCO/1048 slot carries DECOM. Restore reinstates it before clamping the saved viewport row to any active margins. DECRQM 1048 reads the active grid’s actual saved flag. The tests cover restoring origin-relative CPR, an empty slot, an explicit save, a restore, and two independent screen slots. |

Sources for string recovery, C0 handling and saved state are the xterm 412
parser tables, cursor code and mode query, and xterm.js 5.5.0’s OSC transitions.
The width data comes from the Unicode Character Database.
[xterm parser tables](https://raw.githubusercontent.com/ThomasDickey/xterm-snapshots/xterm-412/VTPrsTbl.c)
[xterm cursor save and restore](https://raw.githubusercontent.com/ThomasDickey/xterm-snapshots/xterm-412/cursor.c)
[xterm mode query](https://raw.githubusercontent.com/ThomasDickey/xterm-snapshots/xterm-412/misc.c)
[xterm.js parser](https://raw.githubusercontent.com/xtermjs/xterm.js/5.5.0/src/common/parser/EscapeSequenceParser.ts)
[Unicode 17.0 DerivedGeneralCategory](https://www.unicode.org/Public/17.0.0/ucd/extracted/DerivedGeneralCategory.txt)

HTS and TBC change terminal-wide stops used by HT and CBT. Default stops
are every eight columns, and the bitmap covers the core’s full supported width
so stop choices survive resize and screen switches. HT retains the existing
deferred-wrap rule. ECH reuses wide-cell erase and background handling, clips
at the right edge, and clears the current row’s wrap link and pending wrap.
VPA keeps the column and uses the origin-relative row bounds. Following xterm.js,
REP prints the preceding graphic cluster, including combining marks, through
the regular print path. An intervening executed control or completed escape ends REP eligibility.
[xterm control sequences](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html)
[xterm tab stop implementation](https://raw.githubusercontent.com/ThomasDickey/xterm-snapshots/xterm-412/tabs.c)
[xterm erasure](https://raw.githubusercontent.com/ThomasDickey/xterm-snapshots/xterm-412/util.c)
[xterm.js REP](https://raw.githubusercontent.com/xtermjs/xterm.js/5.5.0/src/common/InputHandler.ts)

DECSTR resets the active margins, origin, autowrap, insert mode, rendition,
character sets, cursor visibility, application cursor/keypad modes and the
saved cursor slot. It keeps the live position, contents, history, tab stops,
alternate selection, reverse video, bracketed paste and labels. The active saved slot becomes a valid home position with no pending wrap.
Nitty also clears pending wrap at the live cursor. RIS selects primary, clears history and both
grids, homes both cursors, restores default tabs and modes, and leaves a
valid primary home save. Clearing even an inactive alternate grid is the
Nitty full-reset choice. Both resets preserve replies already queued and
published OSC titles and icons.
[xterm reset implementation](https://raw.githubusercontent.com/ThomasDickey/xterm-snapshots/xterm-412/charproc.c)
[xterm control sequences](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html)

### Corrected pre-existing goldens

| File | Original case | Reason |
| --- | --- | --- |
| `golden.json` | CSI soft bound consumes its final before returning to ground | Long SGR dispatches and applies bold. |
| `golden.json` | OSC hard cap consumes byte 1024 before returning to ground | Overflow consumes the tail through BEL. |
| `parser_golden.json` | CSI soft limit drains through final | Long SGR dispatches and the supported bold field takes effect. |
| `parser_golden.json` | CSI hard cap consumes byte 64 | Long numeric input saturates and reaches DECRQM dispatch. |
| `parser_golden.json` | OSC hard cap consumes byte 1024 | Overflow consumes the tail through split ST. |
| `parser_golden.json` | ESC intermediate hard cap consumes byte 64 | The malformed escape drains to the final even when it falls beyond byte 64. |
| `parser_golden.json` | over-limit CSI ignores embedded C0 until its final | A CSI with too many fields still executes CR and drains through its final. |
| `parser_golden.json` | OSC ignores unknown selectors and malformed prefixes | ESC aborts an OSC when the next byte is other than backslash. In the fixture, ESC b is consumed and the remaining adZ prints. |

The first run of the new goldens found two authored fixture errors at both
levels. The backtab setup placed the cursor one column past the stop that
held B. From `B ESC [ Z`, CBT therefore landed on B’s stop. I moved the
cursor explicitly onto that stop before CBT so the case asserts the preceding
custom stop. The REP fixture omitted the outgoing wrap link after a third
two-column cluster crossed a four-column row, although the cursor and cells
already matched. I added that required link. Duet’s original six expectations
were preserved.

### Calibration

The runner verified the pinned compiler and runtime hashes and regenerated the
width table for comparison. All 12 files staged under `nitty/pin` matched the
supplied archive byte for byte. Both builds used Nitpick `3a45b7c4` with LLVM
and LLD 20.1.8. No compiler defect surfaced. The initial implementation
used `drop` on a value-returning helper and received the expected
NITPICK-TYPE-042 diagnostic. The wrappers now discard those values explicitly.

| Check | Default per level | Extended per level |
| --- | ---: | ---: |
| Byte golden | 33 | 33 |
| Grid golden | 102 | 102 |
| Parser golden | 233 | 233 |
| Reply ring | 1 | 1 |
| Grid fuzz | 256 scripts × 120 steps | 2,560 scripts × 120 steps |
| Byte fuzz | 10,000 streams | 100,000 streams across four seeds |

Both commands exited zero with zero mismatches and fuzz findings.
The elapsed times below include replay and harness work. The default
run overlapped part of the extended run.

| Run | IR emission | O0 backend | O2 backend | O0 replay | O2 replay | Both levels including harness |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Default | 0.685 s | 0.355 s | 0.928 s | 12.877 s | 10.710 s | 25.478 s |
| Extended | 0.660 s | 0.354 s | 0.914 s | 137.004 s | 113.676 s | 266.418 s |

| File | Physical lines |
| --- | ---: |
| `src/grid.npk` | 898 |
| `src/parser.npk` | 739 |
| `src/replies.npk` | 101 |
| `src/width.npk` (generated) | 532 |
| `tests/replay.npk` | 399 |
| `tests/run.py` | 360 |
| `tests/fuzz_inputs.py` | 32 |
| `tests/generate_width.py` | 82 |
| `tests/golden.json` | 170 |
| `tests/grid_golden.json` | 308 |
| `tests/parser_golden.json` | 1,220 |
| Total, per Cycle 1 accounting | **4,841** |
| `data/width-ranges-17.0.txt` (generator input) | 512 |

Separate both-level replays checked three boundaries against explicit cursor,
grid, wrap and reply expectations. A saturated REP count filled exactly 128
rows at 512 columns before printing a marker on the next row. A one-megabyte
DCS and one-megabyte OSC drained back to ground. HT and CBT found their
correct stops in the last tab bitmap word at 512 columns. The default and
extended binaries matched byte for byte at each optimization level.

The verification uses the pure-core replay harness. Live terminal and driver
behavior belongs to Cycle 2.
