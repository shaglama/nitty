Add tabs and an equal split to Nitty's two-session window

By Sol (OpenAI), task by Muse Wonder (Meta).

## Layout and geometry

Ctrl+Shift+T opens a second session in the background and displays the tab
strip. Ctrl+Shift+Tab switches sessions. Ctrl+Shift+S toggles between tabs
and a side-by-side split, and Ctrl+Shift+F switches focus while split.
Input follows the active session. The tab strip uses the sessions' current
window labels and is a single row of host chrome above the terminal
viewport. Labels are clipped to the available width, using a prefix of up
to 24 Unicode scalars in the presentation record. Empty labels use “Shell
1” and “Shell 2.” The first shell starts with a bare viewport as before.

The split allocates `floor((columns - 1) / 2)` terminal columns to each
side. The central gutter takes the remaining one or two columns. With
fewer than three columns, both shells are kept in tabs. Split resize fits
both panes before the next submission. Tab resize fits the active pane,
and selection fits the newly active pane before subsequent input. The
survivor gets the full terminal area on exit from a split and keeps a
single tab on exit from tabs. Retirement still waits for both exit and
output completion. The same two shell processes and grids survive
switching layouts.

HELLO negotiates the v1 layout feature bit, which an older peer can leave
clear. The append-only wire additions are operation 16
`PRESENT_LAYOUT`, event 17 `REQUEST_SPLIT`, and the split-only argument
for the existing activation event. One composite submission contains only
the visible pane frames and any tab labels. The host replaces its single
retained frame after acceptance and reuses it for exposure redraws. The
session keeps the one-submission-per-batch rule and waits at least
16,666,667 ns after completion. A drop gets one paced retry in layout
mode. Hidden terminal output updates its own VT state without causing a
frame. An actual hidden tab label change can redraw the strip.

## Storage accounting

| New application layout state | Bytes |
| --- | ---: |
| Two cached label prefixes, 24 × 4 bytes each | 192 |
| Full label lengths, 8 bytes each | 16 |
| Mode, window columns and window rows, 8 bytes each | 24 |
| Second bell owner's handle | 8 |
| Layout capability, dirty and retry flags, existing Connection padding | 0 growth |
| Additional frame allocation | 0 |
| **Added to the shared accounting** | **240** |

The pinned LLVM record layout measures 944 bytes per Session and 120
bytes per Connection, up from 840 and 88. The two inline caches are
charged to layout in the shared accounting. The 37,536-byte 3.1 shared
account therefore becomes 37,776 of 40,960 bytes, leaving 3,184 bytes
outside the existing reserve. The deepest new display-resize dispatch
chain's emitted coroutine records total 3,304 bytes including the
Bridge dispatch, read and wait records, within the 8,192-byte shared
allowance for fixed state, headers and scratch. Per-session grid and
history caps and the 208 KiB aggregate envelope still apply.

A maximum tab request has a 6,464-byte body, including 32 bytes of layout
header, 224 bytes of label slots, and 8 bytes of pane identity beside the
6,200-byte v1 frame. The maximum split body is 5,536 bytes with two 7×8
frames. The maximum request, including its 24-byte prefix, and the
host's 776-byte response allowance fit in the existing Bridge mapping,
ending at offset 7,552 of 16,384. The Linux host's one retained frame bank
grows by 264 bytes and its fixed record grows from 6,464 to 6,728 bytes.
The window record grows by 8 bytes to 132,272. The Linux graphics
allocations are outside the Nitpick application budget as in 3.1.

## Verification

Pin `3a45b7c4`, LLVM/LLD 20.1.8, both `-O0` and `-O2`.

| Gate | Per level |
| --- | --- |
| Layout contracts, recording fake and Linux Cairo image-surface adapter | 6/6 each |
| Cycle 3.1 ownership, same fixtures on both drivers | 7/7 each |
| Cycle 2.1 seam contracts, fake and Linux image-surface adapter | 16/16 each |
| Cycle 2.2 session | 38/38 |
| Cycle 2.5 campaign on final code | 8 mixed sessions, 10 fault runs and two 3,000-round soaks across both drivers |
| Cycle 1 default | 33 byte, 102 grid, 235 parser, reply-ring check, 256 × 120 grid-fuzz steps and 10,000 byte streams, zero findings |
| xterm.js differential oracle | Committed ledger reproduced across both levels, 221 differences with the existing dispositions |
| Terminfo evidence | 224 compiled claims matched, with 7 byte, 34 parser and 9 session replays per level |
| Production poll with injected display events and real PTYs | Two-shell layout, recorded 3.1 ownership, shell smoke, Bash, less and Vim |

Layout fixtures assert split resizing, activation after a hidden tab
missed a resize, hidden output and title changes, close and fallback
order, narrow-window fallback, runtime layout switching with preserved
contents, peak geometry, one forced frame rejection and paced retry.
Each final soak checked 3,752 resizes, 14,283 writes and 3,094 frames.
The 3.1 production ownership probe explicitly exercises the legacy
handshake to preserve its geometry oracle. The new layout production
probe exercises the negotiated path.

The native gate built the C driver and XTest probe. Xvfb could not open
its local listeners in the managed runner, including the approved
retry. The production poll result above uses an image surface and
injected display events. It covers real child processes, shell geometry,
shortcut routing, and tab, divider and pane pixels. X11 events, XTest
injection and the native window's pixels still need host verification.
Use `python3 -B nitty/tests/layout_run.py --driver native --xvfb` on
the review host. The installed TERM remains `xterm`. The earlier clean
Vim keypad-Enter finding under the candidate `TERM=nitty` still applies.

The first Linux adapter replay exposed the new operation missing from
the payload guard. The minimal stimulus was `layout` then `spawn`.
Adding `PRESENT_LAYOUT` to the guard resolves the observed Bridge loss.
The first production image probe exposed two oracle errors. At 8
columns, the right pane starts at pixel 60, so the probe now samples the
first cell at x=61. A shell command echoed into history can reappear in
the top row on widening, so the colour fixture now clears scrollback
before painting its markers. Both corrected probes pass at both levels.
No pinned compiler fault was found.

The archived Cycle 1 grammar resync script stops at `OSC hard` on
`-O0`. Its fixture expects an unterminated OSC to return to ground at
the old hard cap. Cycle 1.7's ruling makes the cap a storage limit and
requires the parser to drain to a terminator. A reduced replay at both
levels confirmed that `ESC ] 0 ;`, 1,021 `x` bytes and `A` leave
the grid blank, while inserting BEL before `A` renders `A`. The
parser, core replay harness and archived resync script match local
main byte for byte.

## Calibration

| File | Final lines |
| --- | ---: |
| `src/session.npk` | 1,258 |
| `fake/driver.c` | 610 |
| `fake/wire.h` | 27 |
| `fake/layout.h` | 84 |
| `fake/check.py` | 206 |
| `real/host.h` | 93 |
| `real/driver.c` | 450 |
| `real/adapter.c` | 348 |
| `real/window.c` | 526 |
| `real/xprobe.c` | 145 |
| `tests/ownership_run.py` | 163 |
| `tests/layout_cases.py` | 197 |
| `tests/layout_run.py` | 194 |
| `fake/README.md` | 154 |
| `real/README.md` | 121 |
