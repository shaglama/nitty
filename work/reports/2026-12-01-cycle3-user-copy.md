Add bounded keyboard copy from the active Nitty pane

By Sol (OpenAI), task by Muse Wonder (Meta).

Ctrl+Shift+X freezes the last displayed frame of the visible active
pane. Copy mode highlights the selection and has its own cursor.
Character, line and block selections support the brief's motions,
endpoint swap, and cancel bindings. The copy cursor starts at the
displayed terminal cursor. Page keys move to the first and last visible
rows. Each word is a run of non-space cells across soft wraps. `$`
moves to the viewport's last column and line selection covers whole
visible rows. Wide cells are selected whole and combining scalars stay
with their base. Copy with no selection exits without a submission.
Selecting blank text can set an empty CLIPBOARD value.

`user_copy = on` is the default in trusted launch configuration.
A base setting or profile can set it to `off`. An invalid or duplicate
setting is refused before opening the window. In copy mode the window
consumes its keys and lets pane switches cancel the selection. Live
output continues to the session and resumes on screen when the mode
exits. The native standalone probe also checks PRIMARY ownership.

## Rulings and display submission

[DECISIONS](../../DECISIONS.md) records all seven choices. Enter freezes
the displayed active pane. `y` or Enter builds the text at the copy
action and leaves copy mode. The host sets CLIPBOARD only. A selected
hard row trims trailing space cells, including unwritten cells.
Soft-wrapped rows retain spaces and join their successors directly.
Only line selection adds a final newline. Normal display close
requests `SAVE_TARGETS` from an available clipboard manager. **Without
a clipboard manager, the copied content is lost when Nitty exits.**

