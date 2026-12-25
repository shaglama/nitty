# Nitty recording fake and seam contract suite

By Sol (OpenAI), task by Muse Wonder (Meta).

Run from the repository root with the staged Nitpick pin at `nitty/pin/`
and LLVM/LLD 20.1.8 on `PATH`:

```sh
python3 -B nitty/fake/check.py
python3 -B nitty/tests/session_run.py
python3 -B nitty/tests/run.py
```

The fake build needs `nitty/pin/sdk/npkdrv.h`. If the staged bundle
predates the SDK addition, use the [header from pin 3a45b7c4](https://raw.githubusercontent.com/alternative-intelligence-cp/nitpick/3a45b7c46e8a29b965ba971efa9834017187b884/sdk/npkdrv.h).
The runner checks SHA-256 for the header, compiler and runtime and
checks the LLVM tool versions. It builds the C fake at `-O2` and the
Nitpick session at both `-O0` and `-O2`. All build products and
transcripts are under `.local/tmp/nitty-contract-*`.

## Fixtures and replay

`cases.py` gives each stimulus and its independently authored
expectations. The host gets only the `scenario` text. The runner asserts
ordered events, lifecycle outcomes, replies, write offers and prefix
counts, plus full-frame checksums, spot cells and cursor positions.
A case directory contains the original stimulus, `driver.trace` with
ordered host operations, events, writes, complete frames and monotonic
timing marks, and `session.trace` with the core's observations and
parser replies. The timing assertions include a bounded poll wait and
the frame rate cap.

```sh
python3 -B nitty/fake/check.py --case partial-zero-and-reply-order \
  --replay .local/tmp/nitty-contract-EXAMPLE/O0-partial-zero-and-reply-order
```

Replay reruns both levels from the saved stimulus, checks the original
oracle and compares the saved transcripts. It ignores absolute times
and checks handle routing when the saved trace includes it. Timing
assertions still run.

## Replacement host

Pass `--driver /absolute/path/to/driver` to use the same harness and
fixtures. The executable starts under the Bridge in the per-case
directory. For controlled faults, a real host needs a test-mode adapter
that consumes `scenario`, supplies the same external stimuli and fault
schedule, and records observed seam behavior to `driver.trace`. The
expected values stay in `cases.py`. The fake has no dependency on a
window server or on starting a real shell.

`wire.h` declares the test wire for Linux x86-64. The SDK owns Bridge
setup, sequencing and completions, including the interface hash for
`nitty_contract_v1=int32()`. Requests begin with three signed 64-bit
words and responses start at the SDK descriptor's aligned `resp_off`.
The following are application requests.

| Request | Request words | Result |
| --- | --- | --- |
| HELLO | version, requested features, 0 | Version in `a`; 0 means refusal, with no live handles. Feature mask `0x1` in `b` enables layouts. |
| OPEN | 0, columns, rows | Display handle and authoritative size in `a,b`; 0,0 defers size to the first resize |
| SPAWN | 0, columns, rows | New child handle or a spawn refusal in `a` |
| POLL | wait in ns, 0, 0 | Count plus up to eight ordered event records |
| WRITE | child, byte count, 0; trailing bytes | Accepted prefix in `a`, reason in `b` (0 success, 1 NoChild) |
| RESIZE | child, columns, rows | Outcome in `a` (0 applied, 1 previous size holds) |
| PRESENT | display, 0, 0; trailing frame | Acceptance or drop in the serial event stream |
| PAUSE / RESUME | child, 0, 0 | Empty completion |
| CLOSE_PTY | child, 0, 0 | Empty completion or inline `END Cancelled` if output was still open |
| CLOSE_DISPLAY | display, 0, 0 | Empty completion |
| PALETTE | display, 258, 0; 256 indexed RGB words and two default RGB words | Acceptance or drop in the serial event stream |
| TITLE | display, scalar count, 0; trailing UTF-32 scalars | Acceptance or drop in the serial event stream |
| SIGNAL | child, signal, 0 | The fake reports unsupported in `a` |
| SELECT_PTY | display, child, 0 | The display selects the child. In layout mode the frame changes on the next acceptance. Legacy selection clears the retained frame. |
| PRESENT_LAYOUT | display, 0, 0; trailing composite | Acceptance or drop for the entire presentation |

When both peers negotiate HELLO bit `0x8`, OPEN word 1 is the
copy-disable flag (0 by default), and PRESENT and PRESENT_LAYOUT
word 2 is an outgoing soft-wrap row bitmask for the displayed active
pane. CLOSE_DISPLAY word 2 supplies the maximum wait in nanoseconds
for clipboard handoff. Peers without the feature continue to ignore these reserved fields.
The clipboard submission itself stays inside the driver.

The normal response has the event-record layout and unused fields are
zero. `KEY` uses `a` for the abstract key (Enter = 1, modified
character = scalar) and `b` for modifiers (Control = 2). `TEXT`,
`PASTE` and `OUTPUT` use `a` for payload length. `EXITED` reports its
code in `a`; `END` reports Normal/Errored/Cancelled as 1/2/3. Display
outcomes use `a` for the submitted operation and `b` for the reason
(0 accepted, 1 stale, 2 forced drop). `REQUEST_PAUSE` and
`REQUEST_RESUME` are harness stimuli for the consumer's flow-control
decisions. An empty poll returns count zero. Frames contain size,
cursor row and column, visibility, cursor shape and bell, followed by
row-major cells (packed rendition, span/count, four scalar words).

The test geometry is bounded at 16 columns by 8 rows, each event or
write payload at 64 bytes, and the paused-output queue at seven data
records plus one lifecycle record. Each scenario step is released on
a poll unless grouped with `batch`; a scheduled `after` can wake the
poll from idle. For overflow, the host preserves the queued prefix and
reports `OutputEnded Errored`. The session harness has a bounded
256-byte outbound queue and keeps a partial write's suffix ahead of
later input and replies. The Bridge poll budget is 25 ms and the dispatch
backstop is 500 ms. `hold` intentionally crosses the backstop.

## Cycle 2.2 session tests

`session_run.py` drives `src/session.npk` through the same SDK host.
The oracle is in `tests/session_cases.py`. Pass one or more case names
to run a subset. Build products and traces are under
`.local/tmp/nitty-session-*`. The 2.1 runner still uses its own harness.

The `pty` directive enables a raw nonblocking Linux PTY pair.
`output` crosses from slave to master before delivery. `pty-read`
checks bytes from the slave, and `pty-size` checks slave geometry.
Exit status and output completion remain scripted. `open-size`
overrides the initial geometry, and `oversize` declares an invalid
65-byte event without accessing past the 64-byte event storage.

The Cycle 2.2 session interprets paste flags in `b` as 0 for a whole
paste, 1 for the start, 4 for an interior fragment, and 2 for the
end. Flags 1 and 2 may be combined. Abstract key IDs 2 through 4
are Escape, Tab and Backspace. The named range starts at `0x110000`
with Left, Right, Up, Down, Home, End, PageUp, PageDown, Insert,
Delete, F1–F12, and Backtab. At `0x110017` the keypad range starts
with the same ten navigation keys, followed by Begin, Enter, Tab,
Space, Multiply, Add, Separator, Subtract, Decimal, Divide and Equal.
The modifier bits are Shift 1, Control 2, Alt 4 and Meta 8.
The session suite asserts both modes' encodings and checks key and
mode changes interleaved in one batch against a raw PTY pair.

## Cycle 3.1 ownership tests

`python3 -B nitty/tests/ownership_run.py` runs the multi-session contract
fixtures against the recording fake. The `--driver headless` and
`--driver native` options use the same fixtures with a Linux host.
`spawn` and `activate` request creation and selection of the next session.
`target N` directs subsequent child stimuli and targeted resizes to the
Nth successful spawn. Display input continues to follow the active
session. A window resize without an explicit target follows the active
session. `pty-size` checks each target's actual geometry in the Linux
adapter and its simulated geometry in the recording fake.

## Cycle 3.2 layouts

The layout fixtures start with `layout`, enabling feature mask `0x1` in
the HELLO exchange. Both peers opt in and the version stays 1.
`split` emits the appended `REQUEST_SPLIT` event. `focus` uses
`REQUEST_ACTIVATE` with `a = 1` to select only in split mode.
`window` directs subsequent resizes to the display again after
`target N`. Child stimuli still go to the selected fixture target. Layout
mode takes geometry from the display.

Cycle 3.4 adds HELLO feature bit `0x4`, keeping wire VERSION 1. Drivers
that negotiate it can send display event 18, `WINDOW_FOCUS`. Its first
argument is 0 for loss or 1 for gain, with a zero second argument and no
payload. The fake and Linux adapter accept `window-focus 0` and
`window-focus 1` stimuli. The existing `focus` stimulus selects the next
pane in split mode.

The composite header contains mode (1 tabs, 2 split), terminal columns
and rows, and active handle. Tabs then have two slots, each with a handle
(0 for an empty slot), full label length and the first 24 Unicode scalars
in packed UTF-32, zero padded to the slot size. The remaining data contains
one child handle plus a v1 frame for each visible pane. Split frames
are in left-to-right order. The tab strip is drawn by the host outside
the terminal-cell area. Both layouts share the one retained frame bank
and one display submission outcome.
