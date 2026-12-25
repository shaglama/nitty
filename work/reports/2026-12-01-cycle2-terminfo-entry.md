Add Nitty terminfo and record a Vim keypad Enter compatibility finding

By Sol (OpenAI), task by Muse Wonder (Meta).

## Candidate and claim evidence

`nitty/real/nitty.terminfo` defines one eight-colour `nitty` entry. The
production PTY still sets `TERM=xterm` and the core's primary DA is
`63;22`. The existing goldens serve as baselines.
The brief and the 2026-12-01 ruling agree on the scope and flip conditions.

`nitty/real/terminfo-evidence.tsv` lists every compiled capability, its
exact value and its proving case. This is the claim list for review.

| Claims | Evidence |
| --- | --- |
| Automatic margin handling, CR, tab width and HT | Byte goldens for deferred wrap, CR cancelling pending wrap, and the next tab stop. A new right-margin LF replay proves `xenl`. Bash/Readline also uses this flag. The first candidate omitted it and Readline inserted a CR/LF into its startup prompt at eight columns. |
| CUP, Home, HPA, VPA and relative cursor movement | The CUP/HVP, cursor defaults and clipping, and origin-relative VPA goldens. |
| Clear, ED, EL, ECH and background-colour erase | The new home-and-clear replay, ED and EL goldens, and the wide-cell ECH replay. |
| Bold, dim, reverse/standout, underline, italic and SGR reset | The SGR set and partial resets golden. Standout uses reverse video. |
| Eight foregrounds and backgrounds, 64 combinations, and reset | A new golden checks cell attributes for all 64 combinations and default output after `CSI 39;49 m`. |
| Character and line edits, scroll region, index/reverse index, NEL and tab editing | The ICH/DCH, IL/DL/SD, partial-region SU, IND/RI/NEL and HTS/TBC/CBT parser goldens. |
| 1049 alternate screen and paired keypad/cursor modes | The 1049 clear-and-restore golden and session `input-mode-batch`, which writes normal and application bytes on either side of the paired `smkx` and `rmkx`. |
| Cursor and editing keys, keypad and F1–F12, Backtab and Backspace | `cursor-modes`, `keypad-modes`, `named-keys` and the new Backspace case check PTY writes. The standard cursor capabilities describe the application strings after `smkx`. The cursor and keypad checks also cover their normal-mode strings. |
| Modified cursor, editing and function keys | New explicit PTY-write cases cover all declared combinations, using ncurses's xterm names. `kf13` through `kf63` describe modifier combinations of physical F1–F12. Shift+Insert is a host paste binding. Combinations with no corresponding ncurses name in this entry have no claim. |
| Bracketed paste | `fragmented-paste` checks enable and both markers across chunks. The new disable case verifies the next paste is unframed. |

The gate runs `tic -x` into a private scratch database and reads the compiled
entry with `infocmp -1x`. It rejects unknown capabilities, changed values,
and references to missing cases. Advertised key strings must appear in
their session case's expected PTY writes. The gate reports evidence-backed
omissions, currently `E3`, `sc` and `rc`. A scratch mutation exercise
confirmed rejection of an unlisted capability and a changed `kent` value,
and confirmed that removing a listed capability is reported without
failing the inventory check.

Relative to the installed Debian ncurses 6.4 `xterm`, the candidate
drops title-stack suffixes from the alternate-screen pair, mouse/focus
reporting, printer controls, left/right margins and secondary DA. It also
drops clipboard-out, cursor style and blink controls, fixed geometry,
alternate-character-set mappings, and terminal initialization/reset
bundles. The ruling also excludes programmable palette, negotiated
modifiers and default-colour queries.

Keep the eight-colour claim. The parser goldens `SGR palette, bright,
direct, and individual defaults` and `Duet full truecolour SGR applies
all supported fields` prove selected indexed and RGB cell values. The
2.3 native shell sampled indexed blue and RGB #123456 backgrounds.
A wider profile needs its own full colour range, reset and application
checks before the name or count changes.

## Results at -O0 and -O2

- Pin `3a45b7c4`, LLVM/LLD 20.1.8. The capability inventory verified
  224 compiled claims. Per level, all 7 byte, 28 existing parser and 6
  new parser replays passed, along with all 9 cited session cases.
- Unchanged baseline suites passed at both levels. Recording fake and
  production PTY/Cairo image-surface contracts each passed 16/16, and
  session passed 38/38. The Cycle 1 default suite passed 33 byte, 102
  grid and 235 parser replays, the reply ring, 256 grid fuzz scripts
  and 10,000 byte fuzz streams per level, with zero findings.
- On the production PTY with the existing repo-local Cairo image-surface
  and input shim, the shell smoke verified attached stdio, geometry 2×8,
  `TERM=nitty`, `tput colors` returning 8, and cleared `COLORTERM`.
  Bash 5.2 and less 590 passed their unchanged assertions with the
  scratch database at both levels.
- **Blocking compatibility finding.** Vim 9.1 emitted the candidate's
  startup `CSI ?1 h` and `ESC =` mode switches. After `End i b`
  the buffer showed `abc` with the insertion cursor before `c`.
  PTY writes for Keypad Enter and `z` were `1b 4f 4d 7a`. The
  expected `ab` and `zc` rows never appeared. The frame showed
  `Mz` and `abc` instead. This reproduced at both levels with
  `TERM=nitty`, while the same binaries, display shim and assertions
  passed with `TERM=xterm`. The compiled entry advertises the exact
  `kent` bytes, `ESC O M`, and the session emits them correctly. Vim
  9.1's external-termcap startup loads neither the standard `@8`
  name for `kent` nor its internal `KA` name. Its built-in xterm
  table loads the keypad Enter mapping. A trial `KA` extension
  left the failure unchanged and was removed. [Vim 9.1.0697 terminal code](https://github.com/vim/vim/blob/v9.1.0697/src/term.c#L1622)
- The full native run built the production host and XTest probe.
  Xvfb could not open its local or unix listeners in this runner,
  including the approved retry. The native X11 shell and compatibility
  checks with the candidate and the native real-host contract gate
  remain outstanding, including XTest input, selection and window-pixel
  verification. The image-surface results establish the application
  behavior through the real PTY. No compiler faults observed.

## Installation and flip

Run `python3 -B nitty/real/check_terminfo.py --xvfb` on a host where Xvfb
can open local listeners, or omit `--xvfb` on a dedicated X display. The
gate applies the scratch profile after the production PTY sets its
default TERM, leaving the existing shell assertions and compatibility
stimuli and timing intact.

Resolve the Vim finding and pass the native gate before a flip. For
deployment, compile the source with `tic -x` into a database applications
can read. It can be installed in the system database, the user's
`$HOME/.terminfo`, or a deployment directory made visible in the child
environment through `TERMINFO` or `TERMINFO_DIRS`. Validate lookup in each
environment where apps open the terminal, including isolated environments.
With `TERM=nitty` and no installed entry, terminfo lookup for that name
fails. Applications can then reject the terminal or fall back and lose
the advertised capabilities. [ncurses terminfo lookup documentation](https://invisible-island.net/ncurses/man/terminfo.5.html)
