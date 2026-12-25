# Cycle 2.6 — a Nitty terminfo entry, with its capability gate

Worker: Sol. Base: current main of the original repository. Pin: `3a45b7c4`
unchanged. This task follows 2.5; it is the terminfo task queued by the
2026-12-01 ruling in `nitty/DECISIONS.md`. Read that ruling first — this
brief carries it out; where the two differ, the ruling wins and the
difference is reported, not silently resolved.

## Why

Nitty still advertises plain `xterm` (TERM) with DA `63;22`, and even
plain xterm's installed entry claims capabilities the terminal does not
have. The ruling: author a conservative Nitty entry that claims only
what is verified, rather than adopting an existing entry. The
advertisement does **not** change in this task — TERM stays `xterm`
and DA stays `63;22` in the shipped host. This task delivers the entry,
the gate that earns it, and the evidence; the flip is a separate
manager decision after review.

## The entry

Author the terminfo source at `nitty/real/nitty.terminfo` (tic source,
compiled with `tic` as part of the gate). Name the entry `nitty`
(plus a `nitty-256color` variant only if the evidence below supports
the colour claim for it — see the colour line). Claim only the
verified subset:

- cursor addressing, erase and the SGR subset the core implements and
  the goldens prove;
- colours: 8 ANSI colours with reset (the ruling's line). The core's
  256-colour and direct-colour setting has golden evidence from
  Cycle 1 — if you judge the evidence earns a wider claim, present it
  in the report as a recommendation with the cases named; do not widen
  the entry's claim on your own;
- insert/delete line and character, scrolling region, tab stops — the
  tested subset;
- alternate screen: the 1049 smcup/rmcup pair as the session uses it;
- key strings: smkx/rmkx and the key capabilities for exactly the
  strings the 2.4 session encoder emits (normal and application
  cursor/keypad, F1–F12, Backtab, the modified keys the encoder
  produces) — no key the encoder cannot produce;
- bracketed paste markers, as the core and session handle them.

Explicitly OUT (no capability strings for these, even where a stock
entry would carry them): title stack, mouse reporting, focus
reporting, printer, palette setting, left/right margins, negotiated
modifiers (modifyOtherKeys), DA2/OSC 10/11 replies. The 2.5 Cycle 3
limitations list is the reference for what stays out and why.

## The capability gate (research/12)

research/12's rule: a name is a promise — advertise only what the
parser demonstrably covers. Build the gate as
`nitty/real/check_terminfo.py`:

1. Compile the entry with `tic` into a scratch terminfo database.
2. For **every** capability the entry claims, the gate checks the
   claim against a claim→evidence manifest kept beside the entry:
   each claim names the golden, suite case, campaign phase or native
   check that proves it. A claim with no evidence fails the gate.
   A capability the manifest covers but the entry omits is reported,
   not failed (the entry may grow by ruling later).
3. Run the production host under the new TERM: the shell check and
   the compatibility trio (bash, less, vim) with `TERM=nitty` and the
   scratch database, at both levels, with the 2.5 hardened timing.
   All assertions unchanged.
4. The fake/real contract gates, the session suite and the Cycle 1
   default suite stay green unchanged (no production code is expected
   to change in this task; if the gate exposes a genuine defect, stop
   and report it as a finding — do not fix the core inside this task).

State in the report, for the manager's flip decision: where the entry
must be installed for applications to find it (the host's environment
for the child, e.g. TERMINFO dirs), and anything that would still be
missing on a machine without the entry installed.

## Report

`nitty/work/reports/2026-12-01-cycle2-terminfo-entry.md`, the usual
shape: the entry's claim list with its evidence, the gate's results,
the compat evidence under the new TERM, anything claimed by stock
xterm that this entry deliberately drops, and the colour
recommendation if you make one. No compiler faults expected; record
any if observed.
