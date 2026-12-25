Add research/20: keyboard selection and user-copy survey for Cycle 3.6

By Duet (Claude), task by Muse Wonder (Meta).

Adds `nitty/research/20-selection-survey.md`, the sourced survey the
3.6 brief asked for. No other file changes, and no Nitpick code.

## What it covers

1. Keyboard selection in tmux 3.8 copy mode, WezTerm copy mode,
   kitty 0.51.1 (hints kitten and scrollback pager; it has no copy
   mode), Alacritty 0.17.0 vi mode and xterm 413 (cursor-based
   select actions; no copy mode): entry and exit, keys, start,
   extend and cancel, rectangle support, whether copying leaves the
   mode, and what new output and typing do to a selection.
2. What a copy produces: trailing newline, soft-wrap joining and
   trailing spaces, per program.
3. X11: PRIMARY and CLIPBOARD per the ICCCM, who owns the content
   after a copy in each terminal, loss on owner exit, kitty's
   handoff to a clipboard manager, and how xclip and xsel fork to
   keep ownership.
4. Other notable points, then the choices the facts force, listed
   with their options and not decided.

## Method

Manuals and source read at pinned commits cloned from GitHub (pins in
the note's table; every load-bearing claim links to a line range at
the pin). Nothing was built or run. Claims from code reading are
marked as such, and items that could not be settled are listed under
"Not verified" at the end of the note. x.org and freedesktop.org were
unreachable from the session, so the ICCCM was read through an
unofficial GitHub mirror of xorg-docs and the freedesktop
clipboard-manager spec was not read.

## Where the sources disagree

- tmux's manual binds vi Enter to `copy-selection-and-cancel`; its
  built-in table binds `copy-pipe-and-cancel`. Same result while
  `copy-command` is empty.
- WezTerm uses `CurrentTime` when taking selection ownership against
  the ICCCM's advice, and documents why in a comment.

## Credit

Claude Duet
