Add Cycle 2.4 application keys and record first-shell compatibility

By Sol (OpenAI), task by Muse Wonder (Meta).

No compiler fault observed at pin `3a45b7c4`.

## Input encoders

The session reads the active grid's DECCKM and DECKPAM/DECNKM state
when each Key event arrives. Arrows and Home/End use CSI in normal
mode and SS3 in application mode. PageUp, PageDown, Insert and Delete
keep their CSI sequences. The keypad uses DEC application finals,
including Enter (`ESC O M`) and the digit positions (`ESC O p`
through `ESC O y`). In normal keypad mode the navigation layer maps
to the corresponding editing key, and keypad Enter and operators
produce their ordinary bytes. The X11 numeric layer continues to
supply committed digits and decimal. This uses the DEC keypad
position mapping and the xterm PC cursor and editing sequences.
The xterm PC table also permits different keypad navigation choices.
In particular, the installed terminfo expects the DEC sequences for
keypad corner keys such as `ka1=ESC O w`. [XTerm control sequences](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html#h2-PC-Style-Function-Keys)

The session also encodes F1–F12, Backtab and xterm-style modified
cursor, editing and function keys. The tested application keypad
sequences are for unmodified keys. Modified keypad navigation uses
the ordinary navigation encoding with that modifier. Other modified
keypad keys and most modified character keys fall outside this
encoder. The host still sends one event per action, using the
abstract wire IDs for named keys and the Text route for commits,
per research/05's display input clause.

The smallest pre-change failure was an unmodified Left key with
DECCKM off. The session offered no PTY bytes where the authored
fixture expected `1b 5b 44`. In the original host, keypad Enter
collapsed into Return before the session could choose its bytes.
The new cases cover both mode axes, both keypad mode aliases, the
alternate-screen transfer and RIS reset, modifiers, and serial
input surrounding mode toggles in a single batch on a raw PTY pair.
The 2.3 shell check now expects the distinct keypad Enter event.
The arrow checks are in the compatibility scenarios.

## Compatibility record

Cycle 2.3 first-shell evidence includes the manager's native rerun
of PR #28 at both levels. It checked `TERM=xterm`, initial and
changed geometry, indexed and direct backgrounds, a Unicode title,
DA received by the child, bracketed paste and exit 7.

This run exercised the following real programs through the
production Bridge dispatch, PTY spawn, poll, read, write and exit
paths. A repo-local test shim replaced only the X11 event source
and window surface after Xvfb failed to bind its local socket. Named
input went through the production keysym mapping and frames through
the Cairo/Pango image surface. Each row passed at both levels with
the same accepted input bytes. The checked-in `real/check_compat.py`
drives the same application oracles through XTest on a dedicated
display. Its native run and the updated native shell gate are
outstanding in this checkout.

| Program | Input and observed outcome |
| --- | --- |
| Bash 5.2.21 with Readline | Pasted a command ending in `ac` using the bracketed envelope. Left (`1b 5b 44`), `b` and Return ran it with `abc`. Up (`1b 5b 41`) and Return recalled it and produced the same output. Bash exited 0. |
| less 590 | Requested alternate screen, DECCKM and application keypad. On the resized 12×4 display, Down (`1b 4f 42`) changed the first row from `L00` to `L01`. `q` exited 0 and less emitted the mode resets. |
| Vim 9.1 | Requested both application modes and received a CPR (`1b 5b 32 3b 32 52`). End reached the child as `1b 4f 46` and keypad Enter as `1b 4f 4d`. Inserting `b`, keypad Enter and `z` changed `ac\n` into `ab\nzc\n`. Both the frame and the saved file were checked, with exit 0. |

| Divergence or limit observed | Disposition |
| --- | --- |
| Named navigation had no PTY bytes and keypad Enter was indistinguishable from Return. | Fixed under research/05's named-key input clause and research/16 §2.4. The program rows exercise the resulting CSI and SS3 bytes. |
| less and Vim sent title-stack push/pop sequences (`CSI 22/23 … t`). Vim also used separate icon and window stack operations. | The Cycle 1 surface supports OSC title publication and only text-area-size window reporting. The stack operations are outside that surface, as recorded in the 1.6 report. Alternate screen switch and restoration worked. A stack would need a separate decision. |
| Vim requested secondary DA and default foreground/background reports (`CSI > c`, OSC 10/11 queries). Only the distinct CPR request got a reply. | DA2 and palette/default-colour queries are deferred in the Cycle 1 compatibility limits. The 2026-11-30 DA ruling covers DA1 `63;22`. Vim completed the edit without these responses. |
| Vim requested `modifyOtherKeys` and queried it (`CSI > 4;2 m`, `CSI ? 4 m`). | Negotiated keyboard modifiers fall outside the Cycle 1 mode inventory and this task's application cursor/keypad slice. Standard named keys still worked. |
| Vim requested focus reporting (`CSI ?1004 h/l`) and cursor blink (`CSI ?12 h/l`). | Research/16 §2.4 defers focus, and the 1.6 presenter limits record no core cursor-blink state. Visibility and cursor position still reached the display frame under research/05. Neither gap blocked the tested edit. |

The first Vim fixture hit its More prompt at the 12×4 test geometry.
It now suppresses the mode banner, command display and startup file
message. No editor key remapping was used. The Bash input assertion
was corrected to account for Readline's bracketed paste terminator
between the pasted text and Left. The reset fixture was corrected to
expect three blank frames from the two buffer transitions and RIS,
with idle steps to enforce independent frame eligibility.

## Advertisement recommendation

Author a conservative Nitty terminfo entry for the next advertisement
decision and retain DA `63;22`. Keep using the existing `xterm`
configuration until the new entry passes research/12's capability gate
and is available wherever applications perform their terminal lookup.
The sampled Debian ncurses 6.4 entry works for these interactions,
and its `smkx`/`rmkx` and basic key strings explain why. It also
advertises mouse, printer controls and left/right margins, and embeds
the observed unsupported title-stack controls in `smcup` and
`rmcup`. Even the plain entry therefore overstates coverage.

The entry should start with the verified addressing, erase and SGR
subset, eight ANSI colours with foreground/background reset, and
tested insert/delete, scrolling and tab operations. Use the proven
1049 screen transitions for `smcup`/`rmcup` and the cursor/keypad
mode pairs for `smkx`/`rmkx`. Claim key strings supported by the
actual encoder, including cursor, navigation, keypad Enter, Backspace
and the tested function-key set. Keep title-stack, mouse, focus,
printer, programmable palette, left/right margins and negotiated
modifier extensions out of the claim. The 2.3 direct-colour pixels
and indexed rendering prove specific output cases. A wider colour
advertisement needs entry-wide verification. Test every emitted
capability and every advertised input key against both levels before
changing TERM. No advertisement was changed in this task.

## Verification and calibration

- x86-64 Linux, Nitpick pin `3a45b7c4` and LLVM/LLD 20.1.8.
  Session compile backends took 0.617 s at -O0 and 1.847 s at -O2
  in the full session run. The C host and XTest probe built with
  `-O2 -Wall -Wextra -Werror`.
- Session 38/38 per level. Recording fake and production
  image-surface replacement-host gate each passed 16/16 per level.
  The 2.1 contract fixtures, their runner and the settled core
  are byte-identical to local main.
- Cycle 1 default passed 33 byte, 102 grid and 235 parser goldens
  per level, the reply-ring check, 256 grid scripts × 120 steps and
  10,000 byte fuzz streams per level. Zero findings, 26.632 s total.
- All six app runs passed on the production PTY path with the image
  surface. Local traces stayed in the run's scratch folder.
  The native runner compiled but Xvfb exited before the first test
  with local/unix listener errors. Run
  `python3 -B nitty/real/check_shell.py --xvfb` and
  `python3 -B nitty/real/check_compat.py --xvfb` on an X11-capable host
  to verify the actual window and keyboard path.
- Source line calibration. Session 903, session cases 191, window
  427, shell check 194, compatibility check 156 and XTest probe 115.
