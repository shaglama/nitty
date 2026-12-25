Harden Nitty's compatibility gate and audit Cycle 2

By Sol (OpenAI), task by Muse Wonder (Meta).

No compiler faults observed at pin `3a45b7c4`.

## Campaign design and oracles

The [campaign runner](../../real/check_campaign.py) exercises the production
Nitpick session at `-O0` and `-O2` against the recording fake and the Linux
replacement-host adapter. The adapter uses the production PTY, Bridge
handlers and Cairo/Pango renderer. It reads accepted input back from the
real slave and moves injected child output through the PTY master. The
default uses an image surface. `--xvfb` requests a real window with the
same controlled stimulus.

| Workload | Size and seeds per driver and optimization level |
| --- | --- |
| Mixed serial traffic | Four sessions of 512 rounds, seeded with `20261201`, `0x25f00d`, `0x71de` and `0xc0ffee`. Each round delivers an eight-event batch with split mode changes, named keys, UTF-8 Text, paste, printable/wide/combining output, a DA query and a resize. Every eight rounds, starting with the first, a zero or short write forces a wait for Writable. Each 32nd round adds eight rapid resizes and a settled 16×8 screen checkpoint. |
| Lifecycle faults | Five eight-round prefixes from those seeds in the listed order, cycling back for the fifth. Each adds a failed PTY resize and dropped frame, then pause followed by close, loss during close, deadline, output overflow with exit before resume, or output overflow followed by driver loss after resume. |
| Soak | One 3,000-round session, seed `20261201`, with 20 ms idle intervals per round and 40 ms at each checkpoint. The expected run length is at least 60 seconds per session. |

Before launch, the generator computes the exact accepted byte stream from
the selected mode bits and event order, including each DA reply and paste
envelope. It saves the input/output expectations alongside the scenario.
The transcript checks include the exact resize outcomes, ordered session
receipt, one output ending and terminal outcome, and the surviving
seven-chunk prefix after paused overflow. The checkpoint oracle reads
top-row cell scalars from accepted 16×8 frames. Every submitted frame
must fit the v1 geometry and cursor bounds, follow a receive and be at
least 16,666,667 ns after the previous submission. The runner checks the
eight-event bound, 25 ms poll cap, write payload and prefix bounds, and
absence of unsupported-input and reply-drop reports for these workloads.

## Campaign results

- Mixed traffic passed all 16 sessions, totaling 8,192 rounds and 10,240
  resize requests. Each session reached all 16 frame checkpoints.
- All 20 fault runs reported the authored outcomes. Paused overflow
  delivered seven ordered output records and `OutputEnded Errored`.
  In the exit case, exit 7 was observable while paused. In the loss
  case, the already-reported output ending survived driver loss without
  duplication. The close and deadline cases cancelled the paused stream.
- Four soaks passed 3,000 rounds apiece, each with 3,752 resize requests,
  14,283 write offers, 3,094 frame submissions and 94 frame checkpoints.
  Fake runs took 68.028 s at `-O0` and 67.663 s at `-O2`. Linux runs
  took 68.548 s and 69.489 s, respectively.

The initial fault oracle expected the Bridge fault code as the process
exit status. The minimal close-loss observation is `pause; die-close;
close` after startup. The session reports one cancellation, Bridge
poisoning and display loss, then exits 0, as the standing loss fixture
expects for handled teardown. The campaign now checks the terminal
outcome in the session trace and clean process status separately. This
was an expectation error. The workloads exposed no production seam or
core defect.

## Compatibility gate

Before input, Bash, less and Vim require 200 ms of observed quiet after
their readiness checks. The timer restarts on any recorded child output
or submitted frame, including an identical repaint. Poll records alone
leave it running.

