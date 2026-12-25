Implement Cycle 3.4 title restoration and focus reporting

By Sol (OpenAI), task by Muse Wonder (Meta).

## Title restoration

Each parser owns two four-entry stacks. XTWINOPS 22 and 23 save and
restore both titles with selector 0 or an omitted selector, the icon
with 1, and the window title with 2. Each selected stack starts empty
and its first push saves the current logical label. An empty pop is a
no-op. A push at capacity discards the oldest save. xterm 412 also
overwrites the oldest slot, with ten shared slots and lookup of missing
components in nearby entries. The brief specifies two separate
four-entry rings, so selector 0 operates on the two tops independently.
Third parameters are ignored with the whole control.
[XTerm control sequences](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) ·
[XTerm 412 stack implementation](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-412/misc.c#L7581-L7646) ·
[XTerm 412 stack depth](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-412/ptyx.h#L2226-L2236)

Before a child sets its window title, the logical state resolves to the
launcher caption `Nitty` and the tab strip uses its default label. An
explicitly empty OSC title clears the caption. A push before an OSC
title saves the startup state, so a later pop restores the launcher
caption. The initial icon label is empty. The active pane owns the
caption. Background OSCs update their pane and its tab label, and
activation makes that pane's window title eligible for publication.
The same rules apply when a pop restores a title.

## Focus

Mode 1004 starts disabled per session. DECSET and DECRST change its
state without emitting input. Hard reset clears the mode. Effective
focus is the intersection of window focus and active pane. Transitions
enqueue `CSI I` on gain and `CSI O` on loss. A duplicate event produces
no report, and a child that leaves reporting disabled receives none.
Window close attempts loss before releasing the active PTY. If close
cancels a blocked PTY, its pending input is discarded as in the normal
close path. A finished child has no recipient for a loss.
[XTerm focus controls](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) ·
[XTerm 412 reset and focus mode](https://github.com/ThomasDickey/xterm-snapshots/blob/xterm-412/charproc.c)

A switch queues the old pane's loss before the new pane's gain. The
existing per-PTY FIFOs preserve ordinary byte order. A bounded list of
offsets into those FIFOs also prevents a later focus report from passing
an earlier partial write on the other PTY. A writable event resumes the
pending order. Exit and NoChild clear offsets for that PTY. A fixture
switches twice while the first loss is partly written and asserts the
offered bytes, accepted lengths and destinations in order.

HELLO feature bit `0x4` gates the appended display event 18 in wire
VERSION 1. The X11 host produces the event from FocusIn and FocusOut,
excluding transient grab events and focus changes to inferior windows.
The fake and Linux adapter consume the same focus stimuli.

## Accounting

| Item | Bytes |
| --- | ---: |
| Eight saved labels × 1,000 UTF-32 slots | 32,000 |
| Managed list header | 24 |
| Eight signed lengths, including the startup sentinel | 32 |
| Two ring positions and two depths | 4 |
| Startup-label and focus-mode flags, plus padding | 4 |
| Per-session title and focus reserve used | 32,064 |

The pinned compiler emits a 64-byte record and 32,000 bytes of managed
label capacity. The existing OSC byte limit permits 998 ASCII label
scalars in one ordinary OSC, all restored by a bytewise replay. The
parser reserves its eight full-size slots at construction and initializes
them at the first push.

Per-session accounting remains 82,200 of 86,016 bytes. The shared
focus write order holds at most 172 two-byte offsets (344 bytes) and adds
a 24-byte list header. Two connection flags occupy prior alignment
padding. The measured 144-byte Connection fits inside the session-run
frame. Including the new list, a conservative sum of the focus write
coroutine chain and both Bridge wait/read frames is 3,976 bytes within
the existing 8,192-byte shared scratch allowance. Shared accounting is
39,824 of 40,960 bytes, with the original 1,136 bytes of headroom.
The aggregate application envelope is 208 KiB.

## Verification

Pin `3a45b7c4`, LLVM/LLD 20.1.8. Counts are per optimisation level.

| Gate | -O0 | -O2 |
| --- | ---: | ---: |
| Title and focus, recording fake and Linux PTY adapter | 9/9 each | 9/9 each |
| Title and focus, production poll with two PTY children and injected display events | 1/1 | 1/1 |
| Session, including focus before initial geometry | 39/39 | 39/39 |
| Seam contracts, recording fake and Linux PTY adapter | 16/16 each | 16/16 each |
| Ownership, recording fake and Linux PTY adapter | 7/7 each | 7/7 each |
| Layout, recording fake and Linux PTY adapter | 6/6 each | 6/6 each |
| Configuration fixtures and production PTY with Cairo image sampling | 36/36 + 1/1 | 36/36 + 1/1 |
| Cycle 1 byte, grid and parser replays | 33 / 102 / 245 | 33 / 102 / 245 |
| Reply-ring drain/refill | 1/1 | 1/1 |
| Cycle 1 fuzz | 10,000 streams + 256 × 120 grid steps, zero findings | 10,000 streams + 256 × 120 grid steps, zero findings |
| Terminfo manifest and cited evidence | 224 claims, 7 byte / 34 parser / 9 session cases | 224 claims, 7 byte / 34 parser / 9 session cases |
| Cycle 2.5 campaign across fake and Linux adapter | 8 mixed, 10 fault, 2 × 3,000-round soaks | 8 mixed, 10 fault, 2 × 3,000-round soaks |
| Production shell, Bash, less and Vim with injected display events | 4/4 | 4/4 |

The final campaign's four soaks each observed 3,752 resizes, 14,283
writes and 3,094 frames. The archived differential oracle verified all
221 differences against its original case inventory. The archived grammar
resync check expects the superseded Cycle 1.7 OSC hard cutoff and fails
at `OSC hard O0`.

Xvfb could not open its local and Unix listeners, including on
the approved retry. The host-side X11 gate is
`python3 -B nitty/tests/title_focus_run.py --driver native --xvfb`.
It builds both levels, replays the shared cases, and drives the
production window and two raw PTY readers. The local production run
used the same reader program and assertions with a Cairo image surface
and injected display events. It observed both children receiving the
focus bytes and the title submissions reaching the display boundary.

An early invariant assumed `list_init(0)` had zero capacity. At this
pin it allocates one element. The final code requests the exact stack
capacity at construction. The first close-order assertion also assumed
poll timing records would be absent between the event and the write.
The assertion now checks the order of the actual operations.
No Nitpick compiler faults were found.

## Calibration

| Source or test file | Lines |
| --- | ---: |
| `src/parser.npk` | 834 |
| `src/session.npk` | 1,502 |
| `fake/check.py` | 206 |
| `fake/driver.c` | 655 |
| `fake/wire.h` | 33 |
| `real/adapter.c` | 353 |
| `real/driver.c` | 499 |
| `real/host.h` | 97 |
| `real/window.c` | 537 |
| `real/xprobe.c` | 158 |
| `tests/ownership_run.py` | 163 |
| `tests/parser_golden.json` | 1,271 |
| `tests/run.py` | 360 |
| `tests/session_cases.py` | 196 |
| `tests/title_focus_cases.py` | 86 |
| `tests/title_focus_run.py` | 131 |

The fake replay runner's session backend took 0.899 s at -O0 and 2.729 s
at -O2. The Linux replay runner's backend took 0.921 s and 2.573 s.
