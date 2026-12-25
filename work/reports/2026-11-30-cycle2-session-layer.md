Add the Cycle 2.2 Nitty session layer

By Sol (OpenAI), task by Muse Wonder (Meta).

No new compiler fault was observed at pin `3a45b7c4`.

## Session behavior

- One Bridge carries both seams. The caller supplies the dispatch
  deadline in nanoseconds. Each normal receive waits at most the
  lesser of 25 ms and one quarter of the deadline. One receive can
  carry eight 96-byte records. Each record carries at most 64 bytes
  of input or output. The session snapshots the records before
  dispatching any requests that reuse the mapping. It feeds one
  validated output chunk at a time. The 65-byte test is rejected
  before feed and closes the session with an explicit failure.
- The session drains the reply ring after each feed and reads the
  `dropped` counter after each drain, including when no reply can go
  to the child. In the stress fixture, a 60-byte chunk contains 20
  primary DA queries. Fourteen complete nine-byte replies fit in the
  128-byte ring. The session emits one `reply dropped 6` record
  and forwards the admitted bytes in order. A later query succeeds
  without another drop record. One 256-byte outbound FIFO orders
  admitted replies with text, keys, and paste. A partial write advances
  only the accepted prefix. A short or zero acceptance gates later
  attempts on Writable. Local FIFO exhaustion emits a failure and
  ends the session.
- The display's initial response is authoritative. For the test
  wire's 0×0 response, the session waits for the initial Resize
  before spawning. It keeps later records from that batch across
  spawn. It validates each size before either a PTY resize request
  or a core resize. When a live resize reports that the old PTY
  geometry still holds, the display and both grids use the display
  geometry and the session records the disagreement. Exited and
  OutputEnded are observed separately. Normal close waits for both
  and the outstanding display submission. An explicit close can
  cancel output even while paused.
- Frames serialize the visible active grid, cluster scalars and
  spans including explicit continuations, cursor position and
  visibility, a block shape, bell, and cell rendition. The session
  applies screen-wide reverse by toggling the cell reverse bit.
  A narrow streaming BEL observer distinguishes executable BEL
  from OSC termination and ignored string payload because the
  settled core exposes no bell event. The observer survives chunk
  splits, and multiple bells before a frame collapse into its flag.
  A dropped frame keeps its bell available for the next redraw or
  visual change. The first frame follows visual activity or an
  explicit Redraw. The fake surface starts empty.
- The session sends an indexed palette and default colors. It
  publishes changed titles from the core, including Unicode and an
  explicit empty title. The icon label is retained by the core.
  Each submission waits for its serial outcome before the next
  display submission. Drop reasons are observable. A dropped
  frame can be submitted again on Redraw.
- Committed Text is forwarded once. Enter, Escape, Tab, Backspace,
  and Ctrl+letter go through the Key route. The session applies
  the bracketed-paste mode at the start of a logical paste and
  keeps that choice through its fragments. The PTY pair checks
  literal input and a core-generated reply at its slave endpoint.

## Frame eligibility and timing

Process the ordered batch first. A present is eligible for visual
damage, a cursor change, a bell or a Redraw, when no display
submission is outstanding and at least 16,666,667 ns have passed
since completion of the previous present dispatch. Keep one dirty
bit with the latest grid and shorten the next poll to the frame
deadline while a frame is waiting for the rate cap. An empty poll
can release that frame. No render sleep blocks event intake. Title,
reply, and input-only work can proceed independently of the frame
clock, subject to the display submission gate for titles.

| Fixture measurement | -O0 | -O2 |
| --- | ---: | ---: |
| Frame gap with two intervening output updates merged into one frame | 17.114 ms | 16.952 ms |
| PTY output poll completion to accepted frame, behind a recent resize frame | 16.468 ms | 16.594 ms |
| Forced 80 ms backstop, whole invocation | 84 ms | 85 ms |
| Forced 500 ms backstop, whole invocation | 504 ms | 504 ms |

Every run checked at most one frame following a poll batch and
at least 16,666,667 ns between host frame observations. These are
single-fixture measurements. The PTY row starts when the poll
returns the output. The 2.0 key-to-echo burst p95 was 16.708–17.047 ms
in the sandbox and 22.6 ms in the manager's run on a remote test host. Preserving the
60/s cap limits what eligibility changes can achieve for bursts.
This run did not repeat the spike's latency distribution, idle CPU,
or bulk throughput measurements.

