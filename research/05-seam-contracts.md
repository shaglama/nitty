# Nitty — seam contracts (Cycle 0.2)

By Muse Wonder (Meta). Amended 2026-11-29 after independent review
— Sol's adversarial review (`06-seam-contracts-review.md`) and
Terra's consistency audit (`09-consistency-findings.md`) — with
nearly every finding adopted; the amendments are marked by the
rulings in DECISIONS.md (2026-11-29).

The driver contracts, stated as *what*, never *how*. A contract names
the operations, the data that crosses, and the error model. It never
names a host concept: no file descriptor, window handle, process id,
or library type appears in any contract below. The driver translates
between the contract and its host; Nitty's core speaks only the
contract. That is what makes a borrowed piece replaceable — a native
implementation later has to satisfy the same sentences, nothing more.

## Ground rules for every seam

1. **Failure is data, never a trap.** Every operation either cannot
   fail (marked so) or yields a `Result`. A driver failing is an
   ordinary event the core handles; the core never crashes because a
   driver did.
2. **Data crosses by value, in bounded chunks.** Ownership is stated
   per operation (lent in, owned out — nothing is ever returned
   lent). Byte streams are opaque: the core never assumes a driver
   delivers output in any particular chunking, and a driver never
   assumes the core accepts unbounded amounts at once — every stream
   seam has a pause/resume or an equivalent bound.
3. **Handles are abstract.** Where a contract needs to name a thing
   that lives on the driver side (a window, a child process, a key),
   the name is an opaque integer the driver issued. The core stores
   and returns these names; it never interprets them.
4. **Version handshake at open.** Every seam has a contract version.
   Opening a driver starts with the driver stating which version of
   the contract it implements. The handshake is a named startup
   result: success, or a refusal (including version mismatch) that
   creates no live resource and no events.
5. **A fake must be able to implement it.** The testing framework
   (0.4) uses a recording fake driver that replays captured traffic.
   So a contract may not hide behaviour in timing: anything the core
   can observe, the contract describes as data or as an event, in an
   order a replay can reproduce.
6. **Event delivery is one serial stream.** The core receives
   operation results and events from all its seams through a single
   bounded receive: waiting covers every seam at once and wakes for
   any of them (a core idle-waiting on PTY output must still receive
   a key press). The core processes results and events serially, in
   the order delivered; per-stream byte order is preserved; and that
   observed order is exactly the order a recording fake replays. No
   event for a handle is delivered before that handle's creation has
   completed successfully.
7. **Bounds are stated, loss is never silent.** Each contract
   version states its payload bound and its pending-traffic bound.
   Inputs are lent for the call; a driver that queues a lent value
   copies it. Lifecycle events (exit, loss, completion) remain
   deliverable even when data traffic is backpressured. If a driver
   is forced to truncate a stream, the stream ends with an explicit
   error — bytes are never silently dropped, because the parser's
   state depends on every byte.

### How rule 6 is built on the Bridge (settled at the 0.6 review)

The pin's Bridge is request/response: the core dispatches a
request and awaits its completion, one dispatch in flight per
Bridge, and a dispatch that passes its deadline kills the driver
and poisons the Bridge until respawn (`lib/nbridge.npk`, dispatch,
D-055 rule 1). A driver therefore cannot send anything the core
did not ask for, and no "wait for the next event" request may
block indefinitely. Rule 6 is built on bounded polling, in this
shape:

- **One host driver process hosts the display and PTY seams** for
  the first slice. The contracts above stay per-seam — operations,
  events and outcomes are unchanged — inside that one process.
- The core polls it with a bounded `next_events(max_wait)`
  request: the driver returns every event pending from either
  seam, in the order observed, or an empty result when `max_wait`
  elapses with nothing pending. An empty result is normal, not an
  error.
- `max_wait` is always strictly less than the dispatch deadline,
  with margin: a poll that ever hit its deadline would kill the
  driver, so the deadline is a backstop the design never touches,
  not a timing mechanism.
- The recording fake (ground rule 5) replays this naturally: one
  recorded stream, chunked by the same polling shape.

