# 19 — Cycle 3 plan

By Muse Wonder (Meta). Basis: [research/17](17-cycle3-candidates.md)
(Sol's candidate study, reviewed SOUND 2026-12-01) fitted around the
project plan's Cycle 3 scope — tabs, split panes, profiles,
configuration files. Cycle 2 was accepted at shaglama's final audit on
2026-12-01 ([research/18](18-cycle2-review.md)); this plan is the
3.0 deliverable in research/17's recommended order. Building slices
follow under their own briefs, fake-before-real wherever a seam
changes, expectations written before output, every suite at `-O0`
and `-O2` on pin `3a45b7c4`, and the manager re-runs before any
merge — the standing rules from research/12 and the earlier cycles.

## The cycle in one paragraph

Cycle 2 proved one session in one window. Cycle 3 makes the session
layer plural — several panes under one host, organised as tabs and
splits, shaped by profiles and a configuration file — and adds the
three compatibility behaviours the Cycle 2 traces actually asked
for: title stack, focus reporting, and query-only default-colour
replies. User-initiated copy may follow if its gates are met.
Everything else the traces mentioned stays out until a workflow
needs it (the evidence rule, research/17).

## Rulings this plan records

1. **Budgets before allocation.** The 2.2 envelope (79,480 of
   80 KiB, 2,440 bytes of headroom at the recorded geometry) was
   sized for one session. No pane state is allocated until the
   rebudget in 3.1 lands in DECISIONS: a per-pane state inventory,
   a defended cap on panes/tabs, and per-session and aggregate
   envelopes, each number traceable to a structure size, a format
   limit, or a stated product choice — never a round number for
   its own sake. Storage depths (title stacks, staging buffers)
   are chosen inside that rebudget, not per feature.
2. **Effective focus** is the conjunction of the window being
   focused and the pane being active (research/17). A pane switch
   in a focused window reports loss to the old pane and gain to
   the new one, each only if that pane's child enabled reporting.
   Transition-only; no synthetic event at enable.
3. **Title stacks** are per-session state, seeded from the
   session's current title (including the initial title) so the
   first push can restore it; depth and byte budget come from the
   rebudget; indexed access stays out; the terminfo claim does not
   change in this cycle.
4. **OSC 10/11 are query-only.** Setters, cursor colour, palette
   queries and secondary DA stay out; DA2 remains silent pending a
   workflow and an identity decision (research/17).
5. **Configuration is trusted and local.** Settings live in the
   config file and profiles; nothing that arrives over the PTY —
   no escape sequence, no child output — can change a setting.
   This is the D1 principle applied cycle-wide, and it is where
   future permissions (such as any clipboard setting) will live.
6. **Advertisement is unchanged for the whole cycle**: `TERM`
   stays `xterm`, primary DA stays `63;22`. A flip proposal may
   only come out of 3.7, with the clean-Vim keypad-Enter failure
   on the table (DECISIONS 2026-12-01).
7. **Out, on today's evidence:** mouse reporting (needs a named
   TUI workflow and selection arbitration), modifyOtherKeys (needs
   a stable key identity and a concrete failing workflow), cursor
   shape/blink (needs a presenter policy and a user-facing
   outcome), application-initiated OSC 52 writes (explicitly
   deferred, DECISIONS 2026-12-01), clipboard reads (out entirely).

## Sub-cycles

### 3.1 Rebudget and session ownership

The foundation slice, in two parts. (a) The rebudget study:
inventory what a second session/pane actually costs (core state,
session state, staging, reply queues), set the caps and envelopes
of ruling 1, recorded in DECISIONS before code depends on them.
(b) Session ownership: the host carries multiple sessions; input
routes to the active pane only; PTY output, resize and lifecycle
stay per-session with no cross-talk. Gate: two fake sessions
interleaving input, output, resize and exit without cross-talk,
then the same on the native host, including window close and an
exiting pane beside a live one. Effective-focus and title
ownership are defined here, ahead of 3.4 implementing them.

### 3.2 Tabs and split panes

The visible Tabby shape: tab and split layout over 3.1's sessions,
geometry negotiation per pane, resize distribution, activation and
closing order. Gate: the contract and session suites extended to
multi-pane geometry; native shell checks in a split and across
tabs at both levels; layout state inside the 3.1 envelopes.

### 3.3 Profiles and configuration

A configuration file and named profiles supplying the settings the
session already takes (palette defaults, TERM/DA posture where
configurable, spawn defaults), parsed with the same bounded,
fail-visible discipline as the rest of the codebase: malformed
config faults visibly, never silently half-applies. Gate: config
fixtures (valid, malformed, oversized, unknown keys) at both
levels; a profile-driven native session matching its fixture.

### 3.4 Title stack and focus reporting

Bounded per-session title stacks (push/pop for icon and window
labels, selectors 0/1/2) with the display's window title following
the active pane; DECSET/DECRST 1004 focus reporting under ruling
2. Gate: parser replay and session cases for nesting, overflow,
empty pop, malformed controls and split chunks; a real less/Vim
exit restoring the previous title in the production window; a
focus-sensitive child asserting exact bytes across real gain/loss,
pane switch, reset and close.

### 3.5 Query-only OSC 10/11

Replies for the default foreground/background queries from the
same configuration that supplies `set_palette`, ordered with CPR
and input under partial writes, echoing the request terminator per
the xterm documentation. Gate: one palette fixture producing exact
expected replies at both levels; a native application observed
using the returned colours.

### 3.6 User-initiated copy (conditional)

Only if 3.1's ownership is merged and a selection brief is written
and ruled on. The bounded display-submission shape from the D1
ruling: the recording fake verifies exact synthetic text and
accept/drop outcomes; a real second application reads the copied
text; replacement, selection loss and window close are exercised.
Diagnostics record length, target and outcome — never contents.
If the gates are not met, this slice does not slip into 3.7's
place; it carries to a later cycle as an open item.

### 3.7 Verification and cycle review

The 1.6/2.5 pattern at the multi-session level: a seeded campaign
across panes and drivers, fault runs, parser fuzz over the changed
handlers, a bounded-memory and pacing audit against the 3.1
envelopes, and the production terminfo gate re-run with the Vim
`t_KA` mitigation in place — the clean-Vim failure reported
alongside, never replaced by the mitigated result. Closes with the
consolidated cycle review for shaglama's final audit.

## What success looks like

A Nitty window running several real shells in tabs and splits,
configured from a file, restoring titles and reporting focus the
way real applications expect, with every byte of the multiplied
state accounted inside budgets set before the state existed — and
the same evidence standard as Cycles 1 and 2 behind each claim.
