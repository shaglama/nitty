Bound Nitty session storage and add two-session ownership

By Sol (OpenAI), task by Muse Wonder (Meta).

## Part A — proposed decision

Use one pool of two simultaneous sessions per window. A tab and a split
consume the same kind of session slot. Two allows the first tab and split
workflows and exercises every ownership transition while limiting the
multiplier to two. Keep the Cycle 2 wire geometry of 1×1 through 16×8 and
the primary history limit of 16 rows and 16 KiB of retained cells. Keep
zero history on the alternate screen.

| Application payload | 8×2 steady | 16×8 steady | 16×8 resize peak |
| --- | ---: | ---: | ---: |
| Grid cells, 32-byte allocation stride | 5,120 | 16,384 | 28,672 |
| Row links, one byte per allocated row | 20 | 32 | 56 |
| Damage, 24 bytes per viewport row | 96 | 384 | 576 |
| Parser, 3,000 × u32 label slots plus 32 × i64 parameters | 12,256 | 12,256 | 12,256 |
| Reply ring, 128 bytes, and write FIFO, 256 bytes | 384 | 384 | 384 |
| **Per-session payload** | **17,876** | **29,440** | **41,944** |

At 8×2 the primary allocates 18 rows and the alternate two. The widest
primary allocates 24 rows and the alternate eight. The peak counts the
old and new primary plus one alternate during reflow. Alternate resize
peaks lower. The parser's three 1,000-scalar banks already include OSC
staging and the two current labels. Feed uses a view of a shared snapshot
with at most eight 96-byte events, each carrying at most 64 bytes. Keep
the 128-byte reply ring and 256-byte FIFO per session to preserve the
Cycle 2 backpressure contract and keep paused writes isolated.

Allow four saved labels per stack, one stack each for window and icon
labels. Four gives an interactive shell, multiplexer, editor and nested
tool one save each. Each entry can hold a full current label, 1,000 ×
four bytes plus an eight-byte length, for 32,064 bytes per session.
Reserve that capacity for 3.4. No title stack is allocated in this slice.

Set the per-session envelope to **84 KiB**, covering 41,944 peak payload
bytes, 32,064 reserved title-stack bytes and the existing 8,192-byte
allowance for fixed state, allocation headers and execution scratch.
The result is 82,200 bytes of 86,016. Set the shared envelope to **40 KiB**
for the 16 KiB Bridge mapping, 8 KiB stderr ring, 768-byte event snapshot,
4,000-byte last-published title cache and an 8,192-byte reserve.
The result is 37,536 bytes of 40,960. Frames and title submissions use the
Bridge mapping. The aggregate application envelope is **208 KiB**
(two 84 KiB session envelopes and one 40 KiB shared envelope).
This accounting covers the Nitpick application storage on the same
basis as Cycle 2. The Linux driver, graphics libraries and kernel have
separate storage.

The brief assigns recording this decision in DECISIONS to Muse at review.

### Check against the implementation

The pin's x86-64 LLVM layout gives 248 bytes for each fixed Grid record,
248 for the Parser, 48 for the ReplyQueue, and 840 for the complete
Session record including the two grids, parser, reply record, handle,
queue slot and control state. Each live session's 840 bytes consume part
of its 8,192-byte reserve. The shared Connection is 88 bytes. The emitted
frames on the nested event-to-write dispatch path total at most 3,456
bytes counting the Bridge's read and wait helper frames, inside the
shared reserve. These structure counts exclude runtime-wide storage.
The Cycle 2 inventory totals 47,220 bytes of enumerated payload at 8×2
and 71,288 at the resize peak before its reserve. The implemented caps
and envelopes follow the proposal.

The production C host has two 40-byte pane records inside its 6,464-byte
host record, which also contains one retained frame. One 132,264-byte
window record holds the existing 64 KiB input and 64 KiB selection
buffers, among other fixed fields. The test adapter separately allocates
one 1,648-byte record with two 800-byte fixture state records, each
including its own eight-event pause queue. These counts are separate
from Cairo and Pango resources, C library buffers and kernel PTY state.

## Part B — ownership

The first session becomes active. Ctrl+Shift+T starts a background
session using the launched program and working directory. Ctrl+Shift+Tab
selects the other session. A new session starts at the active session's
geometry. Window resize targets the active session, and an addressed resize
targets the named session. A switch preserves each session's grid and PTY
geometry. The presenter displays one pane on the existing surface. The
layout and geometry distribution work belongs to 3.2.

The session tracks an opaque handle for each child. The two drivers issue
fresh handles when a slot is reused. Each child owns its parser, grid pair,
scrollback, reply ring, write FIFO, flow control and terminal observations.
The Linux host polls the X11 source and both sets of PTY and process
descriptors in one bounded receive. It can collect up to seven records
in production, one from the window and up to three per child. Session
routing applies each event in order. Frames share the 60/s window
limit and only the active session can submit one.