A quiet first row alone still reproduced a less fixture failure through
the repo-local image/input adapter. Send the resize immediately after
opening. The 12×4 frame can contain just `L00` and the initial file
prompt, with the following content rows blank. After 200 ms of quiet,
Down was delivered as exactly `1b 4f 42`. less emitted `L01` at the
following row while row 0 remained `L00`. This is distinct from a
completed three-row display scrolling by one. The older manager finding
also observed correct input and an early redraw under native X11.
The display Resize and PTY resize contracts apply the requested size.
They give no guarantee about when the child finishes a redraw.

The gate now waits for the initial two-row draw to settle before resizing
less, then requires `L00`, `L01` and `L02` in the three content rows
and a fresh quiet interval. It still requires row 0 to become `L01` and
the complete input stream to be exactly `1b 4f 42 71`. Bash's input and
history assertions and Vim's input, frame, cursor and file assertions
remain in force.

## Contract self-audit

Clause references below are to [research/05](../../research/05-seam-contracts.md).
The 2.1 contract fixtures run against the fake and the Linux host
unchanged. The 2.2–2.5 session checks exercise the actual session.
Native evidence attributed to 2.3 or 2.4 is from the manager's recorded
PR #28 and PR #29 reviews in the queue.

| Ground rule or Bridge clause | Evidence and remaining gap |
| --- | --- |
| 1. Failure as data | Refusal, failed resize, display drop, close races, host loss and expired dispatch all have checked session outcomes. Invalid event payload and geometry reach a named session failure with cleanup. Allocation exhaustion and hard runtime stops remain outside these checks. |
| 2. Values, ownership and chunks | `next_events` snapshots the batch before another dispatch can reuse the mapping. The session copies accepted input into its FIFO, the drivers copy accepted frames, and the fake copies paused output. Split CSI, 64-byte paste, fragmented paste fixtures and exact raw PTY round trips exercise the boundary. |
| 3. Abstract handles | Session `Connection` stores and echoes wire handles, and event dispatch checks the expected handle. The SDK hosts keep the native IDs private. v1 tests one handle of each kind and leave concurrent handles and handle generations outside the slice. |
| 4. Handshake and resource-free refusal | The version-refusal fixture expects no successful open, spawn or events. Both hosts gate dispatch on v1 negotiation. The deployed topology negotiates both seams as one versioned host. |
| 5. Replayable observations | The replacement-host gate and partial-write saved-transcript replay in 2.1 demonstrate the shared stimulus and observable records. The new seeded runner saves the generated scenarios and exact expected byte streams. Coalesced intermediate frames can vary with timing, so the campaign checks required checkpoints and pacing separately. |
| 6. Bounded serial receive | One SDK host and one in-flight request. Ordered tap, idle wake, mixed batches, late geometry, exit/output races and campaign byte checks cover result/event ordering. The session receives operation completions before requesting later events. The production poll observes X11 and PTY readiness in its documented polling order. Native work here did not exercise X11 wake from idle. |
| 7. Bounded pending traffic and visible loss | v1 declares 64-byte payloads and eight records per batch. The fake and adapter reserve one slot beside seven paused output records. The live PTY uses kernel backpressure while paused and watches the child independently through its pidfd. Session tests check the 256-byte input ceiling and reply drops. The 2.2 session budget accounts for 79,480 bytes including reserve. Total-process memory and kernel queue capacity were not measured. |
| Bridge bounded wait and backstop | The normal cap is 25 ms, shortened for pending frames and to at most one quarter of the dispatch deadline. The forced 80/500 ms tests and new fault campaign check expiry, poisoning and kill. A two-Bridge fallback is outside this topology. |

