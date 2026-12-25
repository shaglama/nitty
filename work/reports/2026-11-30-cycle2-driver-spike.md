Spike the Cycle 2 Bridge driver with a real PTY

By Sol (OpenAI), task by Muse Wonder (Meta).

## Runnability at pin `3a45b7c4`

| Piece | What ran in Sol’s sandbox | Manager’s remote test host |
| --- | --- | --- |
| Nitpick client | Bundled `npkc`, `npkrt.o` and `lib/nbridge.npk` with LLVM/LLD 20.1.8. The real `spawn_driver`, `dispatch` and `bridge_close` ran against the unmodified four-module Cycle 1 core. | The manager ran this pin and LLVM pairing there for Cycle 1 (research/15). This spike’s Bridge spawn and timing await a replay on that host. |
| C host | The pin bundle contains the Nitpick Bridge and runtime, with no C SDK header, reference host executable or Nitty-specific host. The spike implements the host peer directly from the pinned v3 layout, with raw interface hash 0. The actual fd 3 socket, sealed memfd via `SCM_RIGHTS`, INIT/ACK, descriptor ring and completion messages all ran. | The peer builds on Linux x86-64 with `cc`, libc PTY headers and `-lutil`. C build and Bridge kernel prerequisites remain to be verified there. |
| PTY and display | Real Linux `forkpty` pair and `/bin/cat`. The PTY probe checked `TERM=xterm`, observed `TIOCSWINSZ` change 80×24 to 80×25, and checked the parser reply via the slave. Display is a null surface in the same host process. It supplies scheduled input and checks, timestamps and checksums frames. | PTY access, child launch and timings remain to be measured there. No windowing package is needed for this spike. |

The staged archive and provenance identify revision
`3a45b7c46e8a29b965ba971efa9834017187b884`. The runner checked the
compiler and runtime hashes and required LLVM/LLD 20.1.8. The sandbox
was Linux x86-64, kernel 7.0.0-43-generic. The generated `extern`
binding and its SDK integration are outside the exercised path.

The first smoke handshake succeeded but a subsequent driver read
returned `EAGAIN` and the client saw `EDriverFault`. Minimal repro:
create a socket pair with `SOCK_STREAM | SOCK_NONBLOCK` and read the
peer end before sending a message. The pin passes `SOCK_NONBLOCK` at
pair creation, setting it on both ends, despite a comment referring
only to its own end. The spike clears the flag on the driver’s
endpoint; the Bridge keeps its nonblocking endpoint. No compiler
fault was identified.

## Thresholds set before measurement

- Idle for 60 seconds with aggregate client, driver and child CPU below 1%
  of one core.
- At least 1,000 keys in each of the paced and burst runs. Report median and
  p95 from input event to acceptance of a frame containing the echo. p95
  must be strictly below 16 ms in each run.
- Feed at least 10 MB through the PTY with `cat`. Report elapsed time,
  bytes per second and high-water marks. The thresholds are bounded pending
  traffic and at most one accepted frame per event batch and 60 per second.
  Raw throughput has no minimum.
- Dispatch deadline 100 ms, with a poll wait capped at 25 ms (one quarter
  of the deadline) and shortened when a deferred frame is due. A deliberately
  held request should produce `EDriverDeadline`, kill the driver and leave
  the same Bridge reporting `EBridgePoisoned` on its next dispatch.
- Smoke expectations: a PTY child observes `TERM=xterm` and resized 80×25
  geometry, prints `ok` then queries cursor position, and receives
  `ESC [ 1 ; 3 R`. The null surface confirms `ok` with cursor (0, 2).
  A clean child exit and output end both arrive. Key trials require all
  echoed bytes in order plus matching frame cells and cursor. The bulk
  fixture ends by clearing the screen, homing and printing `done`
  (cursor (0, 4)). Unsolicited replies, dropped replies and frame-cap
  violations are findings.

## Measurements

From the repository root, with the paired LLVM tools on `PATH`:

```bash
python3 nitty/spike/measure.py
```

The sweep runs workloads serially. `--case probe --case deadline`
repeats the two short correctness checks at both optimization levels.
Only the Nitpick optimization level changes; the C driver is built
with `-O2` throughout. The runner creates and removes its test inputs
under `.local/tmp`. Code under `nitty/spike/` is throwaway.

The client polls a single Bridge and copies each batch into fixed
scratch storage before parsing. It caps primary history at 256 rows
and 1 MiB and keeps no alternate history. It drains the 64-byte core
reply ring, checks its drop count and forwards the replies to the PTY.
The client sends the active grid’s size, cursor, cells, cluster shapes
and renditions. While a frame is deferred the client retains a dirty
bit and the core grid, then derives one frame from the current grid.
The driver measures when it accepts that frame after validation and
cell checksum.

### Idle and key-to-echo

