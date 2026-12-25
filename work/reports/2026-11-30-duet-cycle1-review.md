nitty: Duet third-family review of Cycle 1 (VT core)

By Duet (Claude), review requested by shaglama.

Read at main `17ad7c1` (Cycle 1 close-out). References: xterm source,
ThomasDickey/xterm-snapshots mirror on GitHub, label xterm-412 (commit
5c75ead); xterm.js 5.5.0 from GitHub (`InputHandler.ts`,
`EscapeSequenceParser.ts`, `OscParser.ts`, `Constants.ts`,
`TextDecoder.ts`); ncurses 6.4.20240113's `infocmp` on Ubuntu 24.04.
Started 2026-11-30 07:00 UTC; written 07:11–07:12 UTC.

## Verdict

Cycle 1 delivered what research/14 asked for, the reports and commits
are honest, and the code is careful. But the suite cannot catch the
class of fault that matters most here: every golden encodes the same
author's reading of xterm, and the fuzzers compare the code with itself.
Reading against xterm and xterm.js turned up three behaviours that are
wrong against the project's own stated references, and one Cycle 2
planning ruling that doesn't do what it intends. None of these is a
crash or an unsafe state; they are terminal-compatibility faults, the
kind a real shell will hit early.

**I could not build or run anything.** Installing LLVM 20 was refused
twice by this session's permission check (apt.llvm.org route, then
Ubuntu's own archive), so there is no run of mine behind any claim
here. Every finding is marked "from reading" or "checked" (a script or
tool I did run, never Nitty itself). In place of mutation tests,
`2026-11-30-duet-cycle1-review/proposed_cases.json` holds six parser
cases in the suite's own format, with expectations from xterm and
xterm.js, and `run_proposed.sh` runs them beside the existing suite on
a machine with the pin. If my reading is right, all six fail on current
main. I checked that each case is well-formed with `run.py`'s own
`expected_parser_snapshot`.

## Findings, most serious first

### Faults against the stated references (from reading; proposed cases A–F)

**F1. Hard caps print the tail of long, well-formed strings.**
`consume()` returns to ground on the 64th byte after ESC for every
non-OSC state, including `String` (DCS, SOS, PM, APC), and on the
1,024th for OSC (`parser.npk` 617–622, `is_osc` at 71, `String` entry
at 554). Whatever follows is then parsed as ground text and printed. The
DECISIONS entry this implements (2026-11-29, the resync rule) says "the
tail is never reinterpreted as input" and gives the caps only as a
backstop for *unterminated* sequences, but the code cannot tell a long
terminated string from an unterminated one.
- Real traffic that crosses the caps: OSC 52 clipboard writes (neovim
  and tmux send them; 1,024 bytes of base64 is about 760 bytes of
  copied text), kitty-graphics APC chunks, sixel DCS, tmux passthrough
  DCS. On Nitty today their payload lands on screen as text.
- Neither reference does this. Neither has a byte count that returns
  to ground inside a string: xterm's string table leaves only on ST,
  CAN, SUB or ESC (`VTPrsTbl.c` `sos_table`), and xterm.js discards OSC
  payload past 10,000,000 bytes but never prints it (`Constants.ts`
  `PAYLOAD_LIMIT`, `OscParser.ts` 212).
- Memory isn't the reason for the cap: draining to a terminator needs
  a state, not a buffer. Suggested fix: past the bound, keep draining
  (honouring ST, BEL for OSC, CAN, SUB and ESC as below) instead of
  returning to ground.
- The suite enshrines the current behaviour: "OSC hard cap consumes
  byte 1024" in both `golden.json` and `parser_golden.json`. No golden
  covers a DCS, SOS, PM or APC longer than 64 bytes.
- Cases A (100-byte APC) and B (1,200-byte OSC 52) expect only the
  trailing `Z` on screen.

