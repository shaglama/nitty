Add the Cycle 2.3 Linux display and PTY host

By Sol (OpenAI), task by Muse Wonder (Meta).

No new compiler fault observed at the pin.

## Delivery

One SDK host owns the X11 window and Linux PTY. The session, core,
recording fake, contract oracles and goldens are byte-identical to the
base. Xlib gives the host a window and a pollable connection. Cairo
renders cell backgrounds and clips each glyph cluster to its span.
Pango handles shaping and font fallback within the cell. The host
retains the last accepted frame and applies palette, title, cursor
and bell updates. Window exposure repaints the retained image and
emits Redraw. XIM supplies committed UTF-8, and the selection receiver
handles UTF8_STRING and bounded INCR transfers. [Xlib specification](https://www.x.org/releases/X11R7.6/doc/libX11/specs/libX11/libX11.html) · [ICCCM selections](https://www.x.org/releases/current/doc/xorg-docs/icccm/icccm.pdf)

The UNIX 98 PTY is nonblocking on the master. A close-on-exec
status pipe confirms that the requested program started after
installing terminal dimensions, the controlling terminal, and all
three standard streams. The launch wrapper supplies argv,
environment overrides and a working directory because the pinned
Bridge starts the host with an empty environment. The host polls
X11, the master, and the child's pidfd under one deadline. A PTY
read and reaping the child produce separate events. Pause leaves
undelivered production output in kernel buffers. Close shuts the
master, discards undelivered output, and reaps the launched child.
The launch sets `TERM=xterm`, clears `COLORTERM`, and preserves
the core's DA `63;22`. [Linux PTY interface](https://man7.org/linux/man-pages/man7/pty.7.html)

## Replacement-host gate

All 16 unchanged cases passed at each level through
`fake/check.py --driver` with the real SDK host, real PTY and
Cairo image surface. The adapter receives only the scenario.
It writes scripted output to the slave and reads back actual accepted
input, queries real terminal dimensions for resize outcomes, and
uses a supervised subprocess to obtain exit status independently of
PTY ending. Fault timing, grouping, and the seven-record paused
overflow condition are controlled by the adapter. A retained slave
models a descendant holding output open. The adapter supplies
committed input and display-event timing for repeatable transcripts.

| Case | -O0 | -O2 | Observed contract evidence |
| --- | --- | --- | --- |
| `version-refusal` | Pass | Pass | 05 rule 4. Startup refused before window or child creation. |
| `idle-key-and-immediate-output` | Pass | Pass | 05 rule 6. Idle then scheduled Enter, installed size before I/O, output followed by exit and normal EOF. |
| `one-serial-batch` | Pass | Pass | 05 rules 5–7. Text and two PTY reads fed a single expected frame. |
| `partial-zero-and-reply-order` | Pass | Pass | 05 Write and Writable. PTY accepted the verified prefixes of `ABCDE` and CPR in order. |
| `exit-before-paused-final-output` | Pass | Pass | 05 Pause and lifecycle. Reaped exit preceded the last paused bytes and normal ending. |
| `output-completion-before-exit` | Pass | Pass | 05 separate lifecycle events. Real master EOF preceded reaping. |
| `descendant-close-while-paused` | Pass | Pass | 05 Close. Retained slave and queued output gave one cancelled ending on close. |
| `resize-and-redraw` | Pass | Pass | 05 Display Resize/Redraw and PTY Resize. Applied size and retained-frame checksum matched. |
| `resize-frame-drop-and-loss-during-close` | Pass | Pass | 05 Resize, submissions, and loss. Kernel size stayed 8×2 for a rejected resize. The dropped frame was retried before one close-time loss outcome. |
| `truncation` | Pass | Pass | 05 rule 7. Delivery of the prefix followed by one explicit Errored ending. |
| `paused-capacity-keeps-lifecycle` | Pass | Pass | 05 rule 7 and PTY Pause. Seven queued output records, exit visible while paused, overflow reported on resume. |
| `exit-races-write` | Pass | Pass | 05 Write. Accepted zero bytes and returned NoChild after the subprocess was reaped. |
| `loss-after-output-completion` | Pass | Pass | 05 DriverLost and OutputEnded. One normal ending survived later driver loss. |
| `midstream-death` | Pass | Pass | 05 DriverLost. Bridge poisoned after a valid frame, with one cancelled ending. |
| `dispatch-deadline-poison` | Pass | Pass | 05 Bridge backstop. Deadline killed the host and the same Bridge reported poisoned. |
| `printable-composition-and-modified-key` | Pass | Pass | 05 one-action/one-route and cell spans. The PTY received the authored Text and Ctrl+C bytes once. The shared renderer accepted the wide cluster frame. |

## First-shell evidence and remaining gate

A standalone probe with the production PTY code spawned an actual
`/bin/sh`, verified all three stdio streams were terminals and that
argv, a spaced environment value and the working directory reached the
child. It read `xterm:2 8`, resized the PTY, sent `ping\r`, and read
`ping:4 12`. It observed exit 7 and normal EOF. A nonexistent executable
returned ENOENT without a child handle. A renderer probe read back
indexed blue `000080` and direct RGB `123456` from the image surface.

The native X11 contract run and complete shell transcript are
**unverified**. The session had no active display, and the approved
Xvfb run could not bind a local X11 socket under the managed network
profile. The checked-in `check_shell.py --xvfb` builds both levels and
runs the unchanged replacement-host gate on an actual window. It then
drives a production window with XTest and a real X11 clipboard owner.
Its authored oracle checks startup and resize, a Unicode title, X11
pixels, Enter and keypad Enter, Ctrl+C, printable Text, a DA reply
received by the child, bracketed clipboard fragments received by the
child, final output, and exit 7. The test writes driver, session and
window transcripts. Those native results remain outstanding for 2.4.

The window maps arrows, navigation and function keys to named Key IDs.
The current session logs these keys as unsupported and encodes Enter,
Escape, Tab, Backspace and plain Control-letter chords. Keypad Enter
uses Enter and printable NumLock keys use Text. Application cursor
and keypad modes need encoders in the session for 2.4. Mouse and focus
reporting remain deferred per the plan. XIM composition and incremental
clipboard delivery have no native runtime evidence from this session.
Spawn/open error details are in the host response. The frozen session
reports a missing handle as BadSeam. A production launch against an
unavailable display returned the session's BadSeam status (11).

## Calibration

- x86-64 Linux, pin `3a45b7c4`, LLVM/LLD 20.1.8. The C host
  and XTest probe compiled at `-O2 -Wall -Wextra -Werror`.
  The existing session backend took 0.612 s at `-O0` and 1.747 s at
  `-O2`. The replacement-host harness backend took 0.425/1.536 s.
  Its forced 500 ms hold invocation took 0.528/0.532 s.
- The first image-surface gate hit the dispatch deadline while
  Fontconfig populated a cold cache on the first glyph. The launcher
  now prepares the repo-local cache before timed startup. The original
  fixtures passed on rerun with the same deadline.
- The unchanged session suite passed 33/33 at each level.
  The unchanged Cycle 1 default suite passed 33 byte, 102 grid and
  235 parser goldens at each level, the reply-ring check, 256 grid
  scripts × 120 steps and 10,000 byte fuzz streams per level with
  zero findings. The default run took 29.977 s for both levels.
- Source lines by file. Driver 370, PTY 162, window 424, adapter 284,
  header 80, launch 120, shell check 196, XTest probe 114.
