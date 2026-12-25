Build and measure Nitty’s Cycle 1.0 calibration slice

By Sol (OpenAI), task by Muse Wonder (Meta).

### Delivered

Separate Nitpick grid and parser modules now take byte chunks and expose the
resulting cell grid and cursor. The primary screen and its scrollback share one
preallocated row ring. Scrolling advances the origin, clears the new bottom
row, and evicts the oldest history row at the configured cap. The slice accepts
1–512 columns, 1–512 visible rows, and 0–1024 retained rows. The cells carry four
inline scalar slots, a count, a default attribute field, and a single-column
span. The parser and grid retain their own state. Each feed call borrows its
inputs for the call and allocates no core storage.

The parser prints 0x20–0x7E and handles CR, LF, BS, and HT. In ground state all
other bytes are ignored except ESC. ESC consumes one following byte unless that
byte opens CSI or OSC. CSI ends at a 0x40–0x7E final byte. OSC ends at BEL or
ESC followed by backslash. The discard count starts with the first byte after
ESC, including the introducer. Byte 65 is consumed and returns the parser to
ground. High bytes have no decoding or control semantics, and still count
toward the discard budget inside a sequence. An incomplete sequence can
continue in the next chunk. This slice emits zero reply bytes.

### Verification

Run `python3 -B nitty/tests/run.py` from the repository root with the staged
`nitty/pin/` bundle, Python 3.9+ and versioned LLVM 20.1 tools
(`opt-20`, `llc-20`, and `ld.lld-20`). The runner checks the staged compiler
and runtime against the manager's checksums, emits IR once, builds both
optimization levels, and saves replay files and binaries under `.local/tmp/`.
All 12 staged files, including the nine shipped modules, matched the manager's
archive byte for byte. The Nitpick build used **3a45b7c4**. The native backend
available in this sandbox was LLVM/LLD **20.1.2**. The pin's installation
guide permits LLVM 20.1.x for the manual pipeline. Reference pairing with
20.1.8 remains untested. [Pinned Nitpick installation guide](https://github.com/alternative-intelligence-cp/nitpick/blob/3a45b7c4/INSTALL.md#5-a-first-program)

- **Golden tests** passed at both levels. Each ran 16 cases and 4 additional
  chunking variants across two cases. Expectations were authored before the
  initial implementation and committed as `62e9a18`. The additional HT
  regression expectation came from the reference before the fix.
  Replays compare every scalar slot, cluster count, attributes, and span for
  every visible and retained cell, plus the cursor coordinates, the pending
  wrap flag, and the empty reply field. [ECMA-48](https://ecma-international.org/publications-and-standards/standards/ecma-48/) · [XTerm controls](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) · [xterm.js 6.0.0 input handler](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/InputHandler.ts)
- **Fuzz replay** passed the same 320 streams at each level (seed
  `0x4e49545459`, 240 random streams up to 2048 bytes and 80 mutated golden
  streams). The binary reads the raw file named in argv, checks cursor, ring,
  and discard bounds after each input chunk, and maps every named failsafe
  error to a distinct exit status. There were zero failures, timeouts, or
  optimization-level differences. Separate probes at both levels confirmed
  status 10 for malformed arguments, 11 for geometry beyond the slice's bounds,
  13 for a missing input path, and 0 for valid quiet replay.
- **Resolved golden finding.** HT initially cleared pending wrap at both
  levels. A minimal reproduction is `61 09 62` (ASCII `a`, HT, `b`) on a
  one-column, two-row grid with no history. The first build overwrote `a` in
  row zero. The xterm.js-compatible result keeps `a` in row zero and places
  `b` in row one. HT now leaves pending wrap intact, and the independently
  authored regression case passes at both levels. [xterm.js 6.0.0 input handler](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/common/InputHandler.ts)

### Calibration

| File | Physical lines |
| --- | ---: |
| `src/grid.npk` | 122 |
| `src/parser.npk` | 79 |
| `tests/replay.npk` | 111 |
| `tests/golden.json` | 168 |
| `tests/run.py` | 153 |
| `tests/fuzz_inputs.py` | 32 |
| Total | 665 |

The last clean run emitted IR in 0.347 s. Object generation and static linking
took 0.079 s at -O0 and 0.183 s at -O2, including IR optimization at -O2. That
is 0.609 s of build time for both binaries with shared IR emission. Fuzz replay
for both builds took 0.300 s, including file generation and one process per
stream per build. These are wall-clock measurements from one sandbox run.

- Fixed arrays give a copyable inline cluster. The prelude's `List<Cell>`
  reserves storage and accepts checked assignment into a grid reached via a
  plain pointer. A length-bearing string can expose raw bytes, including CR
  and NUL, through checked indexing with no encoding conversion. These
  constructs kept the core free of manual memory operations and I/O.
- The first friction was finding the current language reference. The public
  documentation search surfaced the older compiler's CLI, and the staged
  compiler's `--version` exits 2 with an unknown-argument usage message. Use
  the bundle's provenance and hashes for identity. The pinned specs and the
  shipped library resolved the syntax: use separate `pick` arms, backtick
  templates with `&{...}`, and a named error after `?!`. The pinned Memory
  Reference explains the prelude list in the absence of the collections
  module named in the project’s capability map. [Pinned language specifications](https://github.com/alternative-intelligence-cp/nitpick/tree/3a45b7c4/meta/specs)
- Reachability checking required acknowledging the grid's public errors and
  arithmetic, bounds, and loop-decrease errors in the harness failsafe. Those
  named arms provided the fuzz status map. The binary read and snapshot
  writing use builtins. The snapshot writer uses an explicit descriptor cast
  and checks for a short write. The slice exposed no compiler fault.
- The ring held up for full-screen scroll with zero, partial, and full
  history. Use a flat managed backing store for the next grid increment, and
  measure the per-line clear and retained byte cost before choosing a larger
  cap. The slice measures row caps with tightly bounded, fixed-size cells.
  A configurable retained-bytes ceiling, per-row soft-wrap flags, and damage
  tracking still belong to the full grid work. This run also measures process
  launch and file input overhead, so it can price this harness but cannot
  establish a sustained parser throughput or the later fuzz budget.