Fallback, recorded so the spike can test it if the chosen shape
proves unbuildable on the Bridge as shipped: two core tasks, one
polling each of two Bridges, merged inside the core — which first
requires showing that two dispatches on two Bridges actually run
concurrently in the runtime.

## Seam 1 — Display

*Status: full contract. Expected lifetime: borrowed long-term.*

The display driver owns a window on the host. The core owns the
terminal state and decides what should be visible; the driver draws
what it is given and reports what the user did.

**Core → driver:**

- `open(cols, rows, title) -> Result<DisplayHandle>` — create the
  surface. The size the driver reports back with success is the
  authoritative initial size in cells; if the driver cannot know it
  at open, it must deliver a `Resize` event with the true size
  before the core spawns anything.
- `set_palette(handle, palette)` — supply or replace the palette:
  the indexed colours and the default foreground/background that
  cell colour indices resolve against. *Never fails*; an acceptance
  outcome follows (below).
- `present(handle, frame)` — draw one frame. A frame is: the visible
  rows, each a run of cells; the cursor (cell position, shape,
  visible or not); and a bell flag (the driver may render it as a
  flash or a sound — that choice is the driver's and is not in the
  contract). A cell carries: its **glyph cluster** — a bounded
  sequence of Unicode scalar values (a base plus any combining
  marks), with defined behaviour at the bound; the **column span**
  the cluster occupies (1 or 2), with continuation cells explicit —
  a continuation carries no glyph of its own; foreground and
  background colour, each either an index into the palette the core
  supplied or an RGB triple; and attribute flags (bold, dim, italic,
  underline, blink, reverse, strikethrough). The driver preserves
  spans through shaping and font fallback: how a cluster looks is
  the driver's business, where it fits is the contract's.
- `set_title(handle, title)` — as `present` for outcomes.
- `close(handle)` — release the surface. Idempotent; closing an
  already-closed handle is a no-op. No events for the handle follow
  its close completion.

**Submission outcomes.** `present`, `set_palette` and `set_title`
each produce an acceptance outcome, delivered as an event:
`Accepted`, or `Dropped(reason)` — the request was not applied and
the core may resubmit. The driver retains the most recent accepted
frame; if it needs a frame again (surface re-exposed, redraw), it
asks with a `Redraw` event rather than the core guessing. A stale
or invalid handle has a defined outcome (a `Dropped` with reason),
never silence.

**Driver → core (events):**

- `Key(key, modifiers)` — an abstract key: a named key (Enter,
  Escape, Tab, Backspace, arrows, Home/End, PageUp/PageDown, Insert,
  Delete, function keys F1–F12) or a modified character key.
  Modifiers are a flag set (Shift, Control, Alt, Meta). Host
  keycodes never cross.
- `Text(text)` — committed text input (ordinary printable entry,
  dead-key and IME results, dictation if the host offers it)
  delivered as finished text. **One user action, one route:** a
  printable keystroke arrives as `Text`, never as both a `Key` and
  a `Text`; named and modified keys arrive as `Key`. Composition in
  progress produces no event until it commits. The core therefore
  never has to guess which observation encodes terminal bytes. A
  large paste may arrive as bounded ordered `Paste` fragments with
  explicit start and end instead of one payload (see `Paste`).
- `Mouse(kind, col, row, button, modifiers)` — cell coordinates only;
  kind is press, release, drag, or wheel.
- `Paste(text)` — a paste payload, delivered whole when it fits the
  version's payload bound, otherwise as ordered fragments with
  explicit start/end markers, so the core can apply
  bracketed-paste semantics to the whole logical paste either way.
- `Resize(cols, rows)` — the surface's new size in cells. Sizes are
  positive and within the version's declared bounds.
- `Focus(gained)` — focus entered or left.
- `CloseRequested` — the user asked the host to close the window.
  The core decides what that means (confirm, save, exit); the driver
  does not close on its own.
- `DriverLost` — the driver is gone (crashed, display server gone).
  Delivered at most once, after which the handle is dead. The core's
  response is a clean shutdown, not a recovery attempt.

**Error model.** `open` fails with a reason class: `NoDisplay`
(nothing to draw on), `ResourceExhausted`, `DriverInternal`. After a
successful open, the seam does not fail: problems arrive as outcome
events, and total loss as `DriverLost`.