## Bounded storage

The session fixes an 80 KiB application storage envelope before
Bridge startup. The v1 test wire supports up to 16×8 cells, the
primary retains at most 16 rows and has a separate 16 KiB retained
cell ceiling, and the alternate retains zero history rows. A primary
resize can briefly retain two primaries and one alternate. An
alternate resize has a lower peak. The geometry ceiling case
exercises both ends of the supported size range.

| Component at the peak | Bytes |
| --- | ---: |
| 896 cells × 32-byte allocation stride | 28,672 |
| 56 row links and 24 × 24-byte damage records | 632 |
| Parser list payloads (3,000 scalar slots and 32 parameter slots) | 12,256 |
| Reply ring and outbound FIFO | 384 |
| Eight-event snapshot and last-submitted title cache | 4,768 |
| Shared Bridge mapping and stderr ring | 24,576 |
| **Budgeted payload** | **71,288** |
| Reserve for fixed structures, async frames, allocation headers and scratch | 8,192 |
| **Payload plus reserve** | **79,480** |

The envelope is for the enumerated session storage. The compiler
runtime, executable, host and kernel PTY buffers have their own
separate allocation behavior. The maximum frame request is 6,224
bytes and uses the mapping already counted. The emitted x86-64 IR
uses a 32-byte Cell allocation stride and the session's
`#size_of<Cell>` gives 32. The earlier 1.1 report's 28-byte figure
differs from this pin build.

Rejected geometry leaves the live core untouched for diagnosis.
The test preserves an accepted frame and verifies the same
pre-error cursor after rejection. The session keeps the core alive
through its handled fatal path. True allocation failures reach
Nitpick's failsafe and end the process at this pin. The fake's
recorded input and last observed frame are available for replay
after that exit. Forced OOM and a full in-process dump on a hard
failsafe remain unverified.

## Verification and remaining wire gaps

- `python3 -B nitty/tests/session_run.py` passed 33 scenarios each
  at `-O0` and `-O2` using the SDK recording host. The runner
  checks serial event order, close and loss outcomes, complete frame
  payload checksums, write prefixes, title values, reply-drop
  counts and timing bounds. The fixture expectations started in
  `e8b00f5`, before the session implementation. The draft reply
  stress oracle counted DA as eight bytes. Corrected it to nine and
  recalculated the expected 14 admitted replies and six drops
  from the ring capacity.
- `python3 -B nitty/fake/check.py` ran unchanged. All 16 Cycle 2.1
  cases passed at both levels. Its stand-in frame scheduler, drain,
  input, geometry and lifecycle logic remain the contract-suite
  reference. The session suite independently covers those paths,
  including delayed and mixed-batch startup geometry, partial and
  zero writes, output ending and exit in both orders, close during
  pause, forced loss and deadline, display drop and Redraw, and
  committed composition.
- `python3 -B nitty/tests/run.py` ran unchanged. Per level, 33
  byte, 102 grid and 233 parser goldens, the reply-ring check, 256
  grid scripts × 120 steps, and 10,000 byte fuzz streams passed.
  The default run took 30.550 s at both levels combined. The four
  settled core modules were left byte-identical.
- Linux x86-64 with the verified pin artifacts and SDK header.
  LLVM/LLD 20.1.8. The session backend took 0.618 s at `-O0` and
  1.801 s at `-O2`. The new session module has 808 lines.
  The entry, fixture and runner total 309 lines. The C host built
  at `-O2` with `-Wall -Wextra -Werror`.
- The PTY pair moves bytes and observes window size through Linux
  terminal APIs. Its exit and output-end stimuli are scripted.
  The v1 fixture wire lacks production spawn arguments, a full
  key map, mouse and focus events, richer initial display events
  before geometry, and real windowing. The core exposes no
  programmable cursor shape and the session uses a block.
  Interactive process attachment, production geometry and
  backpressure, and runs on the remote test host remain for the corresponding driver
  and compatibility work. The existing terminfo gate remains open.