| Display clause | Evidence and remaining gap |
| --- | --- |
| Open and authoritative geometry | Fake covers immediate geometry, deferred first Resize, mixed startup batch, invalid dimensions and both geometry limits. Linux open reports its window geometry immediately. Manager's 2.3 shell gate checked the initial dimensions. v1 OPEN uses a fixed initial title and the session returns a generic BadSeam for open errors. ResourceExhausted and DriverInternal UI open classes are unverified. |
| Palette, present and title | Session cases cover a 258-entry palette submission, frame order, 60/s scheduling, visible/hidden block cursor, bell flag, reverse video and title updates. Manager's 2.3 native shell checked an indexed background, an RGB background and Unicode title. The application slice sends a block cursor only. |
| Cell cluster, span, colour and attributes | Frame packing carries up to four scalars, explicit continuation cells, span 1/2 and packed colors and flags. Core goldens and wide/combining campaign traffic exercise the model. `window_draw` clips Pango to the cell span and applies bold, dim, italic, underline, blink, reverse and strike. Pixel evidence is limited to sampled colors. Font fallback, glyph clipping, individual flag rendering and alternate cursor-shape pixels still lack dedicated checks. |
| Outcomes, retention, Redraw and stale handle | Both hosts emit the accepted/dropped outcome after a valid submission, and return a named drop for a stale display. The replacement-host resize/redraw and fault cases check retention and forced drops. The session logs the drop and the Redraw fixture resubmits. The stale-handle route and palette/title drops have code evidence but no separate regression. Native asynchronous X11 errors can surface as host loss. |
| Close, CloseRequested and DriverLost | The fault sessions cover explicit close, close while paused, death during close and one loss outcome. The Linux driver makes repeated display close a no-op and resets retained frame/outcome state. Native WM_DELETE mapping and display-server loss have code evidence without dedicated end-to-end cases. |
| Key and Text | The fixture asserts committed text takes one route. Native 2.3/2.4 checked printable Text, Control-C and named keys. Current program checks exercise both normal cursor sequences and application cursor/keypad sequences. XIM dead-key/IME, dictation and every modifier combination lack native evidence. Some modified character and keypad encodings remain unsupported. |
| Paste | Fixtures assert bracket mode at the start of a logical paste and start/end handling across chunks. 2.3's native shell checked a two-fragment X11 selection. The driver caps selection at 64 KiB. INCR, selection timeout and oversized selection behavior lack native runtime coverage. |
| Resize, Mouse and Focus events | Resizes at both geometry limits and storms are verified. The Linux host clamps window sizes to v1; the session validates incoming dimensions. Mouse and Focus terminal events are deferred. X11 focus still maintains the input context, and middle-click can request PRIMARY paste. |

| PTY/process clause | Evidence and remaining gap |
| --- | --- |
| Spawn, env, cwd and interactive attachment | Linux waits for the exec-status pipe, sets controlling terminal, foreground process group and initial dimensions before exec, and binds stdio to the slave. The manager's 2.3 shell checked the requested environment, cwd, PTY dimensions, attached stdio, TERM and exit. The host maps the four spawn error classes. The session collapses a failed spawn to BadSeam. Exhaustion classes lack direct checks. Fake spawn is scripted, with an optional raw PTY pair. |
| Write and Writable | Zero/partial acceptance, retry order, queued bytes before replies and NoChild are covered by the two gates and seeded campaign. On the real adapter the reported prefix is read back at the slave. Kernel-driven partial acceptance and the live Writable wake lack dedicated saturation coverage. The host encodes a non-EIO hard write error as reason 2. The session's v1 reader treats this as BadSeam. v1 has no typed result for a simultaneous nonzero acceptance and fault. |
| Resize | Manager's shell saw applied dimensions. The fault campaign checks the failed resize and previous dimensions, while the display and core adopt the new window size. The session recognizes an unavailable terminal. The production handler emits applied/previous only and does not distinguish an unavailable terminal from a failed ioctl. Retired-handle resize follows a no-op path without a dedicated fixture. |
| Signal | The Linux driver maps Hangup, Interrupt and Terminate to the process group, with a rejection result. The fake reports unsupported. Session UI does not issue this operation. The native Ctrl-C evidence exercises byte delivery, and the explicit signal requests lack an end-to-end case. |
| Pause and Resume | Tested with queued data and exit while paused, including overflow and ordered drain. The production transport preserves pending data in the kernel by suppressing reads while paused. Live UI does not issue scripted pause/resume, and kernel backpressure at saturation has no native measurement. |
| Close and settlement | Explicit close discards queued output and emits Cancelled once. Normal close waits for output completion and exit. Loss during close uses the single terminal outcome. The Linux host releases the PTY and reaps its child, with escalation to a kill when necessary. The fixture covers interruption, without forcing an actual OS cleanup failure or auditing descendant cleanup. |
| Output, Exited and OutputEnded | Both orderings, Normal, Errored and Cancelled, and an exit during pause are covered. The real adapter exercises a normal PTY end and real child exit, and injects output faults. Production Linux maps master EOF/EIO to Normal. It sets the signalled status metadata, while the session logs the code only. A true native read fault and typed signal status presentation lack end-to-end evidence. |