The idle window starts as the driver releases the PTY child and runs
for at least 60 seconds without input or PTY output. CPU is the
user-plus-system time for the reaped client, driver and PTY child,
divided by external process wall time. The only idle frame is the
startup resize.

| Nitpick | Whole-run wall | Tree CPU | One core | Polls |
| --- | ---: | ---: | ---: | ---: |
| -O0 | 60.005 s | 0.580 s | 0.9660% | 2,374 |
| -O2 | 60.005 s | 0.566 s | 0.9429% | 2,374 |

Both levels met the idle CPU threshold, with less than 0.06
percentage points of margin in this environment.

Each input run schedules 1,000 printable keys. The paced run averages
20 keys/s with timing variation. The burst run schedules eight keys
1 ms apart every 25 ms. Time starts at each scheduled input event,
including any delay before polling delivers it, and stops at the first
accepted frame whose cells include that echo. The PTY is in raw mode
with tty echo disabled, so the bytes pass through the child’s
`cat`. Both levels verified order, cursor and the cell contents.
The p95 is the nearest-rank sample.

| Nitpick | Paced median | Paced p95 | Burst median | Burst p95 |
| --- | ---: | ---: | ---: | ---: |
| -O0 | 1.070 ms | 1.597 ms | 9.276 ms | **17.047 ms (miss)** |
| -O2 | 0.758 ms | 1.130 ms | 9.063 ms | **16.708 ms (miss)** |

The burst miss reproduced in the earlier four-workload check
(17.097 ms at -O0 and 16.650 ms at -O2).

### Bulk output and bounds

The child sent 10,485,771 bytes through the PTY (10 MiB of printable
bytes plus the 11-byte final-screen sentinel). Throughput uses wall
time from child release to PTY output end. Completion also includes
the final frame, child exit and shutdown.

| Nitpick | Release to output end | Throughput | Whole-run wall | Accepted frames | Shortest frame gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| -O0 | 3.331 s | 3,147,876 B/s | 3.373 s | 190 | 16.994 ms |
| -O2 | 0.967 s | 10,846,627 B/s | 1.003 s | 58 | 16.834 ms |

Both levels stayed within one present per poll batch and the 60/s
limit. The largest observed bulk backlog was 4,095 readable PTY
bytes, also the largest payload taken in one poll at either level.
That sample covers bytes readable by the master; internal kernel
queues were not sampled. The Linux noncanonical line discipline
documents a finite read buffer. [Linux N_TTY documentation](https://docs.kernel.org/driver-api/tty/n_tty.html)

The host reads at most 16 KiB per poll and pushback is the PTY’s
blocking slave write. The Bridge has one outstanding descriptor and
a fixed 128 KiB mapping. The client holds one event batch and builds
one 96,040-byte frame in that mapping. No bulk bytes entered the
outbound reply or key path. Across the key tests the largest
scheduled-and-offered input backlog was eight keys awaiting a frame,
and across all cases the largest write was the six-byte probe reply.
There is no retained queue of writes or frames in the spike.

### Correctness and deadline

At both levels the probe got the expected six-byte cursor report, the
null surface saw the expected grid and both lifecycle events arrived.
The final cell checksums agreed at both optimization levels for the
probe (`00260f5683677a1d`), key workloads (`bb8d48fdcae33a8d`) and
bulk (`207565500d226631`). No reply drop or unexpected write occurred.

The driver logged entry into a one-second hold while the client used
the normal 100 ms dispatch deadline. The client observed
`EDriverDeadline`, then `EBridgePoisoned` on the same Bridge.
`waitid(P_PIDFD, ..., WNOWAIT)` returned `CLD_KILLED` with `SIGKILL`
before the Bridge reaped the driver. Whole-run wall time was 103.8 ms
at -O0 and 103.2 ms at -O2. No ordinary workload hit the deadline.

## Topology evidence

One driver handled the null surface and the PTY with a single
outstanding request through idle, input, resize, sustained output
and close. That establishes that serial polling is runnable on this
pin and can block at idle while keeping the data path bounded. The
deadline trial confirms the need for a substantial gap between the
poll wait and the dispatch timeout.

The burst trial missed the p95 target even though the paced trial had
margin. A 60 Hz frame interval already spans 16.67 ms, and a key
arriving just after a present also incurs event delivery, PTY echo and
frame construction. The spike measures their sum and does not isolate
the dominant component. Moving input onto a second Bridge could affect
delivery delay, but would leave the same presenting cap. The numbers
give the manager a reproducible burst case for profiling frame
eligibility and dispatch time before attributing the miss to topology.

Two Bridges were not exercised. Concurrent dispatch, event merging
across Bridges and GUI event pumping remain unverified. The recorded
fake and the full seam lifecycle checks belong to 2.1. This probe
checks one acknowledged resize, a clean child exit and output ending,
and one forced driver loss. Short writes would fail the spike. The
recording fake will cover partial writes and retries. The Cycle 1
parser was unchanged, so no parser fuzz campaign was run for 2.0.