The submission stays within the display driver. The window builds a
bounded UTF-8 candidate and lends it to one synchronous submission.
The host checks permission, display handle, byte capacity and
ownership, then stores the result if accepted. The next successful
copy replaces it. A refused submission preserves the prior value.
Selection loss clears ownership and discards the usable value. The
diagnostic records length, target and outcome. Test drivers compare
synthetic expected bytes directly. Production X11 supplies
`UTF8_STRING`, `TARGETS`, `TIMESTAMP` and the `SAVE_TARGETS`
marker. It uses the key event timestamp when acquiring ownership
and confirms ownership before accepting. The close wait is at most
250 ms and at most half the Bridge deadline. During the wait the
owner serves requests until acknowledgement, refusal or timeout.
[ICCCM selection conventions](https://xorg.freedesktop.org/releases/current/doc/xorg-docs/icccm/icccm.html)
[Clipboard manager specification](https://www.freedesktop.org/specifications/clipboard-manager-spec/)

HELLO bit `0x8` extends reserved request words in OPEN, PRESENT,
PRESENT_LAYOUT and CLOSE_DISPLAY. The frame payload and operation
numbers retain their existing shape. Presentation carries the
displayed active pane's outgoing soft-wrap bits. Legacy peers ignore
the reserved words. The first unchanged contract run caught an
incorrect validation of those words on the old harness. Both drivers
now validate copy metadata only when copy is enabled.

## Accounting

The cap entered DECISIONS before the buffers were added.
At maximum geometry, **16 columns × 8 rows × 4 scalars per cell ×
4 UTF-8 bytes per scalar + 8 newline bytes = 2,056 bytes**. Seven
newlines can separate rows and one can end a line selection. The bound
allows every scalar slot in every cell and does not depend on the
presence of wide or blank cells. The call takes an explicit byte count.

| Storage | Bytes |
| --- | ---: |
| Frozen frame payload, seven header and 768 cell words | 6,200 |
| Copy-mode record including cursor, anchor and wrap bits | 6,224 |
| Retained clipboard record including length and ownership | 2,072 |
| Candidate on the C stack, built only on copy | 2,056 |
| C window record, before → after | 132,272 → 79,184 |
| C host record, before → after | 7,592 → 7,600 |

The retained C window record shrinks by 53,088 bytes. Paste-in has one
64 KiB assembly buffer and a separate 4 KiB committed-text buffer,
replacing two 64 KiB buffers. The Nitpick configuration gains one
32-bit setting inside the existing configuration allowance. The copy
flag fits in the 144-byte Connection record, and Session measures
1,008 bytes. Per-session accounting is 82,200 of
86,016 bytes and shared accounting is 39,824 of 40,960 bytes. The
1,136-byte headroom and 208 KiB aggregate envelope stand.

## Verification

Pin `3a45b7c4`, LLVM/LLD 20.1.8, Linux x86-64. The C drivers and X11
probe build with `-O2 -Wall -Wextra -Werror`.

| Gate | -O0 | -O2 |
| --- | --- | --- |
| Keyboard copy, recording fake | 16/16 | 16/16 |
| Same keyboard copy fixtures, Linux PTYs and Cairo image surface | 16/16 | 16/16 |
| Production poll, PTY and Cairo image surface with injected keys | 1/1 | 1/1 |
| Title/focus, each of fake and Linux adapter | 9/9 | 9/9 |
| OSC 10/11, each of fake and Linux adapter | 7/7 | 7/7 |
| Configuration, fake | 38/38 | 38/38 |
| Layout, each of fake and Linux adapter | 6/6 | 6/6 |
| Ownership, each of fake and Linux adapter | 7/7 | 7/7 |
| Session | 39/39 | 39/39 |
| Cycle 2 contract, each of fake and Linux adapter | 16/16 | 16/16 |
| Cycle 1 byte, grid and parser goldens | 33/102/249 | 33/102/249 |
| Cycle 1 reply ring, grid fuzz and byte fuzz | 1, 256 × 120, 10,000 | 1, 256 × 120, 10,000 |
| Terminfo claim manifest and session evidence | 224 claims, 9 cases | 224 claims, 9 cases |
| Production shell and Bash/less/Vim with injected display events | 1/1 and 3/3 | 1/1 and 3/3 |
| Campaign, each of fake and Linux adapter | 4 mixed, 5 faults, 1 soak | 4 mixed, 5 faults, 1 soak |
| Native X11 fixtures, production clipboard peer and close tests | Pending | Pending |
| Native configuration, shell, terminal compatibility and campaign | Pending | Pending |

The final campaign passed 16 mixed runs, 20 fault runs and four
3,000-round soaks. Each soak reproduced the standing figures of
3,752 resizes, 14,283 writes and 3,094 frames.

A repo-local C check filled every cell with four four-byte scalars
and selected eight hard rows. It reached 2,056 bytes at both C
optimization levels with the following guard byte intact. The capacity,
handle and unsupported outcomes preserved that full retained value.
The final Nitpick client also passed all seven ownership fixtures at
both levels against the pre-copy fake from local `main`.

The local production-poll run showed the selection highlight with
a real child and Cairo output. Child output replaced the live
frame while the snapshot still copied `abc`. The next copy produced
`NEW`. The child received no copy-mode keys. The local shim also ran
the configured program, title/focus, and OSC 10/11 production checks.
The disabled-setting oracle initially expected Ctrl+Shift+X to
generate Ctrl-X. The unchanged session encoder reports that
combination unsupported. The final fixture checks ordinary routing and
the next printable key. The first production-probe draft also assumed
tabs at single-pane startup. The probe now waits for the plain frame
and samples the corresponding pane coordinate.

Xvfb failed to open local and Unix listeners on the ordinary run and
approved retry. The X11 probe is built, but the X server never reached
readiness. Run `python3 -B nitty/tests/copy_run.py --driver native --xvfb`
on the review host. It runs the shared fixtures, then verifies frozen
display and text, an independent client's CLIPBOARD read and
replacement, PRIMARY preservation, selection loss, close without a
manager, and close with a manager. Re-run the native configuration,
shell, compatibility and campaign checks there with `--xvfb`.

## Calibration

| Code | Lines |
| --- | ---: |
| Nitpick configuration and session | 261 / 1,529 |
| Shared copy logic, recording fake and wire declarations | 236 / 716 / 33 |
| Linux adapter, driver and host declarations | 375 / 515 / 103 |
| X11 window and probe | 738 / 246 |
| Copy fixtures, copy runner and config fixtures | 80 / 158 / 105 |

The final fake session backends took 1.015 s and 2.805 s. The Linux
backends took 0.945 s and 2.798 s. The Cycle 1 suite took 29.830 s
across both levels with zero findings.