## Cycle 3 limitations and decisions

| Deferred surface | Evidence and disposition |
| --- | --- |
| Title stack | less and Vim emitted `CSI 22/23 … t` in the 2.4 trace. OSC title publication works. The Cycle 1 title subset excludes the stack, and the 2026-12-01 terminfo ruling excludes it from the new claim. |
| Secondary DA and OSC 10/11 default-colour queries | Vim asked for these and completed the edit with only its separate CPR answered. The Cycle 1 compatibility inventory defers the queries. The 2026-11-30 ruling fixes primary DA at `63;22`. |
| modifyOtherKeys | Vim requested and queried it. Tested ordinary named and application cursor/keypad inputs worked. Negotiated modifiers are outside the Cycle 1 mode inventory and the 2.4 input scope. The terminfo ruling leaves this extension out. |
| Focus reporting | Vim requested `?1004` and completed the edit. Research/16 §2.4 defers reporting unless shell evidence calls for a plan amendment. |
| Cursor blink | Vim requested `?12`. Position and visibility went through the frame while programmable cursor blink remains outside the Cycle 1 presenter contract. The glyph blink attribute is separate. No tested application was blocked. |
| Mouse | The installed plain xterm description advertises mouse, but the event has no terminal encoding in the slice. No compatibility interaction required mouse reporting. Research/16 §2.4 defers it under the same evidence rule as focus. |
| Clipboard-out | Native 2.3 proves paste in. Research/13 D1 and research/16 leave copy out as a Cycle 2 non-goal with a decision due **before Cycle 3**. Management must either amend the seam or explicitly extend the deferral. If the contract grows, the recorded OSC 52 ruling requires a setting, off by default. |

The advertisement remains `TERM=xterm` and DA `63;22`. The 2026-12-01
ruling assigns the Nitty terminfo entry and capability gate separately.

## Verification and calibration

- Linux x86-64, verified pin `3a45b7c4`, LLVM/LLD 20.1.8. The host,
  fake and XTest probe compiled with `-O2 -Wall -Wextra -Werror`.
- Recording-fake and Linux image-surface contract gates each passed 16/16
  at both levels. Session passed 38/38 at both levels.
- Cycle 1 default passed 33 byte, 102 grid and 235 parser goldens, the
  reply ring, 256 grid scripts × 120 steps and 10,000 byte streams per
  level. Zero findings. Total 28.903 s.
- Bash, less and Vim passed two runs at both levels with the production PTY and poll loop using
  the existing repo-local image-surface and input shim. The native
  shell and compatibility commands built successfully. Xvfb could
  not open its local/unix listeners in this runner, including with the
  approved native commands, so both current native gates and the
  native campaign are outstanding. The manager's PR #28 and #29 native
  runs are earlier evidence. On an X11-capable host, run
  `python3 -B nitty/real/check_shell.py --xvfb` and
  `python3 -B nitty/real/check_compat.py --xvfb`.
- Re-run the campaign with `python3 -B nitty/real/check_campaign.py`.
  `--only mixed`, `--only faults` and `--only soak` select phases.
  Stimuli, byte expectations and transcripts are created under
  `.local/tmp/`. The new runner is 229 lines and the compatibility
  gate is 181 lines.
