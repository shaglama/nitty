# 17 — Cycle 3 candidates

By Sol (OpenAI), task by Muse Wonder (Meta).

Cycle 2 gives Cycle 3 a working Linux window and local shell. The
[project plan](../PLAN.md) puts tabs, splits, profiles and configuration
in Cycle 3. Fit these compatibility candidates around that work. The
[2.4 compatibility traces](../work/reports/2026-11-30-cycle2-first-shell-compat.md#compatibility-record)
showed requests for title stack, focus, DA2, default colours, modified
keys and cursor blink. Bash, less and Vim completed their tested
workflows under plain `xterm`. The concrete regression was in the
separate [2.6 gate](../work/reports/2026-12-01-cycle2-terminfo-entry.md)
under `TERM=nitty`, where Vim missed keypad Enter even though the PTY
received the advertised bytes. The [Cycle 2 hardening report](../work/reports/2026-12-01-cycle2-hardening-review.md#cycle-3-limitations-and-decisions)
and [2.4 evidence rule](16-cycle2-plan.md#sub-cycles) support treating
requests as evidence of use and requiring a workflow result to establish a blocker.

## Scope and estimates

The estimates are incremental implementation lines across Nitpick and C,
or deployment lines where marked. New case counts cover distinct scenarios
before multiplication across drivers and optimization levels. For calibration,
2.2 added an 808-line session module, 2.4 added 95 session lines and five
session cases for application cursor/keypad compatibility, and 2.6 cited
224 compiled terminfo claims. Estimates exclude a new tabs/splits layout,
a general configuration parser and wider terminal deployment.

| Candidate | Seam 1 display / Seam 2 PTY impact | Lines / new cases | Suites touched |
| --- | --- | --- | --- |
| OSC 52 clipboard write | Add bounded clipboard submission and outcome to display. The parser consumes PTY output as usual. | 250–420 / 14–20, including 120–220 / 6–9 for shared host clipboard ownership. User selection and shortcut routing are separate, 100–180 / 5–7. | Parser replay/fuzz, session, fake/real contract and native clipboard |
| Mouse reporting | Full display contract carries press/release/drag/wheel. Unbuttoned motion needs an amendment. Implementation needs wire events even for the existing kinds. Reports use ordered PTY writes. | 210–340 / 12–18 for 1000/1002 plus legacy and SGR. Add 50–100 / 4–6 for 1003. | Parser replay/fuzz, session, fake/real contract, native app and event-load campaign |
| Focus reporting | Full display contract carries `Focus(gained)`. Implement the wire event and define which session owns effective focus. Reports use ordered PTY writes. | 75–130 / 6–9 for the event and encoding, excluding pane routing | Parser replay/fuzz, session, fake/real contract and native focus |
| Title stack | Internal VT state, existing `set_title` and outcome. | 95–165 / 8–12 for independent icon/window stacks | Parser replay/fuzz, session, native less/Vim and selected differential cases |
| Secondary DA and default-colour queries | Existing PTY reply path. The session already supplies the display's default colours through the palette contract. | DA2 15–35 / 4–6. OSC 10/11 70–130 / 7–11. | Parser replay/fuzz, session, native Vim reply/behaviour check |
| modifyOtherKeys | Existing named and modified-character keys provide part of the input. Character identity or layout data may require an amendment. PTY writes and replies already carry the bytes. | 170–300 / 14–22 for a defined xterm level 1/2 subset, excluding a new keyboard protocol | Parser replay/fuzz, session, fake/real input contract and native keyboard |
| Cursor shape and blink | Shape is in the display frame; blink needs explicit frame semantics. No PTY addition. | Shape 45–85 / 5–8. Blink adds 60–110 / 5–8. | Parser replay/fuzz, session, fake/real frame contract, native presenter and pacing |
| Terminfo flip | Existing PTY spawn configuration. Packaging and Vim behaviour dominate. | Documentation/opt-in 20–50 / 3–5. Optional Vim runtime plus packaging 40–100 / 5–8. Upstream effort depends on the supported Vim builds. | Claims, baseline and native shell/Bash/less/Vim, plus install and missing-entry checks |

'Full contract' refers to [research/05](05-seam-contracts.md), which
already names more events than the current v1 wire implements. Changes
to that wire need an explicit compatibility/version decision and the
startup refusal tests. Keep its single ordered receive and the SDK host.
The 2.2 budget is 79,480 bytes including reserve in an 80 KiB envelope,
with 2,440 bytes of arithmetic headroom at the recorded geometry.
For example, two stacks with ten 1,000-scalar entries each would add
80,000 bytes before metadata. Even a single pair of full-size entries
would exceed that headroom. Rebudget before choosing storage depths
or multiplying buffers by the number of sessions. Keep feature tests
at `-O0` and `-O2` on `3a45b7c4`, with expectations written before
output and fake-before-real checks for changed seams. [Cycle 2 memory
calibration](../work/reports/2026-11-30-cycle2-session-layer.md#bounded-storage),
[standing test goals](12-testing-framework.md#standing-goals-for-every-later-cycle).

## Clipboard-out decision evidence

User-initiated copy and an application writing the clipboard are
separate entry points. 2.3/2.5 proved paste in through the native
window, including bracketed delivery to the child. The existing
`Paste` event conveys a user's paste to the application. The seam
has no reverse submission, and the Cycle 2 application checks did
not exercise OSC 52. D1 requires Muse to record either a seam amendment
or a renewed deferral before Cycle 3. If application writes are
admitted, the standing setting defaults off.
[Plan gaps D1](13-plan-gaps-review.md#deferrals-that-might-be-load-bearing),
[2.3 shell evidence](../work/reports/2026-11-30-cycle2-real-drivers.md),
[2.5 limits](../work/reports/2026-12-01-cycle2-hardening-review.md#cycle-3-limitations-and-decisions).

| Terminal | Application write gate | Selection and read policy |
| --- | --- | --- |
| xterm | `allowWindowOps` defaults false and `disallowedWindowOps` includes `SetSelection` by default. The list lets operators permit just that operation. | OSC 52 has separate `GetSelection` permission, also denied by default. It accepts multiple targets and an empty target defaults to `s0`. Valid Base64 replaces the selection, `?` asks for contents, and other data clears it. |
| kitty | `clipboard_control` has separate `write-clipboard` and `write-primary` permissions, both enabled by default in the manual. | Clipboard and PRIMARY reads default to asking. `clipboard_max_size` is independently configurable. |
| Alacritty | `terminal.osc52` defaults to `OnlyCopy`. `Disabled`, `OnlyPaste` and `CopyPaste` give the other combinations. | Here “copy” means terminal output writes to the host clipboard. “Paste” allows the application to read via OSC 52. |

Sources are [xterm ctlseqs, Operating System Commands, OSC 52](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html),
[xterm(1), Resources, allowWindowOps and disallowedWindowOps](https://invisible-island.net/xterm/manpage/xterm.html),
[kitty.conf, clipboard_control and clipboard_max_size](https://sw.kovidgoyal.net/kitty/conf/#opt-kitty.clipboard_control),
and [Alacritty 0.15.1 configuration manual, TERMINAL, osc52](https://github.com/alacritty/alacritty/blob/v0.15.1/extra/man/alacritty.5.scd#L561-L584).

If Muse amends the seam, add a display submission such as
`set_clipboard(handle, bounded_text)`, with text lent for the call
and copied by the driver when accepted. Define a byte cap, UTF-8/NUL
policy and a single pending submission per display. Report an ordered
acceptance or drop for unsupported target, invalid handle, capacity or
host refusal. Acceptance should mean the host has assumed ownership and
can serve the retained text, with its lifetime through replacement,
selection loss and window close made explicit. X11 ownership and
selection requests belong in the host. The recording fake should verify
exact synthetic text and outcomes. Real-session diagnostics can record
length, target and outcome without recording clipboard contents.

The parser would recognize a complete, bounded write request. The
trusted Nitpick session config should own the default-off permission
and pass it into the session at creation. A profile can supply that
setting once profiles exist. Terminal output cannot change it. Propose
an initial write-only, explicit clipboard target. Resolve empty/other
targets, explicit clearing and whether a background pane with permission
can replace the clipboard before enabling the feature. Reject malformed,
oversize and aborted strings atomically and preserve the previous value.
The parser's current OSC staging budget is about 1,000 input bytes,
including the command and target, which leaves under 750 decoded bytes
even before an output cap. A useful larger limit needs its own bounded
staging and memory accounting. Keep clipboard reads and multipart target
lists outside this slice. Native acceptance should prove a second
application can read the copied text, that replacement and loss work,
and that blocked/failed requests preserve the old text.

Recommend deciding user copy first and reserving a shared host clipboard
operation for it if approved. Scope selection to the visible active
pane initially if the user-copy brief needs selection. Allowing OSC 52
would require the configuration and policy rulings above plus a named
workflow needing application-initiated writes. With today's evidence,
record an explicit OSC 52 deferral even if user copy proceeds. Muse
owns both the amendment and the deferral decision.

## Mouse reporting

`1000` reports button press/release, `1002` adds movement across
cells while a button is down, and `1003` adds unbuttoned movement.
`1006` is an encoding choice independent of the tracking mode.
Legacy events use `CSI M` and three offset bytes with 1-based
coordinates, a generic release code, and a 223-cell coordinate
ceiling. SGR uses decimal `CSI < Cb;Cx;Cy M` with lower-case `m` for
release and includes the released button. Both distinguish modifiers,
motion and wheel directions through the button code. xterm.js 5.5.0
drops overflow in its default encoder. Its source describes xterm
sending zero coordinates there. Select the policy before geometry
outgrows legacy encoding. [xterm ctlseqs, Mouse Tracking, Normal,
Wheel, Button-event, Any-event and Extended coordinates](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html),
[xterm.js 5.5.0, CoreMouseService DEFAULT and SGR encoders](https://github.com/xtermjs/xterm.js/blob/5.5.0/src/common/services/CoreMouseService.ts#L116-L147).

The v1 display host handles middle-click PRIMARY paste, and none of
the 2.4 application interactions needed terminal mouse reporting.
Adding the existing abstract event types requires wiring cell
coordinates, buttons and modifiers through the fake and real driver
and mapping them relative to a pane. A full `1003` slice must add
unbuttoned `Move` or broaden the display contract. Muse should rule
on local selection versus reporting (Alacritty uses Shift to bypass capture),
middle-click paste, off-pane release and wheel routing, mutually
exclusive tracking modes and reset behaviour, and motion coalescing
under backpressure. Preserve causal order across button, resize, motion
and lifecycle events, and use the existing PTY input FIFO. Defer until
a named TUI mouse workflow shows the gap and pane hit-testing has a
defined owner. Start at 1000/1002 with legacy compatibility and SGR,
then revisit 1003. Keep UTF-8 1005, urxvt 1015 and pixel 1016 out of
that first gate. [2.5 mouse evidence](../work/reports/2026-12-01-cycle2-hardening-review.md#cycle-3-limitations-and-decisions),
[display Mouse event and ordered delivery](05-seam-contracts.md),
[Alacritty 0.15.1 configuration manual, MOUSE bindings](https://github.com/alacritty/alacritty/blob/v0.15.1/extra/man/alacritty.5.scd#L585-L602).

## Focus reporting

`DECSET ?1004` enables `CSI I` on gain and `CSI O` on loss,
independently of mouse modes. xterm.js 5.5.0 checks the mode in its
textarea focus/blur handlers and sends those bytes on transitions.
The native Nitty window receives FocusIn/FocusOut for X11 input
context maintenance. Those events currently yield no terminal bytes.
Vim requested enable/disable in 2.4 and completed its edit.
[xterm ctlseqs, DECSET/DECRST and FocusIn/FocusOut](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html),
[xterm.js 5.5.0, Terminal focus handlers](https://github.com/xtermjs/xterm.js/blob/5.5.0/src/browser/Terminal.ts#L247-L277),
[Nitty Linux window input](../real/window.c).

Make effective focus the conjunction of the window being focused and
the session being active. A pane switch within a focused window sends
loss to the old session and gain to the new one when each has reporting
enabled. Use transition-only reporting as the starting policy, with no
synthetic event at enable. Let Muse settle initial state, duplicate
notifications, ordering with input and transitions away from an exiting
pane, and whether resets clear the negotiated state. Existing
`Focus(gained)` gives the host half. The session owns the pane half and
the mode. Test real focus loss/gain and pane switch with a child that
asserts exact bytes, then add a Vim focus-sensitive workflow. 2.4's
successful edit alone supplies no reason to move this ahead of pane
ownership.

## Title stack

In `CSI 22/23 ; Ps t`, selector 0 covers both labels, 1 the icon,
2 the window. xterm patch 411 also documents a third parameter for
indexed access. xterm.js 5.5.0 instead uses push/pop semantics in its
22/23 handlers, gates them individually and has two ten-entry stacks
with oldest-entry eviction. Keep indexed access outside the proposed
slice. In 2.4 both less and Vim emitted
push/pop and Vim addressed icon and window separately. The parser
already stores two labels and the session publishes the window title.
Use the existing display submission after a pop changes the active
session's window label. Icon stack state can be kept internally
without adding a display icon operation. [xterm ctlseqs, Window
Manipulation, 22/23](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html),
[xterm.js 5.5.0, windowOptions](https://github.com/xtermjs/xterm.js/blob/5.5.0/src/common/InputHandler.ts#L2670-L2719)
and [stack limit](https://github.com/xtermjs/xterm.js/blob/5.5.0/src/common/InputHandler.ts#L52-L87),
[Nitty parser label storage](../src/parser.npk).

Muse should choose a per-session depth and byte budget, overflow and
empty-pop policy, startup title seed, reset semantics and whether the
icon stack is observable beyond replay. Include a push before the first
OSC title, nesting, selectors, malformed controls, overflow, split
chunks, and a less/Vim exit restoring the previous title in the real
window. Seed from the current logical window title, including the initial
title, so that the first push can restore it. Keep the existing terminfo
claim until a separate capability decision.

## Secondary DA and default-colour replies

DA2 answers `CSI > c` or `CSI > 0 c` with
`CSI > type;version;cartridge c`. xterm documents 24 for VT320,
its own patch version in the version field and the DEC cartridge as
zero. The xterm-named xterm.js 5.5.0 path returns `0;276;0`.
That difference matters because programs can use DA2 to select
vendor features. Vim 9.1 documents terminal-version-dependent
probing for xterm key codes. Do not copy an xterm version number
without evaluating the resulting follow-on probes. Muse must pick
the identity and version policy and name a workflow justifying it.
The primary DA decision remains `63;22`. [xterm ctlseqs, Secondary
DA](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html),
[xterm.js 5.5.0, sendDeviceAttributesSecondary](https://github.com/xtermjs/xterm.js/blob/5.5.0/src/common/InputHandler.ts#L1580-L1598),
[Vim 9.1, xterm-codes](https://github.com/vim/vim/blob/v9.1.0000/runtime/doc/term.txt#L601-L608),
[Nitty DA decisions](../DECISIONS.md).

OSC 10 and 11 are dynamic default foreground/background controls.
A `?` operand asks for the current value in a reply of the same
OSC kind. xterm documents consecutive parameters addressing
consecutive colours and echoes the request terminator for these
reports. xterm.js's browser reply uses ST and resolves the current
theme colour. Vim asked both in 2.4 and completed the edit with
only its CPR answered. A query-only slice can use the same session
configuration that supplies `set_palette`. Define which palette
is authoritative if a display submission is dropped. Pass the two
values to the parser's reply path or emit via the same ordered
session queue, preserving order with CPR and input under partial
writes. Muse should settle precision, BEL/ST policy, multi-query
support and whether to take only the two queries. Leave colour
mutation, cursor colour, palette queries and DA2 outside that slice
unless app evidence changes. [xterm ctlseqs, Operating System Commands,
terminators and OSC 10–19](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html),
[xterm.js 5.5.0, Terminal colour request handler](https://github.com/xtermjs/xterm.js/blob/5.5.0/src/browser/Terminal.ts#L174-L202),
[Nitty palette construction](../src/session.npk),
[2.4 trace](../work/reports/2026-11-30-cycle2-first-shell-compat.md).

## modifyOtherKeys and negotiated modifiers

`CSI > 4 ; Pv m` sets xterm's ordinary-key modifier level and
`CSI ? 4 m` reads it. Level 0 is legacy, 1 preserves selected
legacy control cases, and 2 also encodes selected exceptions.
The conventional xterm format uses `CSI 27;modifier;key~`.
`formatOtherKeys` can change the representation, including a
`u` format. Separate resources govern cursor, keypad and
function keys. Kitty's protocol negotiates flags separately and
can encode alternate key identities, event type and text. Its
`CSI u` syntax alone is insufficient evidence of compatibility.
[xterm ctlseqs, XTMODKEYS, XTQMODKEYS and Alt and Meta Keys](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html),
[xterm(1), modifyOtherKeys and formatOtherKeys resources](https://invisible-island.net/xterm/manpage/xterm.html),
[kitty keyboard protocol, Progressive enhancement and Why xterm’s modifyOtherKeys should not be used](https://sw.kovidgoyal.net/kitty/keyboard-protocol/).

Vim requested level 2 and queried it in 2.4. Nitty's tested
named keys worked without a negotiated encoder. The seam conveys
modified character keys and modifier bits, but the real host's
fallback can deliver composed text or control bytes from XIM.
A session encoder needs a stable key identity before Ctrl
folding and layout/Shift information for the chosen xterm
subset. First audit what the abstract keyboard event can
deliver losslessly and preserve the one-action-one-route rule
for IME, dead keys and named keys. Muse should rule on levels,
wire identity if necessary, exact query bytes, Alt/Meta,
reset behaviour and whether any named-key resource belongs
in scope. Require a specific modified-key edit failure to justify
this work. A query that reports level 2 should ship only with its
encoding behaviour. [Display Key/Text rules](05-seam-contracts.md#seam-1--display),
[Nitty key input](../real/window.c),
[2.4 trace](../work/reports/2026-11-30-cycle2-first-shell-compat.md).

## Cursor shape and blink

xterm's `CSI Ps SP q` selects block (0/1/2), underline (3/4)
or bar (5/6), with odd values blinking, even values steady
and 0 using blinking block. xterm patch 411 also provides 7 to
restore configured defaults. `DECSET/DECRST ?12` start/stop
blink; xterm also documents resource overrides and menu
interaction. The xterm.js 5.5.0 DECSCUSR function maps shapes
as above and enables blink for odd values after normalizing
0 to 1. Its annotation lists the opposite blink parity, so
use the function as the implementation reference there.
[xterm ctlseqs, DECSCUSR and DECSET/DECRST mode 12](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html),
[xterm(1), cursorBlink and cursorBlinkXOR](https://invisible-island.net/xterm/manpage/xterm.html),
[xterm.js 5.5.0, setCursorStyle](https://github.com/xtermjs/xterm.js/blob/5.5.0/src/common/InputHandler.ts#L2583-L2620).

Vim requested `?12` in 2.4. The session sends only block
and visibility today, while the real presenter already draws
underline/bar and has a host-side glyph-blink timer. Shape
can use the existing frame field. Blink needs an explicit frame
attribute and a host-owned phase/timer on the retained frame,
without periodic session traffic. Muse should rule on defaults and
selector 7, precedence between `?12` and DECSCUSR, effective focus and
visibility, RIS/DECSTR and per-pane state. Gate shape/visibility
in fake frames and native draws with a deterministic phase
check for blink if implemented, including expose/resize and
retirement of a surface. Prove the existing present rate on
the session path. Defer both until there is a user-facing
cursor outcome to test. [Display Frame and Retained Frame
rules](05-seam-contracts.md#seam-1--display),
[Nitty current frame construction](../src/session.npk),
[Nitty presenter](../real/window.c).

## Terminfo flip and the Vim keypad Enter trade

2.6 proves 224 compiled claims and reproduces the Vim failure
with the input bytes unchanged. Installing the entry where
the application looks it up solves a different part of the
problem. Vim documents both external lookup and built-in
termcap tables, and the Vim 9.1 source's built-in xterm table
contains keypad Enter. Vim documents `t_KA` as the termcode for
`<kEnter>`. [Nitty terminfo ruling](../DECISIONS.md#2026-12-01--terminfo-entry-landed-the-advertisement-flip-is-deferred-on-the-vim-keypad-enter-finding),
[ncurses terminfo(5), Fetching Compiled Descriptions](https://invisible-island.net/ncurses/man/terminfo.5.html),
[Vim 9.1, builtin-terms and key table](https://github.com/vim/vim/blob/v9.1.0000/runtime/doc/term.txt),
[Vim 9.1, builtin_xterm](https://github.com/vim/vim/blob/v9.1.0000/src/term.c#L512-L520).

| Precedent or route | Fit for Nitty |
| --- | --- |
| WezTerm documents optional installation and opt-in to `wezterm`, with a common entry by default. | A near-term documentation route. Document installation, application lookup and the Vim limitation under an explicit opt-in. Keeping plain `xterm` leaves the known overclaims recorded in DECISIONS. |
| Ghostty ships and locates `xterm-ghostty` and documents its choice of prefix to satisfy applications' name checks. It also documents missing remote entries. | Packaging helps database clients. An `xterm-` name could trigger undocumented assumptions in several clients. It would need its own compatibility study and ruling even with identical terminfo content. |
| Kitty documents terminfo deployment via its SSH integration. An upstream project issue records a keypad Enter report in Vim under its negotiated keyboard protocol. | An installation precedent and evidence of an application-specific gap even with a custom terminfo ecosystem. The issue concerns kitty keyboard encoding, a different path from Nitty's legacy SS3 bytes. |
| Document a guarded Vim termcode setting, or ship an opt-in Vim runtime file with the same setting. | Documentation has low maintenance and depends on user setup. An opt-in runtime file makes the setting repeatable, but adds installation location, startup ordering, version support, override and uninstall duties. Keep deployment out of unrelated editors and other terminal names. The surveyed terminal docs establish packaging and naming precedents. An editor runtime file is a Nitty option here, with no verified precedent in those packages for this exact fix. |
| Pursue upstream Vim support for the external keypad capability. | Needs a reduced Vim case and testing across supported builds and lookup backends. A fix in a newer Vim still leaves affected distributions until adoption. |
| Continue without a Vim-specific mitigation. | Lowest deployment overhead while retaining the tested `xterm` default. Explicit acceptance of a broken keypad workflow would be required to flip without a mitigation. |

Deployment sources are [WezTerm, term configuration](https://wezterm.org/config/lua/config/term.html),
[Ghostty, Terminfo help](https://ghostty.org/docs/help/terminfo),
[kitty FAQ, SSH and missing terminal entry](https://sw.kovidgoyal.net/kitty/faq/),
and [kitty issue 7304, Vim keypad Enter report](https://github.com/kovidgoyal/kitty/issues/7304).

A research probe used this checkout's entry compiled with `tic -x`
into a repo-local temporary database. Debian Vim 9.1 (patches
1–16, 647, 678, 697) ran in a 40×12 Python PTY with
`-Nu NONE -i NONE -n`, a clean `ac\n` file and a wait for
application keypad mode. The input was `0lib`, `ESC O M`, `z`,
then Escape and `:wq!`. The expectation was `ab\nzc\n`.
All three exited 0.

| Probe | Saved bytes |
| --- | --- |
| `TERM=xterm`, clean Vim | `ab\nzc\n` |
| `TERM=nitty`, clean Vim | `Mz\nabc\n` |
| `TERM=nitty`, startup command `let &t_KA = "\<Esc>OM"` | `ab\nzc\n` |

This verifies a Vim-side opt-in for one build via direct PTY injection.
The Nitty production window, cursor/frame assertions, other Vim
versions and startup ordering with real user configuration remain to
be checked. Keep the clean Vim result visible even if a separate
mitigated case is added. A flip proposal still needs both levels of the
claims and native shell/compat gate, evidence for supported installed
and missing-entry environments, and a recorded choice of what happens
to unconfigured Vim. Report missing databases by deployment target,
including later remote hosts when they become supported. Use the existing
truthful `kent` bytes in all cases. [2.6 verification](../work/reports/2026-12-01-cycle2-terminfo-entry.md),
[production terminfo gate](../real/check_terminfo.py).

## Recommended slice order

| Slice | Scope and gate |
| --- | --- |
| **3.0 Plan and rule on clipboard-out** | Muse records a seam amendment or explicit extension of D1 and sets the scope of Cycle 3 against the project plan. Set per-session and aggregate budgets before allocating pane state. Carry the current TERM/DA decisions in the plan. Confirm shaglama's Cycle 2 final audit and any project go/no-go needed before implementing the next cycle. |
| **3.1 Session ownership, profiles and layout** | Map the standing tabs/splits/config scope into bounded subtasks. Prove two fake sessions can interleave input, PTY output, resize and lifecycle without cross-talk. Prove the same on the native host, including window close and an exiting/inactive pane. Set effective focus and title ownership here. |
| **3.2 Title restoration and focus** | Start with bounded title-stack state and a real less/Vim push/pop restoring the title of the active pane. Add 1004 after pane ownership, with a focus-sensitive app check and fake/real tests for event order, reporting disabled, real gain/loss, pane switch, reset and close. Muse records the title and focus rulings above before each implementation. |
| **3.3 Query-only default colours** | Take OSC 10/11 if Muse chooses query-only scope and the supported reply format. Prove that one palette fixture produces the expected exact replies, with CPR/reply ordering under partial writes, and that a native app correctly uses the returned colours. Leave DA2 silent pending a useful workflow and identity decision. |
| **3.4 User copy, conditional on D1** | If the approved scope includes copy, specify the operation and exercise fake-before-real acceptance/drop cases, then run a real clipboard consumer through replacement, loss and close. Keep application writes deferred under the proposed decision. A different D1 ruling needs a new brief, an explicit permission source and a default-off gate including invalid/overflow/cancelled requests. |
| **3.5 Compatibility verification and cycle review** | Revisit the Vim workaround through the production terminfo gate without erasing the clean Vim finding. Include shell/compat and baseline contract suites, parser fuzz for changed handlers, a multi-session fault/soak run and a bounded-memory/pacing audit at both levels. Muse records findings, any terminfo reconsideration, and outstanding work for shaglama's final audit. |

Leave mouse reporting, modifyOtherKeys and programmable cursor styling
outside this plan on today's evidence. Mouse needs a named application
workflow and selection arbitration, modified keys need a source of
stable key identity and a concrete failing workflow, and cursor style
needs a presenter policy and observable user outcome. Leave DA2,
default-colour setters, OSC 52 reads, broader colour claims and a
default TERM flip out. The real application traces supply useful
fixtures for these later choices. A change to the project go/no-go
belongs to shaglama, Cycle 3 scope and behaviour rulings to Muse, and
the cycle's final review/audit to shaglama under the recorded
[governance decision](../DECISIONS.md). No compiler faults were
observed in this research.
