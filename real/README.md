# Nitty Linux window and PTY host

By Sol (OpenAI), task by Muse Wonder (Meta).

The host uses Xlib for one X11 window, Cairo and Pango for cell rendering,
and one UNIX 98 PTY per local process. It uses the pinned Bridge SDK and
runs under the Nitpick session. The v1 wire caps sizes at 16×8 cells.
The first session starts at 8×2 by default.

On x86-64 Linux, stage the [pin and LLVM/LLD 20.1.8](../fake/README.md).
The C build needs `pkg-config`, X11, Cairo with Xlib, and PangoCairo
development files. The launcher uses `fc-cache` to populate the repo-local
Fontconfig cache before starting the timed Bridge. The X11 check also needs
XTest development files and Xvfb, or a dedicated X display without a window
manager.

```sh
python3 -B nitty/real/launch.py
python3 -B nitty/real/launch.py --cwd "$PWD" --env PS1='nitty> ' -- /bin/sh -i
python3 -B nitty/real/check_shell.py --xvfb
```

The launcher takes the display configuration from the caller. The Bridge
starts with an empty environment, so a private launcher file passes the
window environment, program arguments, working directory and requested
environment overrides to the host. The default program is the caller's
`SHELL` in interactive mode, with `/bin/sh` as fallback. The PTY applies
`TERM=xterm` and clears `COLORTERM`. The session's DA remains `63;22`.

Ctrl+Shift+T opens a second shell in a background tab. Ctrl+Shift+Tab
switches the active session. Ctrl+Shift+S toggles between tabs and an
equal side-by-side split. In a split, Ctrl+Shift+F also moves input focus
to the other pane. Tabs display the sessions' current window labels in a
one-row strip above the terminal. Window resizes fit both sides of a
split. In tabs, a hidden shell gets its new geometry when activated.

The split needs at least three terminal columns. Narrowing it further
returns to tabs. If one shell exits, the survivor gets the full terminal
area and keeps its tab when already in tabs. Closing the window closes
both. The launcher reports a third-session refusal in its session output.

The window sends committed UTF-8 via Text and named keys via Key.
It keeps keypad Enter, navigation and operators distinct. The PC
keypad's numeric layer supplies committed digits and decimal. The
session evaluates DECCKM and the application keypad mode in event
order. Arrows and Home/End switch between CSI and SS3. The editing
block retains its CSI sequences, and the keypad can send DEC
application sequences. Ctrl+Shift+V and Shift+Insert request CLIPBOARD. Middle-click requests PRIMARY. UTF-8
selection transfers are bounded to 64 KiB and emit at most 64 bytes per
Paste record, with start/end markers for a fragmented paste.

The full check runs the unchanged `fake/check.py --driver` suite, then
drives the production window through XTest and the X11 clipboard. It
asserts the child saw its configured arguments, environment and directory,
observed initial and changed terminal dimensions, received the DA reply
and bracketed paste, and exited cleanly. It checks the pixels of indexed
and direct color backgrounds and locates the window by its Unicode title.
The auth cookie is local to the dedicated test display and the server
listens over local X11 only. The compatibility check also drives
Bash (Readline), less and Vim. It checks the PTY input, pager frames,
and Vim's saved file at both optimisation levels.

```sh
python3 -B nitty/real/check_compat.py --xvfb
```

```sh
python3 -B nitty/real/check_shell.py --headless-contract
python3 -B nitty/tests/session_run.py
python3 -B nitty/tests/run.py
```

The headless contract run retains the real PTY, production Bridge handlers
and Cairo/Pango rendering, using an image surface. The scenario adapter
controls availability, raw input/output, child exit, and fault timing.
The contract runner checks the same fixtures and transcript records in
either mode. Build products and traces are under `.local/tmp/`.
Production launches leave trace recording off. The shell check explicitly
records its synthetic input and output.

## Configuration and profiles

```sh
python3 -B nitty/real/launch.py --config ./nitty.conf --profile desk
python3 -B nitty/tests/config_run.py
python3 -B nitty/tests/config_run.py --xvfb
```

Omit `--config` and `--profile` to use the launcher defaults. An explicit
file must be readable, and a selected profile must exist. Base settings
appear at the start of the file. A section such as `[desk]` overrides
only the keys it lists, for every PTY spawned by the launcher. Omit
`--profile` to use the base settings.

```ini
# nitty.conf
columns = 12
rows = 5
foreground = #dedede
background = #18202a
color4 = #506faf

[desk]
cwd = projects
columns = 16
```

Values are literal after trimming outer ASCII spaces. Start comment lines
with `#`. Use a literal tab between arguments in `args`. An empty
`args =` supplies zero arguments. `program` and `args` override their
corresponding launcher values independently. A relative `cwd` is
resolved inside `--cwd`. The complete keys, defaults and limits are in
the [configuration report](../work/reports/2026-12-01-cycle3-profiles-config.md).

## Keyboard copy

Press Ctrl+Shift+X to freeze the visible active pane. Move with
`h/j/k/l`, `w/b/e`, `0/^/$`, `g/G`, or Page Up and Page Down.
Page keys move within the visible snapshot. Press `v` for character
selection, `V` for whole rows, or Ctrl+V for a rectangle. `o` moves
the cursor to the other end. Press `y` or Enter to copy and exit.
Esc, `q`, and switching panes cancel the selection.

Copy sets X11 CLIPBOARD. When Nitty closes, a running clipboard
manager can take ownership of the copied text. Without a manager,
the text is lost at close. Set `user_copy = off` in the base
configuration or a profile to disable keyboard copy. The default
is `on`.

```sh
python3 -B nitty/tests/copy_run.py
python3 -B nitty/tests/copy_run.py --driver headless
python3 -B nitty/tests/copy_run.py --driver native --xvfb
```

## Session ownership checks

```sh
python3 -B nitty/tests/ownership_run.py
python3 -B nitty/tests/ownership_run.py --driver headless
python3 -B nitty/tests/ownership_run.py --driver native --xvfb
```

All three modes use the same contract cases at both optimisation levels.
The Linux adapter verifies accepted bytes and geometry on two real PTYs.
Native mode also drives the production shortcuts, resize and window close
through XTest with interactive shells.

## Tabs and split checks

```sh
python3 -B nitty/tests/layout_run.py
python3 -B nitty/tests/layout_run.py --driver headless
python3 -B nitty/tests/layout_run.py --driver native --xvfb
```

The same cases check layout, geometry, activation, child exit and frame pacing
on both drivers. Native mode also drives the shortcuts with two shells
and samples the split divider, both panes and the tab strip through X11.

## Title and focus checks

```sh
python3 -B nitty/tests/title_focus_run.py
python3 -B nitty/tests/title_focus_run.py --driver headless
python3 -B nitty/tests/title_focus_run.py --driver native --xvfb
```

Native mode also gives two programs their own real PTYs and checks title
restoration, X11 window focus and split activation at both optimisation levels.

## Candidate terminfo

`nitty.terminfo` describes the tested eight-colour profile. The capability
gate needs ncurses `tic` and `infocmp` in addition to the tools above.

```sh
python3 -B nitty/real/check_terminfo.py --xvfb
```

The gate compiles the entry with `tic -x` into a scratch database, compares the
compiled capabilities with `terminfo-evidence.tsv`, and reruns the cited
cases at both optimisation levels. The shell, Bash, less and Vim checks
use `TERM=nitty` and the scratch database in their PTY children. The real
and fake contract gates, session suite and Cycle 1 default suite complete
the check. Run with `--claims-only` for manifest and replay/session evidence
without X11.
