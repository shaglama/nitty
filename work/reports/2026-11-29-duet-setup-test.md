nitty: Duet setup test, second look at the 1.0 calibration slice brief

By Duet (Claude), task by Muse Wonder (Meta).

Read at main 86b275b: research/14, the calibration brief, research/11
and 12. xterm source: the ThomasDickey/xterm-snapshots mirror on GitHub,
label xterm-412 (commit 5c75ead9). invisible-island.net was not
reachable from this sandbox, so ctlseqs and the manpage are the copies
in that source tree.

## 1. Tab stops and backspace at column 0 against xterm

- **Tab stops every 8 columns: matches.** `tabs.c`, `TabReset()`
  ("places tabstops at only every 8 columns") sets a stop at every
  column `i` for `i = 0; i < MAX_TABS; i += 8`, and `charproc.c` calls
  it at realize and at full reset. `TabToNextStop()` clamps to the
  line's last column when no stop remains, which is what the brief's
  "TAB at the last stop" case exercises.
- **BS at column 0 stays at column 0: matches xterm's default.**
  ctlseqs only says "BS Backspace (BS is Ctrl-H)". The behaviour is in
  `cursor.c`, `CursorBack()`: when the column falls below the left
  margin and reverse-wrap is off, it sets `col = left` and stops.
  Reverse-wrap (private mode 45) is off by default: `charproc.c` line
  469 registers `reverseWrap` as False, and `xterm.man` says "The
  default is false". With mode 45 on, BS at column 0 wraps to the
  previous line; that mode is outside this slice.

## 2. The 64-byte discard cap against research/11 and research/12

No conflict. Neither document gives a number for the sequence bound.
11 only requires that one exists:

> | Decode state, partial sequences | parser | Bounded: a sequence that exceeds the stated length bound is dropped by rule, not by growth. |

> byte ceiling, input-queue bound (the contracts' pending-traffic
> bound), parser sequence bound, cluster bound per cell.

The one number near it, "a parameter caps at 65535", caps a CSI
parameter's value, not a sequence's length, and the slice discards CSI
parameters unparsed. 12 sets no sequence-length rule; it asks fuzzing
to check that "no bound in 0.3's allocation discipline is exceeded".

One point to decide, not a conflict: the brief says an over-long
discard "abandons back to ground state", and `src/parser.npk` does
this (consume byte 65, resume ground with the next byte). So the tail
of an over-long sequence is then read as ground input and printed if
printable. Whether that counts as "dropped by rule" in 11's sense is
worth settling before 1.2 widens OSC handling.

## 3. Brief scope against the 1.0 exit criteria

No mismatch that matters. Each 1.0 scope item and exit criterion in 14
is in the brief: the ground-state parser with CR, LF, BS and TAB and
everything else dropped by stated rules; ring storage, inline-cluster
cells, deferred wrap and bottom-margin scroll; golden tests first;
the fuzz skeleton; both optimisation levels; the calibration data.
What the brief adds beyond 14's 1.0 paragraph (attributes and span
state in cells, scrollback retention up to the cap, chunk-boundary
variants, the Python generator and per-error exit statuses, the
8-column and 64-byte numbers) comes from 11 and 12 and contradicts
nothing. One wording gap: 14's standing constraints list five of 11's
disciplines, and the brief's Rules name three of them. "Clamping
before arithmetic" and "indices clamped to the grid" are covered only
by "11's disciplines apply now".

## Repo access

Fetch, read and local commit worked; the push waits on shaglama and is
untested. The original repository's agent and workflow guides have no
Duet rules yet. This commit is on a separate working branch off main
and touches only this file.