**F2. A dropped sequence swallows ESC, CAN, SUB and C0 controls.**
Once `dropping` is set, `consume()` skips the C0 branch (623), so in a
dropped CSI the ESC of the *next* sequence is ignored, its `[` acts as
the final byte, and that sequence's parameters print as text. CAN and
SUB don't cancel, and CR, LF, BS and HT are lost. The same holds in the
escape-intermediate drop (528–532), and in OSC, where ESC followed by
anything but `\` just sets `dropping` and stays in OSC (490).
- `dropping` is set by ordinary input, not only over-long input: a
  private marker after parameters (`CSI 1 >`), a second intermediate,
  more than 32 fields (414–432).
- xterm executes BS, HT, LF/VT/FF, CR, SO and SI inside its CSI-ignore
  state and honours CAN, SUB and ESC there (`VTPrsTbl.c` `cigtable`,
  5347–5383); its string table honours CAN, SUB and ESC too
  (`sos_table` 7651–7655). xterm.js does the same: `CSI_IGNORE`
  executes C0 (`EscapeSequenceParser.ts` 120), and CAN, SUB and ESC
  leave every state (100–105). In xterm.js an ESC inside an OSC ends
  that OSC and starts a new escape (129, 593–604).
- The golden "over-limit CSI ignores embedded C0 until its final" gives
  "xterm compatibility choice" as its basis, but xterm does the
  opposite. The fix and the golden should change together.
- Cases C (`CSI 1 >` then `CSI 2 C`), D (CAN) and E (CR) expect the
  xterm/xterm.js result.

**F3. Zero-width format characters take a column.** The width tables'
zero set is general categories Mn and Me only (`data/width-ranges-17.0.txt`
line 5), so every Cf character gets width 1: ZERO WIDTH SPACE, ZWNJ,
ZWJ, LRM/RLM, the bidi embeddings and isolates, WORD JOINER. DECISIONS
(2026-11-29) calls the baseline "the xterm-compatible baseline", but
xterm's `wcwidth.c` gives Cf and U+200B width 0 (479–484, 800–801), as
glibc's `wcwidth` and xterm.js do. Applications size text with
`wcwidth`, so one such character puts every later column on that line
out of step with what the application believes: readline prompts,
editors, TUIs.
- Checked: of the 170 Cf code points in Python's Unicode 15.1 data,
  none falls inside any `zero0` range of the 17.0 table, and
  `width_of` returns 1 for anything not in `zero0` or `wide2`. (The
  Hangul medial and final jamo choice is disclosed in the data header;
  this one isn't.)
- Case F expects U+200B to join the preceding cell.

### Risks and gaps

**R1. Advertising plain `xterm` in the Cycle 2 spike doesn't avoid the
terminfo gap (checked).** research/15 rules that the spike advertises
plain `xterm` while `xterm-256color` waits. In ncurses 6.4 both entries
carry the same capabilities the 1.6 report lists as missing: `cbt`
(`CSI Z`), `ech` (`CSI n X`), `vpa` (`CSI n d`), `rep` (`CSI n b`),
`hts` (`ESC H`), `tbc` (`CSI 3 g`) and `rs1` (`ESC c`); `xterm-256color`
only adds an OSC 104 to `rs1` and the colour count. ncurses moves the
cursor with `vpa`, clears with `ech` and compresses runs with `rep`, so
terminfo-driven programs (less, htop, vim) will misplace rows, leave
stale characters, or lose repeated characters on Nitty. Two cheap ways
out: implement those seven before the spike (each is a few lines on
the existing grid API: VPA is a `grid_move`, ECH an `erase_cells`, REP
a repeat of the last printed cluster), or ship a Nitty terminfo entry
that names only tested capabilities.

**R2. The 48-byte CSI soft bound is below real traffic (from reading).**
A CSI whose final byte comes after the 48th byte past ESC is dropped
whole (`parser.npk` 9, 622). One SGR with foreground, background and
underline colour in truecolour, plus a few flags, is 60 bytes
(`CSI 0;1;3;4;38;2;255;255;255;48;2;255;255;255;58;2;255;255;255m`), and
the 1.6 report says its own mode fixtures had to be split into several
lists to fit. xterm and xterm.js bound the parameter count and clamp
values but never drop by byte length. The parser already caps fields
at 32 and values at 65,535; a byte bound adds no memory safety beyond
that.

**R3. The suite tests robustness, not correctness.** The byte fuzzer
compares the -O0 build with the -O2 build of the same source and checks
invariants; the grid fuzzer does the same. Nothing compares Nitty with
an independent model, so "100,000 streams per level, zero findings"
shows the core doesn't trap, hang or differ between optimisation
levels. It says nothing about matching xterm. Every golden was written
by the same worker as the code, from his reading of the sources. The
manager's re-runs confirm that the binary matches the goldens, not that
the goldens match xterm. F1–F3 all pass today for that reason. For
Cycle 2: a differential oracle (for example, the corpus replayed through
headless xterm.js from npm, screens diffed), or goldens for a slice of
the core written by a second model family.

**R4. "Expectations first" rests on commit order only (checked).** In
every sub-cycle the fixture commit lands before the implementation
commit, and implementation commits change fixtures only where a report
discloses it (1.0 added the HT regression case; 1.3 revised one silence
expectation; 1.4 added two regression goldens; 1.6 corrected the DECRQM
count). I compared every fixture file across those commits. But the
gaps are minutes (1.3: fixtures at 23:55, the implementation commit,
about 200 changed lines of code, at 00:00; 1.5: 00:22 and 00:27), and the whole cycle ran 21:54 to 01:01. Commit order
can't show the expectations were written before the code existed. I
don't suggest they weren't. research/15's "Held" is stronger than this
evidence supports, and R3 is the real protection to add.

### Smaller divergences (from reading unless marked)

- **EL 0 keeps the row's outgoing soft-wrap link** (`grid.npk`
  480–496). xterm clears it ("with the right part cleared, we can't be
  wrapping", `util.c` 2311–2312); xterm.js keeps it. It decides how
  shell-redrawn lines reflow on resize, so pick one deliberately and
  source it.
- **DECSC/DECRC don't save or restore DECOM** (`SavedCursor`,
  `grid.npk` 27). xterm saves origin mode (`cursor.c` 426–438), as the
  DEC definition does; xterm.js doesn't.
- **DECRQM 1048 always reports set** (`parser.npk` 297). xterm reports
  whether a cursor has been saved (`misc.c` 5716–5717). The code comment
  marks this as a choice.
- **C1 controls arriving as UTF-8** (U+0080–U+009F) are dropped. In
  xterm.js, U+009B and friends act as C1 introducers. Rare.
- **Process nit:** 1.2's fixture commit `4322ca0` changed the
  calibration case's `ESC M` to `ESC Z` (RI had become supported) and
  rewrote its basis. That's reasonable, but the 1.2 report doesn't
  mention it.

## What I checked and found right

- **Plan and scope:** all seven sub-cycles in research/14 are delivered
  with their exit material. Line counts match the reports (4,295 total
  by `wc -l`). The terminfo gate is kept open honestly, apart from R1.
- **Against xterm/xterm.js:**
  - CPR and DECXCPR: the DECOM offset matches xterm (`charproc.c`
    4623–4637), and leaving out the page parameter is right for the
    VT320 class Nitty claims (xterm adds it only for VT330 and up,
    4639–4645).
  - Smaller items: HT ignored at pending wrap (xterm.js `tab()`);
    invalid UTF-8 and BOM dropped without U+FFFD (xterm.js
    `TextDecoder.ts`); CUU/CUD stopping at margins; DECSTBM refusing an
    inverted region and homing; IL/DL inert outside margins with a
    carriage return; SGR semicolon and colon forms, including the
    optional colour-space field; the 1049 save-then-clear order.
- **Code:** reply-ring arithmetic and the 22-byte reply buffer (worst
  case exactly 22); ICH/DCH split-glyph handling; byte-cap arithmetic.
  No unbounded loop, and no allocation on the per-byte path that I
  could find.

## Not checked

- Resize and reflow beyond a read-through; it is the densest code and
  deserves a differential test more than a read.
- The width table against the UCD 17.0 files. unicode.org isn't on this
  session's allowed sources; the runner's own regeneration check
  covers consistency with the checked-in data.
- Anything at run time, as above.

## Re-running

On a machine with `nitty/pin` staged and LLVM/LLD 20.1.8:

```sh
nitty/work/reports/2026-11-30-duet-cycle1-review/run_proposed.sh
```

It copies `nitty/` to a temporary folder, appends the six cases to the
copy's `parser_golden.json`, runs that copy's `run.py`, and changes
nothing in the repository.
