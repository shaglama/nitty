By Sol (OpenAI), task by Muse Wonder (Meta).

# Independent review of the Cycle 0.2 seam contracts

The one-window, one-shell slice has the right top-level boundaries, but
its event delivery, write progress and session completion rules leave
enough room for drivers to disagree about whether the shell starts,
receives all input, or delivers its last output. Resolve the high
findings before treating the Display and PTY contracts as implementation
targets. The SSH lifecycle and crypto dependency findings concern the
Cycle 4 shapes. This review uses the [Cycle 2 scope](../PLAN.md#cycle-2--first-working-slice),
the [Cycle 0 decisions](../DECISIONS.md), and the borrowed interfaces
identified in [research 00](00-landscape.md) and [research 04](04-ecosystem-inventory.md).

## Cycle 2 walkthrough

| Step | Path through the contracts | Missing or underspecified |
| --- | --- | --- |
| Startup | Negotiate versions, open a display in cell units, spawn the shell and present its prompt. | A defined handshake result, a way to receive both event streams while idle, an authoritative initial size, and a successful spawn that guarantees an interactive terminal attachment. A spawn failure also exercises cleanup of the display already opened. |
| Typing | Consume a key or committed text event, encode in the core and write to the PTY. | A rule that gives a printable keystroke one route to the child, plus a writable notification or equivalent after a partial or zero write. The same progress rule covers terminal replies produced by the parser. |
| Output | Consume PTY bytes in order, parse them in the core and present the resulting grid. | A bounded event path, an accountable draw failure, and enough frame data for the core's cell content and palette. |
| Resize | Receive the display size in cells, resize the core grid and update the PTY size. | An initial-size rule and the outcome of a resize while the child is live, including what success means for the child and how failure reaches the core. |
| Shell exit | Finish consuming output, observe the terminal outcome and let the core decide what to do with the window. | A way to distinguish child termination from end of output, and a final outcome that also works on driver loss. |
| Window close | Receive the close request, stop routing input, close the session and release the display. | A specified cleanup completion, cancellation of pending traffic, and a rule for close racing with exit or driver loss. No separate focus or window-management operation is needed for this slice. |

## High severity

### H1. The core has no defined way to consume events from both drivers

> So a contract may not hide behaviour in timing: anything the core can observe, the contract describes as data or as an event, in an order a replay can reproduce.

Both contracts list event types, but neither specifies how the core
receives them. An adapter that blocks waiting for PTY output can starve
keyboard input while the shell waits for a command. Delivery as callbacks
can instead reenter the core during an operation whose result assigns the
handle. Launch a process that prints and exits immediately, and whether
its first event arrives before its handle exists is up to the adapter.
At startup, the promised version refusal also needs a named result and a
point before any resource is exposed.

**Proposed contract.** Opening reports a supported version or a startup
error, including a version mismatch. A refusal creates no live resource or
events. Both seams expose a common bounded event receive or equivalent
delivery contract. Waiting for activity covers both seams and wakes for
either. No event is delivered before successful creation of its handle.
The core processes operation results and events serially. Stream byte
order is preserved and the observer can record the order in which all
results and events were delivered. That observed order is the order the
fake replays.

### H2. A short write can leave input permanently stalled

> Partial writes are normal and reported, never hidden.

The accepted count lets the core find the unsent suffix. It cannot tell
when to retry it. With a full input buffer, zero accepted bytes can lead
to a busy loop or a lost wake-up. If the core sends Enter or a parser
reply while a paste suffix is pending, later bytes can overtake earlier
ones. The error model names `NoChild` only and leaves a live-child
transport failure, and any bytes accepted before it, undefined.

**Proposed contract.** A write accepts a prefix in stream order and
reports its length. An incomplete acceptance on a live session arms a
writable event or equivalent observable retry grant that cannot be lost
before the core sees it. A rejected write accepts zero bytes and returns
a reason. If a fault follows partial acceptance, the accepted count is
returned and the subsequent fault is reported explicitly. The core
retains the unsent suffix ahead of any new input or replies. Terminal
outcomes cancel pending writable events and identify the end of the
input path.

### H3. Child exit is insufficient to finalize the output stream

> Delivered exactly once per spawn, and after it no further `Output` for that handle arrives.

If the child writes a final line and exits while output is paused, early
`Exited` makes that line undeliverable. Deferring `Exited` until every
writer closes can instead leave status pending while a descendant keeps
the terminal open. A failed read or disconnected driver may know neither
the final bytes nor the child's status. The contract needs to say which
observation occurred. [Ecosystem inventory, PTY seam implications](04-ecosystem-inventory.md#implications-for-nittys-seams)

**Proposed contract.** Child termination and output completion are
separate observations. An observed exit status is reported once and
can precede the last output. Normal stream completion follows delivery
of all preceding output and marks that no more can follow. If output is
paused, pending bytes remain subject to the flow-control bound and
resume before normal stream completion. Cancellation and driver loss
end the stream explicitly and may leave the exit status unknown. A
read fault reports that the stream ended with an error.

### H4. Closing the window has no observable completion rule for the session

> `close(handle)` — end the session: the driver terminates the child if it is still running and releases the pseudoterminal.

After `CloseRequested`, the core cannot tell whether `close` returns
after cleanup, merely initiates it, or waits for a shell that ignores
termination. There is no defined result if close races with child exit,
while delivery is paused, or after transport loss. The core needs a
point at which it can stop consuming traffic and exit. Driver death
also prevents the core from relying on an acknowledgment emitted by
that driver.

**Proposed contract.** Closing is idempotent and stops new input.
Explicit close cancels queued I/O under a stated discard policy and can
finish while output is paused. A successful close completion means the
driver released the terminal and settled cleanup of the child it launched.
Any cleanup failure or inability to observe completion is reported. The
receiving side reports loss of a driver connection and retires its
handles with a defined terminal outcome. A closed handle emits no
further events after completion. A child exit racing with close does
not give the core two session completions.

### H5. Successful spawn does not establish what makes a shell interactive

> `spawn(program, args, env, cols, rows) -> Result<ProcHandle>` — start `program` with argument list `args` and environment `env` (key/value pairs; the driver merges or replaces its own environment — the contract says the pairs given are set, and says nothing about any others), at an initial terminal size.

The operation lists launch parameters. It does not guarantee the terminal
attachment needed by a normal interactive shell or say when a launch
failure is still a spawn failure. A process can start and print a prompt
with redirected streams yet lack foreground job control. A driver can
also return a handle after creating an intermediate child, then deliver
an exit code when the actual program fails to launch. The slice needs
to distinguish that failure from the user's shell exiting.
[Linux PTY semantics](https://man7.org/linux/man-pages/man7/pty.7.html)
· [Ecosystem inventory, local shells](04-ecosystem-inventory.md#local-shells-and-pseudo-terminals)

**Proposed contract.** Successful spawn means the requested program
launched with its input, output and diagnostic output attached to the
same interactive terminal, with foreground terminal semantics and the
initial cell dimensions in effect before program start. Failure to
start the program or establish that terminal returns a spawn error and
creates no observable session. Typed control bytes are passed through
the same byte-input path as other input.

### H6. Resize can leave the grid and foreground shell at different sizes

> `resize(handle, cols, rows)` — *never fails*; resizing a dead child is a no-op.

The dead-child case is addressed. Resizing a live terminal can fail,
and startup can also go wrong if a driver reports successful
`open(cols, rows, title)` before the actual initial cell size is known.
For example, the first prompt can wrap at the PTY's old width as the
core paints at the new one. A successful terminal-size change should
also have the ordinary foreground-job notification semantics.
[Linux terminal size and resize notification](https://man7.org/linux/man-pages/man2/TIOCSWINSZ.2const.html)

**Proposed contract.** Display open supplies the initial drawable grid
size, or supplies it in a required first size event before the core
spawns the child. Sizes have positive cell dimensions within declared
bounds. A successful live PTY resize applies those dimensions to the
terminal and makes the change observable to the foreground program.
Rejection is a result or correlated event and identifies whether the
previous size is still in effect or the terminal has become unavailable.
Resizing a retired child has a documented no-op outcome.

## Medium severity

### M1. Key and text events can encode the same input twice

> `Text(text)` — composed text input (dead keys, IME results, dictation if the host offers it) delivered as finished text, distinct from `Key` so the core never has to reconstruct composition.

A printable key can also produce committed text. The contract permits a
character `Key` and never says whether to encode it in addition to
`Text`. SDL exposes keyboard and text input separately and notes that
an active input method can affect which key presses arrive. Matching
events heuristically by proximity breaks with delayed composition and
makes the core depend on toolkit behavior.
[SDL text input lifecycle](https://wiki.libsdl.org/SDL3/SDL_StartTextInput)

**Proposed contract.** Ordinary printable entry produces one committed
text input. Named keys and modified keys intended for core encoding
produce a logical key input. If the seam reports both observations, it
explicitly marks which can generate terminal bytes. Composition edits
produce no terminal bytes before commit. The version defines logical
key meanings and the encoding of committed text.

### M2. The frame cannot describe some cells the core can own

> A cell carries: its glyph (one Unicode scalar value, with a continuation marker for the second half of a wide glyph), foreground and background colour (each either a palette index or an RGB triple — the core passes the value it means; the driver renders it), and attribute flags (bold, dim, italic, underline, blink, reverse, strikethrough).

A scalar cannot represent a base plus all its combining marks. For
example, `x` followed by U+0301 requires both scalars in one occupied
cell. Two drivers can also map palette index 1 to different colors with
no contract violation. The core owns the cell span and color choice.
Font fallback and shaping may change how the glyph looks while
preserving where it fits. [Landscape, display question](00-landscape.md#open-questions-carried-into-cycle-0)
· [Ecosystem inventory, layout and fonts](04-ecosystem-inventory.md#text-layout-and-fonts)

**Proposed contract.** A leading cell carries a bounded Unicode
sequence and its occupied column span. Continuations are explicit. The
driver preserves these spans through shaping and fallback. The core
supplies effective colors directly or supplies the palette that
resolves every index and default in the frame. The version specifies
defined behavior at the text limit.

### M3. Bounded chunks do not bound queues or logical paste size

> `Paste(text)` — a paste payload, delivered as one event so the core can apply bracketed-paste semantics itself.

A paste can exceed any event size. A fast child can also produce an
unbounded queue of individually small chunks before a pause command
takes effect. These ambiguities change what the core sees when the
driver is under load. Silent loss of output can alter the VT parser's
state for subsequent bytes.

**Proposed contract.** The version specifies bounds on payloads and
pending traffic, plus which deliveries may follow a completed pause.
Inputs are lent for the call and event payloads are owned by the
receiver. A driver that queues a lent value takes its own copy.
Backpressure preserves the ordered byte stream, and any forced
truncation terminates it with an explicit error. A logical paste may
arrive in bounded ordered fragments with explicit start and end, or
be refused with an explicit size outcome. Lifecycle events remain
deliverable under data backpressure.

### M4. A live display has no event for a failed frame or title change

> Presenting is *never fails* from the core's side: a driver that cannot draw drops the frame and reports through the event channel; the core's state is unaffected.

The only declared display failure event is `DriverLost`, which kills
the handle. A rejected frame, a temporarily unavailable surface and a
permanently lost display therefore lack distinct outcomes. The same
gap applies to `set_title`. The last shell frame can disappear and
stay missing because another render never follows.

**Proposed contract.** Frame and title submission produce a defined
acceptance outcome or a failure with a reason. Any later failure that
requires core action is reported against the affected request. The
driver retains the most recent accepted frame for redraw, or requests
another frame through an event. Terminal display loss is a separate,
single outcome. Invalid input or a stale handle has a defined
result or explicitly documented no-op behavior.

### M5. Host defaults and signal names encode policy the contract leaves to the adapter

> `signal(handle, sig)` — send an abstract signal: `Hangup`, `Interrupt`, or `Terminate`.

Opaque handles and logical keys hold up. Neither contract exposes a
window handle, PID, file descriptor, toolkit type or keycode. The
remaining leaks are behavioral. A bare program string may be a path
or a search name, and a shell using inherited values can see a different
`HOME`, `PATH`, `TERM`, or starting directory on another adapter.
Similarly, `Interrupt` does not say whether its target is the launched
child or the foreground job. A separate signal call is unnecessary for
ordinary Ctrl-C input when the terminal interprets the control byte.
[PTY input and foreground process behavior](https://man7.org/linux/man-pages/man7/pty.7.html)

**Proposed contract.** Launch specifies how to select the program,
the environment default and override policy, and the starting-directory
policy. The terminal type advertised to the child is explicit. Host
resolution remains driver-side and failure to resolve is reported.
Any explicit process-control request identifies its target and intended
effect in session terms and reports rejection or unsupported behavior
for a live session. Interactive control keys use the input stream.

## Cycle 4 findings

### High for Cycle 4. The SSH trust dialogue has no pending attempt to address

> Host-key verification is an event the core must answer.

> `connect(host, port, user) -> Result<SessionHandle>` — reach a server and complete the transport handshake, using the crypto seam below for its primitives.

The core may need to answer before `connect` returns the only named
handle. A blocking operation could wait on itself. Reading a key after
the library handshake is viable provided credentials and channels stay
gated on trust. libssh documents that sequence, libssh2 exposes the
server key and separate authentication and channel APIs, and wolfSSH
offers a client-side host-key callback. Its manual lists password,
keyboard-interactive and public-key authentication.
These interfaces support a trust boundary. Their callback scheduling
and build-dependent methods need validation at the Cycle 4 pin.
[Inventory, SSH sessions](04-ecosystem-inventory.md#ssh-sessions)
· [libssh session phases](https://api.libssh.org/stable/libssh_tutor_guided_tour.html)
· [libssh2 server key](https://libssh2.org/libssh2_session_hostkey.html)
· [wolfSSH 1.6 header](https://raw.githubusercontent.com/wolfSSL/wolfssh/v1.6.0-stable/wolfssh/ssh.h)
· [wolfSSH feature and build documentation](https://www.wolfssl.com/documentation/manuals/wolfssh/wolfSSH-Manual.pdf)

**Proposed contract.** A connection attempt has an identity before
any decision request. Each trust request identifies the attempted
endpoint and provides a typed key identity, including the fingerprint
algorithm, or an encoded public key according to the selected policy.
Replies are correlated to an outstanding request, and rejection or
cancellation completes the attempt. The driver must receive acceptance
before sending credentials or making a usable session available.
Authentication may request one or more correlated answers or a selected
identity, with an explicit refusal outcome. It receives no credential
store. A usable terminal channel becomes available only after
authentication, channel creation, PTY allocation and shell startup
succeed, with attributable failure at each stage.

### High for Cycle 4. The SSH transport promises a primitive boundary the candidate libraries do not establish

> `connect(host, port, user) -> Result<SessionHandle>` — reach a server and complete the transport handshake, using the crypto seam below for its primitives.

The candidates own transport and backend selection. The inventory's
Debian libssh example links OpenSSL, libssh2 documents build choices
including OpenSSL and Libgcrypt, and wolfSSH is built around wolfCrypt.
Those choices establish that the adapter can borrow a working SSH
stack. They provide no evidence that it can route the whole handshake
through Nitty's primitive interface. An official AILP provider could
replace standalone operations while a borrowed SSH stack still retains
its own crypto dependency.
[Inventory, seam implications](04-ecosystem-inventory.md#implications-for-nittys-seams)
· [Debian libssh OpenSSL build](https://packages.debian.org/trixie/libssh-dev)
· [libssh2 1.11.1 build guide](https://raw.githubusercontent.com/libssh2/libssh2/libssh2-1.11.1/docs/INSTALL_CMAKE.md)
· [wolfSSH dependencies and algorithm configuration](https://www.wolfssl.com/documentation/manuals/wolfssh/wolfSSH-Manual.pdf)

**Proposed contract.** The SSH driver owns protocol negotiation and its
transport crypto. The standalone crypto contract is the swap point for
primitive operations Nitty explicitly invokes. Substitution of a
borrowed SSH engine's backend is a separate capability that requires
evidence at the chosen implementation and version.

### Medium for Cycle 4. A remote terminal can end without local-process exit data

> Once a channel with a pseudoterminal is open, its data path is the PTY seam's shape: `write`, `Output`, `resize`, `Exited` — so the session layer above cannot tell a local child from a remote one except by which handle space it holds.

Byte I/O and cell resize fit a common terminal-session shape. A remote
PTY or shell request can be denied after successful authentication.
The connection may also drop or the channel close without an exit
status, which SSH only recommends sending. The SSH window-change
request itself has no protocol acknowledgment. Reusing a local
process's exact exit and resize promises would fabricate results.
[SSH Connection Protocol, terminal requests and exit status](https://www.rfc-editor.org/rfc/rfc4254.html#section-6)

**Proposed contract.** Local and remote terminal sessions share ordered
byte I/O, backpressure, resize requests and terminal completion.
Completion may carry a known exit status, an unavailable status or a
transport failure. A resize outcome distinguishes local application
from submission to a remote endpoint where application is
unobservable. PTY and shell acceptance are established during remote
session creation.

### Medium for Cycle 4. Algorithm names alone give no interoperable crypto guarantee

> `capabilities()` returns the named algorithms and suites the driver offers.

> **Keys are opaque handles** (ground rule 3).

OpenSSL EVP provides provider-backed operations, libsodium publishes
specific constructions and sizes, and Libgcrypt exposes algorithms and
modes with its own handle model. These APIs support the proposed
abstraction. An AES or key-type label alone does not specify a
construction, nonce and tag layout, associated data, key encoding or
what can be imported or exported. A provider can support an operation
with a key whose export is prohibited. A fake also needs explicit
results for randomness and handle creation. Recording production
secrets is unnecessary to test those outcomes.
[OpenSSL library architecture](https://docs.openssl.org/3.5/man7/ossl-guide-libraries-introduction/)
· [libsodium AEAD constructions](https://libsodium.gitbook.io/doc/secret-key_cryptography/aead)
· [Libgcrypt cipher modes](https://www.gnupg.org/documentation/manuals/gcrypt/Available-cipher-modes.html)

**Proposed contract.** A capability names an operation and a versioned
construction with defined sizes, encodings, limits and key lifecycle.
Import and export are separately advertised abilities. Handles have a
defined lifetime and release operation. A rejected verification
produces a failure result and yields no unauthenticated plaintext.
Unsupported requests, invalid parameters and provider failures have
defined outcomes. Replay tests use synthetic keys, recorded synthetic
random outputs and opaque fixture handles. Construction and algorithm
selection stays with Cycle 4.

## Replay checks for Cycle 0.4

A recording fake can reproduce explicit delivery order and result data.
The gaps above concern what a valid recording contains. Use these
scenarios to distinguish a defined contract from behavior that happens
to work on one host.

| Scenario | Observation to assert |
| --- | --- |
| Idle PTY, then key input. Immediate child output on a separate run. | Input wakes the core while the PTY is quiet. Successful spawn precedes the first process event. Version refusal creates no handle or subsequent events. |
| A paste is partially accepted, the PTY temporarily accepts zero bytes, and a terminal reply is generated. | The writable notification is observable. The entire pending suffix precedes the reply. No retry relies on elapsed time. |
| The final line arrives around pause and child exit, with an additional run in which a descendant holds the terminal open. | Exit status and output completion can be observed separately. The final line reaches the parser before normal output completion. The core can cancel without waiting for descendants to release the stream. |
| Resize fails, a frame is rejected, and the driver disconnects during close. | The core observes the resize and draw outcomes, then one terminal loss or close outcome. Pending delivery cannot revive a retired handle. |
| A plain printable key, a dead-key composition, and a modified key. | Each action encodes once through the defined input path. The frame preserves a base-plus-mark sequence and its assigned cell span. |

This is a document and upstream-interface review. The feasibility and
performance of event multiplexing through the Bridge, GUI input
behavior, PTY cleanup and exact Cycle 4 provider support remain
implementation checks. [Inventory, verification limits](04-ecosystem-inventory.md)