## Seam 2 — PTY / process

*Status: full contract. Expected lifetime: borrowed first; a native
replacement is plausible and the contract is written so one could
land without the core noticing.*

The driver runs a child process attached to a pseudoterminal. The
core owns everything the bytes mean.

**Operations:**

- `spawn(program, args, env, cols, rows) -> Result<ProcHandle>` —
  start `program`, resolved driver-side (a path, or a name the
  driver searches for; failure to resolve is a spawn failure). The
  environment pairs given are set, overriding any inherited values;
  all other values are inherited from the driver's own environment.
  The terminal type advertised to the child is part of the driver's
  stated configuration, not an accident of the host. The starting
  directory is the driver's own unless a directory is given.
  **A successful spawn guarantees the attachment a shell needs:**
  the requested program itself is running (not an intermediate that
  reports its failure later), its input, output and diagnostics are
  attached to the same interactive terminal, foreground terminal
  semantics are in effect, and the initial cell dimensions were in
  effect before the program started. Anything less is a spawn
  failure and creates no session.
- `write(handle, bytes) -> Result<int64>` — offer bytes to the
  child's input; returns how many were accepted. **Acceptance is a
  prefix, in stream order.** If acceptance is incomplete on a live
  session, a `Writable` event is armed: it will be delivered when
  the driver can accept more, and it cannot be lost before the core
  sees it. A rejected write accepts zero bytes and returns a reason.
  If a fault follows partial acceptance, the accepted count is
  returned and the fault reported explicitly. The core keeps the
  unsent suffix ahead of any newer input or parser replies — byte
  order to the child is the order the core offered it.
- `resize(handle, cols, rows) -> Result<...>` — apply a new terminal
  size. Success means the dimensions are in effect on the terminal
  and observable to the foreground program in the ordinary way.
  Failure reports whether the previous size still holds or the
  terminal has become unavailable. Resizing a retired handle is a
  documented no-op success.
- `signal(handle, sig)` — request an abstract signal (`Hangup`,
  `Interrupt`, `Terminate`) against the session's process group.
  Rejection or non-support on a live session is reported, not
  silent. Ordinary Ctrl-C is not what this is for: it travels as a
  byte through `write`, like all input, and the terminal acts on it.
- `pause(handle)` / `resume(handle)` — stop and restart output
  delivery (flow control). *Never fails.*
- `close(handle)` — end the session. Idempotent; stops new input;
  cancels queued I/O, discarding undelivered output under this
  stated policy: **close discards** — a core that wants the final
  output waits for `OutputEnded` before closing. Close can complete
  while output is paused. Its completion is an observable outcome:
  success means the driver released the terminal and settled cleanup
  of the child it launched; a cleanup failure, or the inability to
  observe completion (driver lost), is reported as the session's
  terminal outcome instead. A session produces exactly one terminal
  outcome, however exit, close and loss race.

**Driver → core (events):**

- `Output(handle, bytes)` — a chunk of the child's output. Chunk
  boundaries carry no meaning.
- `Writable(handle)` — see `write`.
- `Exited(handle, status)` — the child ended; status is `Exited`
  with a code, or `Signalled`. Reported at most once, and it may
  precede the last `Output`: termination and output completion are
  separate observations.
- `OutputEnded(handle, how)` — the output stream is finished, with
  `how` one of: `Normal` (all output delivered; no more can follow),
  `Errored` (the stream ended on a read fault), or `Cancelled`
  (close or driver loss ended it; the exit status may be unknown).
  If output is paused when the child exits, pending bytes stay
  subject to the flow-control bound and are delivered on resume
  before a `Normal` ending.

**Error model.** `spawn` fails with `NotFound`, `NotExecutable`,
`ResourceExhausted`, or `DriverInternal`. `write` to a child that
has exited fails with `NoChild` — a defined error the core treats as
routine during shutdown races, not a surprise. Nothing else fails;
the rest is events and stated outcomes.

## Seam 3 — SSH (placeholder)

*Status: placeholder — shapes only, so later design does not paint
into a corner. Expected lifetime: borrowed very long-term.*

Only the outline is fixed now:

- A connection attempt has an **identity before any decision is
  requested**: `connect(host, port, user)` begins an attempt the
  core can name, and trust and authentication requests are
  correlated to that attempt.
- **Host-key verification is a request the core must answer.** The
  request identifies the endpoint and gives a typed key identity
  (fingerprint with its algorithm, or the encoded public key,
  according to policy). The driver sends no credentials and makes
  no usable session available before the core accepts; rejection
  or cancellation completes the attempt as a failure.
- **Authentication is a conversation, not a credential hand-off.**
  The driver issues correlated prompt requests (password,
  passphrase, challenge questions, identity selection) and the core
  answers them, with an explicit refusal outcome. The driver is
  never handed a credential store to browse.
- **The SSH driver owns protocol negotiation and its transport
  crypto.** The candidate libraries each carry their own backend,
  and nothing surveyed shows one routing its handshake through an
  outside primitive interface. The crypto seam (below) is therefore
  NOT a dependency of this seam; it is the swap point for primitive
  operations Nitty invokes directly. Substituting a borrowed SSH
  engine's internal backend is a separate capability that would
  need its own evidence at the chosen implementation and version.
- Session establishment is staged, and each stage's failure is
  attributable: authentication, channel creation, PTY allocation,
  shell startup. Once a channel is open, its data path is the PTY
  seam's shape (ordered bytes, backpressure, resize) with two
  honest differences: **completion may carry a known exit status,
  an unavailable status, or a transport failure** (a remote end is
  not obliged to send a status), and a **resize outcome distinguishes
  applied from submitted** (a remote resize has no acknowledgment;
  the core learns it was sent, not that it took effect).
- Error classes sketched: `Unreachable`, `AuthRefused`,
  `HostKeyRejected`, `ProtocolError`, `DriverInternal`.

Everything else — port forwarding, agent protocols, jump hosts,
connection sharing — is deliberately undecided and out of the
placeholder.

## Seam 4 — Cryptography (placeholder)

*Status: placeholder. Expected lifetime: borrowed now; the swap
point for an official AILP cryptography port when one exists.*

The contract is a small set of primitives, not a protocol. Its
consumers are operations Nitty invokes directly (the SSH seam
carries its own crypto — see Seam 3); the placeholder exists so
those needs arrive as primitive requests and no library's shapes
leak into the core.

- **Capability query first.** `capabilities()` returns what the
  driver offers, where a capability names an **operation and a
  versioned construction**: defined sizes, encodings, limits and
  key lifecycle — an algorithm label alone ("AES") guarantees
  nothing interoperable. Import and export are advertised as
  separate abilities per key type; a key that can be used is not
  thereby a key that can be exported.
- **Primitives sketched:** random bytes; hashes (named); key
  agreement (named); sign and verify (named key types); AEAD
  encrypt and decrypt (named suites).
- **Keys are opaque handles** (ground rule 3) with a defined
  lifetime and a release operation. Key material crosses the seam
  only through the explicit import/export operations; ordinary
  operations name a handle and never see bytes.
- **Error classes sketched:** `Unsupported` (not in capabilities),
  `BadKey`, `VerifyFailed` (a signature or AEAD check that does not
  pass — a result, not a trap; a failed verification yields no
  unauthenticated plaintext), `DriverInternal`.
- **Replay discipline:** a fake implements this seam with synthetic
  keys, recorded synthetic random outputs and fixture handles.
  Production secrets are never part of a recording.

Algorithm names themselves are not fixed here; they will be fixed
when the seam is written for real (Cycle 4), against whatever the
borrowed library and the eventual official port both offer.

## Seam register

| Seam | Status | Lifetime | Fake-driver duty (0.4) |
| --- | --- | --- | --- |
| Display | full contract | borrowed long-term | replay recorded frames/events |
| PTY/process | full contract | borrowed; native plausible | replay recorded sessions |
| SSH | placeholder | borrowed very long-term | none yet |
| Cryptography | placeholder | borrowed; official-port swap point | none yet |

Two contracts are real now because Cycle 2 needs them. Two are
placeholders on purpose: their shapes are fixed early so the core's
design can leave room, and no more is promised than the shapes.
