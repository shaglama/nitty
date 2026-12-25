# Nitty — Cycle 0 plan review (0.5): gaps, assumptions, accepted risks

By Muse Wonder (Meta), 2026-11-29.

A deliberate pass over everything Cycle 0 produced (00–12, PLAN,
DECISIONS), looking for three things: assumptions that might be
false, deferrals that might be load-bearing, and anything that
could force a nuke-and-retry if discovered late. Each finding has
a disposition: **fixed** (the plan or a document changed),
**decided** (a ruling logged in DECISIONS.md), or **accepted**
(a named risk we carry knowingly).

## Assumptions that might be false

**A1. The driver mechanism works at GUI scale. (Accepted, with a
mitigation step.)** The Bridge/driver model is proven at yardstick
scale — small guests passing a C-interface test — not with a GUI
driver pumping frames and input at interactive rates. Cycle 2
rests on it. The landscape doc named this on day one and it is
still true. *Mitigation, now in PLAN Cycle 2:* the cycle opens
with a driver spike — a window, frames presented at rate, input
echoed — before any core integration. If the spike fails, we learn
it in days, and the seam contracts survive regardless: a different
driver strategy still answers to 05.

**A2. One serial event receive can cover a GUI loop and a PTY.
(Settled at the 0.6 review; the spike now measures it.)** The 0.6
review established from the pin's Bridge source what this pass
could only suspect: the Bridge is request/response, one dispatch
in flight, and a missed deadline kills the driver — so rule 6 is
built on bounded polling, in the shape now written into 05 (one
host driver process for both seams, a `next_events(max_wait)`
poll, the deadline as an untouched backstop). What remains for
the spike is performance, and its pass criteria now say so:
idle CPU, key-to-echo latency, and throughput during a large
`cat` — the three things polling trades away.

**A3. The language at a future pin expresses this core comfortably.
(Accepted.)** Cycle 1 is the largest Nitpick program this plan
attempts, in a young language whose pin keeps moving and whose
documented surface the lab repeatedly finds partially unshipped
(no collections module, the `--extra-picky` catalogue;
`npkg` was struck from this list at the 0.6 review — it is built
by a separate documented step the lab's pin subset doesn't
perform, which is a different thing from unshipped).
The plan's mitigations stand — conservative feature footprint,
everything pinned, tests as the drift alarm — and 10's capability
map means the core's needs are known to be met at today's pin. One
addition: Cycle 1 planning starts with a small vertical slice of
the parser (one state family end to end) to calibrate size and
friction before the full build is planned.

**A4. Full frames will keep up with fast output. (Accepted, with a
Cycle 2 duty.)** The display contract presents complete frames;
damage tracking is internal. A `cat` of a large file could make
the core present far more frames than any display needs. The
contract already lets a driver drop frames, but the core's own
policy is unstated. *Duty assigned to Cycle 2:* the frame builder
coalesces — at most one present per event batch, however much
arrived in it — and caps presenting at 60 a second (added at the
0.6 review, and now stated in 11), so a large `cat` is
parse-bound, not present-bound.

## Deferrals that might be load-bearing

**D1. Clipboard-out. (Accepted for Cycle 2; deadline set.)** The
display contract carries paste in but no copy out. For the Cycle 2
slice — whose purpose is proving seams — that is a stated
non-goal. For anything a person would actually use, a terminal
without copy is broken. **Deadline: resolved before Cycle 3**,
either by a contract amendment adding a clipboard operation or by
an explicit decision to keep it out longer, logged either way.
And when the contract grows (0.6 review note): OSC 52 — an
application setting the clipboard — is the security-sensitive
half, and stays behind a setting, off by default.

**D2. Unicode width policy. (Decided — baseline now.)** 0.3 and
0.4 left the width policy open, gated as an input to Cycle 1. On
inspection it is more load-bearing than that framing suggested:
the grid stores spans from its first day, so the common cases
cannot wait. **Baseline decided** (DECISIONS.md, 2026-11-29):
East Asian Wide and Fullwidth occupy 2 columns; combining marks
occupy 0 and attach to the preceding base; ambiguous-width
characters occupy 1. This is the xterm-compatible baseline. What
stays exploratory, per 0.4's gate: emoji presentation sequences
and any locale variant of ambiguous width.

**D3. The recording fake driver is unbuilt work the plan forgot to
schedule. (Fixed.)** 0.4's "fake before real" goal makes the fake
a gate for trusting any real driver, but PLAN's Cycle 2 never
listed building it. PLAN now does.

**D4. GUI toolkit unchosen. (Accepted, with a decision point.)**
The choice is the manager's (DECISIONS, 2026-11-28) and remains
open. It is not free-floating: the display contract's single-route
rule for text input (one user action arrives as *either* a key or
committed text, never both) depends on what the toolkit can
deliver, and toolkits differ there. **Decision point: Cycle 2
planning**, where the toolkit is chosen and that contract clause
is validated against it first — before the driver grows around an
assumption the toolkit can't keep.

**D5. The advertised terminal type. (Decided; qualified at the
0.6 review.)** Spawn leaves the terminal type to driver
configuration, but nothing said what the value should be. A
custom type would have no terminfo entries anywhere and every
application would fall back badly. **Ruled: Nitty advertises
`xterm-256color`** — the parser's behavioural target is xterm's
anyway, so the advertisement is honest *once the parser covers
what the name promises*. 12 now carries the implied capabilities
as golden cases; the slice advertises the full name when they
pass, and the spike may use plain `xterm` meanwhile.

## Smaller items, recorded so they are not rediscovered

- Scrollback eviction order is now stated where it was implicit:
  oldest rows first, and eviction never touches live screen rows
  (0.3 already implied this; Cycle 1's grid work should treat it
  as a requirement).
- Known divergence points between ECMA-48/xterm documentation and
  xterm.js behaviour are not catalogued anywhere. The corpus
  manifest's standards-vs-compatibility labelling is the standing
  mitigation; Cycle 1 will accumulate the actual list case by case.
- Cycle 1's code size is unestimated. A3's vertical slice is the
  calibration step; no number is promised before it.

## What would force a nuke-and-retry — and why we think nothing here does

The honest candidates were A1 (the driver mechanism) and the
screen model. A1's failure would cost the driver layer, not the
core: the contracts are the firewall, and they were written and
reviewed for exactly that. The screen model (one bounded ring) is
the deepest commitment in the core; if it proved wrong, the grid
module is one module, behind the frame builder and the parser's
operation interface — painful, not fatal. Everything else found in
this pass was a schedule gap, an unstated policy, or a decision
that simply hadn't been taken yet. Those are fixed, decided, or
accepted above.
