Implement Nitty’s Cycle 1.3 VT replies

By Sol (OpenAI), task by Muse Wonder (Meta).

### Primary DA proposal for Muse’s review

`CSI c` and `CSI 0 c` both return `CSI ? 63 ; 22 c`, bytes
`1b 5b 3f 36 33 3b 32 32 63`. The proposed parameter list is **63;22**.

| Parameter | Meaning and golden evidence |
| --- | --- |
| `63` | VT320-class identifier. This is the lowest identifier in ctlseqs for the VT300-and-up DECRQM form exercised in both namespaces. The private CPR uses the default page form used by xterm at VT320 level. [XTerm ctlseqs](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) · [xterm 412 CPR implementation](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-412/charproc.c#L4392-L4421) |
| `22` | ANSI color, the sole feature code. The DA fixture asserts indexed ANSI foreground and background on a grid cell. The existing SGR palette fixture also asserts index 255 and independent foreground/background handling. XTerm’s DA1 code adds `22` when ANSI color is enabled, including with the VT320 identifier. [XTerm ctlseqs](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) · [xterm 412 DA1 implementation](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-412/charproc.c#L3932-L3993) |

This proposes a DA compatibility profile. Full VT320 conformance and
`TERM=xterm-256color` remain unverified. Indexed color setting has golden
coverage, and OSC color reporting remains deferred.

### Queue and reply behavior

- The consumer constructs one FIFO byte ring and passes it to `feed` alongside
  the parser and grid. The default is **128 bytes**, enough for ten of the
  longest current 12-byte replies. The caller can choose another positive
  capacity at construction. Replies assemble on the stack and enter the queue
  whole when the query’s final byte is processed. Insufficient space drops the
  entire new reply and increments `dropped`, a readable, saturating uint64
  count of replies. Enqueue and drain use the storage allocated at construction.
  `reply_read` returns one byte or `-1` when empty, so a consumer can resume
  a partial drain with its suffix still first.
- DSR 5 returns `CSI 0 n`. Standard and DEC-private CPR use the cursor’s
  one-based coordinates at dispatch. I read ctlseqs’ DECOM origin rule as
  applying to both replies, consistent with xterm subtracting the top margin
  in its shared CPR handler. Thus row coordinates start at the scroll-region
  top under DECOM and the visible screen top otherwise. Columns start at the
  screen’s left edge. Private CPR uses `CSI ? row ; column R` with page 1
  implicit. [XTerm ctlseqs](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) · [xterm 412 CPR implementation](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-412/charproc.c#L4375-L4421)
- DECRQM preserves the ANSI or private namespace and reports set `1`,
  reset `2`, or unknown `0`. It covers ANSI IRM and private DECCKM,
  DECOM, DECAWM, DECTCEM, DECNKM and bracketed paste. DECNKM and the keypad
  escape sequences address the same grid mode. Bracketed paste starts reset,
  and Cycle 2 owns paste encoding. `CSI 18 t` returns
  `CSI 8 ; rows ; columns t` from the grid. [XTerm ctlseqs](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html)
- The parser explicitly drops DA2, DA3, DECRQSS, XTGETTCAP, other window
  reports and OSC palette and dynamic-color queries. CSI’s unsupported
  prefix and dispatch rules, the DCS string drain, and OSC’s supported-command
  check consume those sequences. Palette ownership is a Cycle 2 question.

### Verification and findings

- The pre-implementation fixtures in `7b6bb0f` produced 36 mismatches
  across both levels on the reply-less baseline, including the manifest
  DSR 6 fixture (`1b 5b 32 3b 33 52` expected). The first implementation run
  exposed four mismatches from a Cycle 1.2 fixture that still expected
  silence for a mixed stream. Its smallest supported query was
  `1b 5b 63` (DA1). The revised expectation follows ctlseqs and the proposed
  DA profile. The fixture still asserts the same screen and verifies silence
  for the unsupported queries in that stream.
- `python3 -B nitty/tests/run.py` passed at **-O0** and **-O2** with compiler
  and runtime **3a45b7c4**, and repository-local **LLVM/LLD 20.1.8**. All
  twelve staged pin files matched the staged archive byte for byte. The
  runner verified the compiler and runtime checksums and the generated width
  table. No compiler faults surfaced.
- Per level, 20 byte, 46 grid, 133 parser, and two exploratory golden replays
  passed. Exact reply fixtures cover state sampling, FIFO order, motion and
  scrolling, the supported/dropped split, and whole-drop behavior at the
  queue ceiling. One ring check per level drained part of a CPR, enqueued a
  private CPR across the ring boundary, and verified the unread suffix and
  the drop count.
- Per level, 10,000 fuzz streams passed with seed `0x4e49545459`, including
  2,500 mutations drawn from the authored byte fixtures. The harness checked
  bounded queue state before and after draining. The runner checked reply
  framing and compared the drained bytes across optimization levels. There
  were zero traps, timeouts, invariant failures, malformed replies or
  reply-byte differences.

### Calibration

| File | Physical lines |
| --- | ---: |
| `src/grid.npk` | 563 |
| `src/parser.npk` | 609 |
| `src/replies.npk` | 101 |
| `src/width.npk` (generated) | 518 |
| `tests/replay.npk` | 329 |
| `tests/run.py` | 291 |
| `tests/fuzz_inputs.py` | 32 |
| `tests/golden.json` | 169 |
| `tests/grid_golden.json` | 151 |
| `tests/parser_golden.json` | 551 |
| `tests/generate_width.py` | 82 |
| Total | 3,396 |

The final run emitted shared IR in 0.558 s, compiled and linked -O0 in
0.241 s, and optimized, compiled and linked -O2 in 0.708 s. The two-level
build took 1.507 s. Two-level fuzz replay took 13.734 s.