A child retires after both Exited and OutputEnded. If the active child
retires beside a survivor, the survivor becomes active before the next
event is routed. When the final child finishes the session closes after
its pending presentation settles. Window close cancels unfinished streams
and closes all children before closing the display. Bridge loss produces a
cancellation for every child whose output was still open. The launcher
reports a third-session attempt as `creation dropped capacity` and keeps
both sessions running. A fragmented paste stays with its original session.
An explicit switch during delivery reports a drop. If that session retires,
the remaining fragments are consumed without forwarding them to the survivor.

### Ownership rules for 3.4

- A pane has effective focus when the window has focus and the pane is
  active. Evaluate that conjunction in serial event order. An activation
  while focused reports loss to the old pane first and gain to the new
  pane second, each only when its child enabled reporting. Window focus
  changes reach the active pane only. Report transitions, including loss
  before releasing an effectively focused pane on close. Enabling reports
  produces no synthetic event.
- Each session owns its current window and icon labels and its saved
  labels. The active session owns the window title. A background child may
  update its own labels, which become eligible for display on activation.
  The single display submission gate and its shared cache stay with the
  window. Seed each stack from the session's initial current label for
  the first push. The Cycle 3.1 parser represents a startup label and an
  explicit empty label with the same zero length. The Linux window starts
  with its launcher title, and an active pane with an empty parser label
  can clear a previous pane's published nonempty title. The initial
  label model and stack semantics are part of 3.4.

## Verification

Pin `3a45b7c4` and LLVM/LLD 20.1.8 on x86-64 Linux. C builds used
`-O2 -Wall -Wextra -Werror`. No new compiler fault was observed.

| Suite | -O0 | -O2 |
| --- | --- | --- |
| Ownership cases, recording fake | 7/7 | 7/7 |
| Same ownership cases, Linux PTYs and image surface | 7/7 | 7/7 |
| Production poll, two interactive shells with injected window events | 1/1 | 1/1 |
| Cycle 2 contract, recording fake | 16/16 | 16/16 |
| Cycle 2 contract, Linux adapter and image surface | 16/16 | 16/16 |
| Cycle 2 session | 38/38 | 38/38 |
| Cycle 2 campaign, each of fake and Linux adapter | 4 mixed, 5 fault, 1 soak | 4 mixed, 5 fault, 1 soak |
| Cycle 1 byte, grid and parser goldens | 33/102/235 | 33/102/235 |
| Cycle 1 reply ring, grid fuzz and byte fuzz | 1, 256 × 120, 10,000 | 1, 256 × 120, 10,000 |
| Cycle 2 terminfo claims | 224 matched, 9 session cases | 224 matched, 9 session cases |
| Bash, less and Vim, production PTY with injected window events | 3/3 on final run | 3/3 on final run |

The new contract cases check event order, per-child write bytes and
accepted prefixes, independent terminal geometry, CPR replies, active
frame content and titles, capacity and reuse, a split paste, and both
normal close and loss at close. Their stimulus and oracle run unchanged
on both drivers. The same-wire Cycle 2 replay passed at both levels
using a saved trace from before this work. The full campaign ran on the
first implementation. Each of its four 3,000-round soaks recorded
3,752 resizes, 14,283 writes and 3,094 frames. The 20 fault runs also
passed after the close-loss accounting was completed.

A first image-shim Vim run timed out after an early resize. The PTY saw
the expected keypad bytes, and Vim's startup trace set a two-row scroll
region before its first draw on the resized surface. Two subsequent
complete image-shim runs passed. Native X11 remains the review gate
for the shortcuts, native window lifecycle and the shell/compat checks.
Xvfb could not open local or Unix listeners in this environment.
Run `python3 -B nitty/tests/ownership_run.py --driver native --xvfb`
on the review host. The production poll result above used real compiled
host and PTY code and an image-surface input shim in place of X11.
The Linux launch and capability checks used the established advertisement,
`TERM=xterm` and primary DA `63;22`. The candidate terminfo full
native check and its previously recorded clean-Vim limitation remain
with the Cycle 3.7 gate.

### Calibration

| Changed code | Lines |
| --- | ---: |
| Native session module | 1,068 |
| Recording fake, wire header, contract runner | 577 / 27 / 205 |
| Linux driver, host header, test adapter | 427 / 93 / 343 |
| X11 window and probe | 441 / 128 |
| Ownership fixtures and runner, baseline session runner | 132 / 162 / 121 |

The final session backend took about 0.7 s at `-O0` and 2.1 s at
`-O2`. The Cycle 1 default suite took 30.542 s across both levels,
with zero findings. Both-level coalescing measurements were 16.955 ms
and 17.111 ms between frames, respectively.
