# 20 — Keyboard selection and user copy: a survey

By Duet (Claude), task by Muse Wonder (Meta).

Input for the Cycle 3.6 brief (user-initiated copy, keyboard-driven
selection, x86-64 Linux / X11 first). This note reports what five
terminals do and what the X11 conventions say. It does not design
Nitty's feature; where the facts force a choice, the choice and its
options are named in the last section and left there.

**Method and its limit.** Everything below was read, not run: manuals
and source at the pins in the table, sparse-cloned from GitHub. No
terminal was built or exercised. Statements marked *(code reading)*
are my reading of the source and were not observed in a running
program; statements marked **unverified** could not be settled from
what I read. Line links point at the pinned commit.

## Pins

| Program | Version read | Commit |
| --- | --- | --- |
| tmux | 3.8 | `7f2a35ad` |
| WezTerm | `main` (no release tag newer than the 2024 builds; docs and source read at this commit) | `b65608c3` (2026-11-29) |
| kitty | v0.51.1 | `1dadc793` |
| Alacritty | v0.17.0 | `94e7c887` |
| xterm | patch 413 (ThomasDickey/xterm-snapshots tag `xterm-413`) | `517713af` |
| xclip | 0.13 | `9aa7090c` |
| xsel | 1.2.1 | `8c89a922` |
| x11-clipboard (Alacritty's X11 backend via copypasta 0.10.2, versions from Alacritty's `Cargo.lock`) | 0.9.3 | `2f0fafdf` |
| ICCCM 2.0 | `specs/ICCCM/icccm.xml` from X.Org's xorg-docs, read through the unofficial GitHub mirror (x.org itself was unreachable from this session) | `8f4ec2fc` |

## Where the five disagree (summary)

- **Freeze or follow.** tmux copy mode works on a frozen copy of the
  pane and only follows new output if asked to, and even then pauses
  while a selection is in progress. WezTerm's copy mode reads the live
  pane but is exempt from the rule that clears a selection when output
  touches it. kitty, Alacritty and xterm have no separate mode for
  their normal selection, and each treats output over it differently
  (clear, move with scroll, or keep the saved text).
- **What `v` means.** `v` starts a selection in WezTerm and Alacritty;
  in tmux's vi table `v` toggles rectangle mode and Space starts the
  selection.
- **After the copy.** tmux (Enter) and WezTerm (`y`) copy and leave
  the mode; Alacritty (`y`) copies, clears the selection and stays in
  vi mode.
- **Trailing newline.** None of the five adds one to an ordinary
  selection that ends inside a line. They differ at the edges: tmux
  keeps it in vi mode when the selection runs to the end of the line
  and drops it in emacs mode; Alacritty adds one only for line
  selections; xterm includes it when the selection runs past the end
  of the last line *(code reading)*; WezTerm and kitty do not add one.
- **Trailing spaces.** tmux and Alacritty trim space cells at the end
  of a hard line regardless of how they got there; WezTerm trims
  trailing whitespace on the last row of each logical line; kitty and
  xterm by default drop only never-written cells and keep spaces an
  application wrote, with an option to trim.
- **Soft wraps.** All five join soft-wrapped rows without a newline
  and keep the spaces at a wrap point.
- **Which X selection.** WezTerm's copy-mode `y` sets CLIPBOARD and
  PRIMARY; Alacritty's `y` and kitty's copy action set CLIPBOARD;
  xterm uses PRIMARY unless `selectToClipboard` is set (and also
  writes cut buffer 0); tmux owns no X selection at all.
- **After the terminal exits.** Only kitty (through its GLFW fork)
  has code to hand CLIPBOARD to a clipboard manager when it exits. No
  such code was found in xterm, WezTerm or Alacritty's X11 crate.

## 1. Keyboard selection designs

### tmux 3.8 — copy mode

- **Enter / exit.** `copy-mode`, bound to prefix `[`
  ([tmux.1 L1833-L1845](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L1833-L1845)). In the vi table,
  `q` is `cancel` (exit) and Escape is `clear-selection`; in the emacs
  table Escape is `cancel` and C-g clears
  ([L1911-L1921](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L1911-L1921)). `copy-mode -e` exits when
  scrolling reaches the bottom, "This will not happen if a selection
  is present" ([L2638-L2649](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2638-L2649)).
- **Keys.** Two key tables chosen by the `mode-keys` option,
  `copy-mode` (emacs) and `copy-mode-vi`
  ([L1865-L1881](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L1865-L1881)); vi defaults include h/j/k/l,
  word and page motions, search and jump (`f`, `;`), with repeat
  counts ([L2580-L2606](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2580-L2606)). Defaults are in
  [key-bindings.c L655-L711](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/key-bindings.c#L655-L711).
- **Start, extend, cancel.** `begin-selection` (vi Space, emacs
  C-Space); the selection then follows the cursor; `other-end` (vi `o`)
  swaps the moving end; `select-line` (vi `V`); `clear-selection`
  cancels without leaving the mode ([L1900-L1904](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L1900-L1904),
  [L2228-L2231](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2228-L2231),
  [L2462-L2465](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2462-L2465)).
- **Stream or rectangle.** Both: `rectangle-toggle` (vi `v` and C-v,
  emacs `R`), plus `rectangle-on`/`-off`
  ([L2302-L2314](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2302-L2314),
  [key-bindings.c L658, L711](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/key-bindings.c#L658)).
- **After the copy.** The manual lists vi Enter / emacs M-w as
  `copy-selection-and-cancel`, which copies and exits
  ([L2029-L2035](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2029-L2035)); the built-in table actually
  binds Enter and C-j to `copy-pipe-and-cancel`
  ([key-bindings.c L655-L656](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/key-bindings.c#L655-L656)), which
  pipes to `copy-command` when that option is set and otherwise just
  copies ([window-copy.c L6124-L6135](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L6124-L6135),
  [tmux.1 L4823-L4826](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L4823-L4826)). A manual-versus-source
  mismatch, harmless when `copy-command` is empty. Plain
  `copy-selection` copies and stays; `-no-clear` variants keep the
  selection; `-C` skips the terminal clipboard and `-P` skips the
  paste buffer ([L2558-L2576](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2558-L2576)).
- **New output.** Copy mode works on a cloned "backing" screen taken
  on entry ([window-copy.c L612-L613](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L612-L613)).
  New output does not appear unless `refresh-on` is used; "Automatic
  refresh is off by default; it will scroll only while the cursor is
  at the bottom and is paused while a selection is in progress"
  ([tmux.1 L2321-L2330](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2321-L2330)). So the selection
  cannot move or change under the user by default.
- **Typing.** Keys go to the copy-mode key table, not the pane
  ([L1865-L1872](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L1865-L1872)). What an unbound key does
  in copy mode is **unverified**.

### WezTerm — copy mode

- **Enter / exit.** `ActivateCopyMode`, default Ctrl+Shift+X; the tab
  title is prefixed "Copy Mode" ([docs/copymode.md L10-L16](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/docs/copymode.md#L10-L16)).
  Exit with Esc, Ctrl+C, Ctrl+G or `q` (table at
  [L24-L33](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/docs/copymode.md#L24-L33); source
  [overlay/copy.rs L1690-L1709](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/overlay/copy.rs#L1690-L1709)).
  Esc exits the mode rather than only clearing the selection, unlike
  tmux's vi table.
- **Keys.** Vim-style motions (h/j/k/l, w/b/e, 0/^/$, g/G, H/M/L,
  page and half-page, `o`/`O` for the other end) in the `copy_mode`
  key table, user-overridable ([L22-L80](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/docs/copymode.md#L22-L80)).
- **Start, extend, cancel.** Selection is off on entry; `v` toggles
  cell selection, then the cursor extends it
  ([L18-L20](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/docs/copymode.md#L18-L20)). Modes are Cell, Word,
  Line, Block and SemanticZone
  ([CopyMode/SetSelectionMode.md](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/docs/config/lua/keyassignment/CopyMode/SetSelectionMode.md)),
  cleared with `ClearSelectionMode`.
- **Stream or rectangle.** Both: Ctrl+V sets Block mode
  ([copy.rs L1861-L1865](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/overlay/copy.rs#L1861-L1865)).
- **After the copy.** `y` runs `CopyTo ClipboardAndPrimarySelection`
  and then scrolls to the bottom and closes the mode
  ([copy.rs L1958-L1963](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/overlay/copy.rs#L1958-L1963)).
  The generic `Copy` (Ctrl+Shift+C) also works in the mode
  ([docs/copymode.md L18-L20](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/docs/copymode.md#L18-L20)); whether it
  leaves the mode open is **unverified**.
- **New output.** Copy mode is an overlay that reads the live pane
  through its delegate, with selection rows as stable row indexes
  ([copy.rs L42, L760](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/overlay/copy.rs#L760),
  [selection.rs L148-L152](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/selection.rs#L148-L152)).
  Outside copy mode, a selection is cleared when any changed line
  intersects it; the copy and quick-select overlays are explicitly
  exempt ([termwindow/mod.rs L1691-L1713](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/termwindow/mod.rs#L1691-L1713)).
  So in copy mode the selection stays on the same rows while their
  content may change *(code reading)*.
- **Typing.** Keys are taken by the copy-mode key table; an unknown
  key during a pending `f`/`t` jump rings the bell
  ([copy.rs L1133-L1155](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/overlay/copy.rs#L1133-L1155)).
  Whether other unbound keys are dropped or reach the pane is
  **unverified**.

### kitty 0.51.1 — no copy mode; hints and the pager instead

kitty has no built-in keyboard selection mode in this version; no copy
or vi mode appears in its option definitions or docs at the pin. The
keyboard routes it ships are:

- **Scrollback in a pager.** `show_scrollback` (kitty_mod+H) opens
  the screen and history in `scrollback_pager`, default
  `less --chop-long-lines --RAW-CONTROL-CHARS +INPUT_LINE_NUMBER`; the
  docs suggest neovim as the pager for vim-style selection
  ([options/definition.py L734-L756](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/options/definition.py#L734-L756),
  [L4070-L4083](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/options/definition.py#L4070-L4083)). Selection
  and copy are then the pager's business, not kitty's.
- **Hints kitten.** Keyboard-picked snippets (URLs, paths, lines,
  words, hashes, `path:line`) on the visible screen: each match gets a
  letter label, typing it picks the match
  ([docs/kittens/hints.rst L10-L52](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/docs/kittens/hints.rst#L10-L52)).
  `--program @` copies the pick to the clipboard and `*` to the
  primary selection ([kittens/hints/main.py L78-L90](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kittens/hints/main.py#L78-L90));
  default maps are under kitty_mod+P
  ([definition.py L4570-L4638](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/options/definition.py#L4570-L4638)).
  No rectangle; the unit is a pattern match, not a range.
- **Copy action.** `copy_to_clipboard` (kitty_mod+C) copies the current
  (mouse) selection; `copy_or_interrupt` and
  `copy_and_clear_or_interrupt` can be mapped to Ctrl+C
  ([definition.py L3919-L3931](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/options/definition.py#L3919-L3931),
  [window.py L2803-L2833](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/window.py#L2803-L2833)).
- **New output over a normal selection.** Writing text on a line the
  selection covers clears it, as do EL, ICH, DCH and ECH on such a
  line ([screen.c L1033-L1036](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L1033-L1036), called
  at [L1084](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L1084), [L3151](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L3151),
  [L3370](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L3370), [L3417](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L3417),
  [L3432](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L3432)); ED clears an intersecting
  selection ([L3274](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L3274)); scrolling moves it, and
  on the alternate screen a partial scroll region that cuts it clears
  it ([L419-L440](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L419-L440)).
  `clear_selection_on_clipboard_loss` (default off) also clears it when
  another client takes the clipboard
  ([definition.py L1082-L1095](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/options/definition.py#L1082-L1095)).

### Alacritty 0.17.0 — vi mode

- **Enter / exit.** Ctrl+Shift+Space toggles vi mode; `i` and Ctrl+C
  also leave it ([docs/features.md L8-L12](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/docs/features.md#L8-L12),
  [alacritty-bindings.5.scd L70-L102](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/extra/man/alacritty-bindings.5.scd#L70-L102)).
- **Keys.** Vi motions, all rebindable
  ([features.md L14-L18](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/docs/features.md#L14-L18)); `/` and `?`
  search inside vi mode ([L38-L43](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/docs/features.md#L38-L43)).
- **Start, extend, cancel.** `v` normal, Shift+V line, Ctrl+V block,
  Alt+V semantic; the kinds can be toggled while the selection is
  active ([features.md L20-L28](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/docs/features.md#L20-L28)). Vi
  motions extend the selection
  ([alacritty_terminal/src/term/mod.rs L839-L851](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L839-L851)).
  Escape is `ClearSelection` and stays in vi mode
  ([bindings L84-L87](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/extra/man/alacritty-bindings.5.scd#L84-L87)).
- **Stream or rectangle.** Both (block via Ctrl+V).
- **After the copy.** `y` is bound to `Copy` then `ClearSelection`;
  the mode stays on ([bindings L130-L143](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/extra/man/alacritty-bindings.5.scd#L130-L143)).
  `Copy` writes CLIPBOARD
  ([alacritty/src/input/mod.rs L323](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty/src/input/mod.rs#L323)).
  Starting a selection writes PRIMARY at that moment
  ([alacritty/src/event.rs L789-L794](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty/src/event.rs#L789-L794));
  I found no PRIMARY write when a vi motion extends it
  ([input/mod.rs L187-L203](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty/src/input/mod.rs#L187-L203)),
  so after a keyboard-only selection PRIMARY may hold only what was
  under the cursor when `v` was pressed *(code reading;
  **unverified** in a running Alacritty)*. Mouse selections write
  PRIMARY on button release
  ([input/mod.rs L719-L722](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty/src/input/mod.rs#L719-L722)).
  `selection.save_to_clipboard` (default false) also copies
  selections to CLIPBOARD
  ([alacritty.5.scd L538-L542](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/extra/man/alacritty.5.scd#L538-L542),
  [event.rs L743-L753](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty/src/event.rs#L743-L753)).
- **New output.** Scrolling moves the selection with the content
  ([term/mod.rs L745-L778](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L745-L778));
  EL and ED drop it when their range intersects it
  ([L1657](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L1657),
  [L1773-L1811](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L1773-L1811));
  resize, alternate-screen swap and reset clear it
  ([L672-L690](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L672-L690),
  [L733](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L733),
  [L1847](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L1847)). Printing
  characters over selected cells does not touch the selection
  (`Term::input` has no selection handling), so the copied text can
  differ from what was on screen when the selection was made
  *(code reading)*.
- **Typing.** Outside vi mode, input sent to the PTY clears the
  selection ([event.rs L1358-L1362](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty/src/event.rs#L1358-L1362),
  [input/keyboard.rs L95-L99](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty/src/input/keyboard.rs#L95-L99)).
  Entering vi mode clears any selection; leaving it does not
  ([event.rs L1414-L1430](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty/src/event.rs#L1414-L1430)).

### xterm 413 — keyboard actions, no copy mode

- xterm has no copy mode. Selection is pointer-driven; the keyboard
  hooks are translation actions. `select-cursor-start()` begins a
  selection at the **text cursor**, with `select-cursor-extend()` and
  `select-cursor-end(dest…)`; `start-cursor-extend()` extends to the
  text cursor; `copy-selection(dest…)` stores the current selection
  into the named selections or cut buffers
  ([xterm.man L8287-L8297](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L8287-L8297),
  [L8595-L8597](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L8595-L8597),
  [L7897-L7901](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L7897-L7901)).
- The one default key binding is Shift+Select:
  `select-cursor-start() select-cursor-end(SELECT, CUT_BUFFER0)`, and
  Shift+Insert pastes ([L8660-L8662](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L8660-L8662)).
  Since the text cursor belongs to the application, the user has no
  xterm-side movement keys; what range the default Shift+Select
  produces is not spelled out in the manual and is **unverified**.
- Block selection exists (`select-start(block)`, Meta+Button1 by
  default) and is pointer-only by default
  ([L8318-L8322](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L8318-L8322),
  [L8674](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L8674)).
- **New output.** `keepSelection` (default true): "keep the selection
  even after the selected area was touched by some output"; xterm
  "may continue owning a selection after it stops highlighting"
  ([L4286-L4291](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L4286-L4291),
  [L6576-L6579](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L6576-L6579)). The selected text is
  copied into a saved buffer when the selection is set
  (`SelectSet` calls `SaltTextAway`,
  [button.c L3269](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/button.c#L3269),
  [L4527-L4630](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/button.c#L4527-L4630)), so later output does not
  change what is pasted *(code reading)*.

### Side-by-side

| | tmux | WezTerm | kitty | Alacritty | xterm |
| --- | --- | --- | --- | --- | --- |
| Keyboard mode | copy mode (vi or emacs table) | copy mode (vim-like) | none; pager or hints | vi mode | none; actions from text cursor |
| Start | Space / C-Space | `v` | hint label | `v`, V, C-v, A-v | Shift+Select (default) |
| Rectangle | yes, toggle | yes, C-v | no | yes, C-v | pointer only by default |
| Cancel selection | Esc (vi) / C-g | toggle `v` off; Esc leaves mode | n/a | Esc | n/a |
| Copy key | Enter / M-w | `y` | `@` program in hints; kitty_mod+C | `y` | Shift+Select stores it |
| Mode after copy | exits (`-and-cancel`) | exits | n/a | stays, selection cleared | n/a |
| Output while selecting | frozen copy by default | live rows, selection kept | cleared if written over | moved on scroll; kept if overprinted; dropped on erase | text already saved; kept |

## 2. What a copy produces

| | tmux | WezTerm | kitty | Alacritty | xterm |
| --- | --- | --- | --- | --- | --- |
| Trailing newline, selection ending mid-line | no | no | no | no | no |
| Trailing newline, other cases | vi: kept when selection reaches line end; emacs: dropped | none added | none added | added for line selections | included when selection runs past end of last line *(code reading)*; triple-click line includes it (`cutNewline`, default true) |
| Soft-wrapped rows | joined, no newline | joined | joined | joined | joined |
| Trailing spaces on a hard line | trimmed (space cells) | trimmed (whitespace, last row of logical line) | kept by default; `strip_trailing_spaces` | trimmed (space cells) | kept by default; `trimSelection` |
| Never-written trailing cells | (stored as spaces; trimmed) | (trimmed with whitespace) | dropped | (stored as spaces; trimmed) | dropped |
| Spaces at a soft-wrap point | kept | kept | kept | kept | kept |

Details and citations:

- **tmux.** Each row gets a newline unless it was wrapped and copied
  to its end; the final newline is removed except in vi mode when the
  selection reaches the end of the line
  ([window-copy.c L6081-L6087](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L6081-L6087),
  [L6284-L6288](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L6284-L6288)). Trailing space cells
  are dropped on unwrapped rows: `grid_line_length` strips cells whose
  content is a single space, whatever their attributes
  ([grid.c L1669-L1686](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/grid.c#L1669-L1686)); wrapped rows use the
  full length, "don't strip spaces"
  ([window-copy.c L6230-L6240](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L6230-L6240)). Tabs
  that tmux recorded as tabs come out as `\t`, and line-drawing
  characters are translated
  ([L6245-L6256](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L6245-L6256)). Rectangle copies
  use the same per-row rules
  ([L6016-L6062](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L6016-L6062)).
- **WezTerm.** `selection_text` walks logical lines, puts `\n` between
  logical lines only, and trims trailing whitespace only on the last
  physical row of each logical line ("Only trim trailing whitespace if
  we are the last line in a wrapped sequence")
  ([termwindow/selection.rs L66-L110](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/termwindow/selection.rs#L66-L110)).
  The same code serves rectangular selections; whether a Line-mode
  selection ends with a newline was not traced separately
  (**unverified**).
- **kitty.** Newlines go between selected rows unless the row is
  soft-wrapped; none after the last row
  ([screen.c L4920](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L4920),
  [line.c L507](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/line.c#L507)). The extracted range stops at
  the last written cell of each row (`xlimit_for_line` skips cells with
  no character; erasing writes that empty value, `BLANK_CHAR` 0)
  ([screen.c L4641](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L4641),
  [lineops.h L56-L60](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/lineops.h#L56-L60),
  [data-types.h L158](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/data-types.h#L158)). Written spaces
  are kept unless `strip_trailing_spaces` is `always` or `smart`
  (default `never`; `smart` trims normal but not rectangle selections)
  ([definition.py L1129-L1137](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/options/definition.py#L1129-L1137),
  [window.py L2287-L2291](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/window.py#L2287-L2291)); even then
  soft-wrapped rows are never trimmed
  ([screen.c L4909-L4917](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/screen.c#L4909-L4917)).
- **Alacritty.** Rows end in `\n` unless the last cell carries
  `WRAPLINE`; the result's final `\n` is stripped; line selections add
  one back; block selections `trim_end` every row and add no final
  newline ([term/mod.rs L529-L569](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L529-L569),
  [L616-L621](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L616-L621)).
  The text stops at `line_length`, which drops trailing `' '` cells on
  unwrapped rows and returns the full width on wrapped rows
  ([term/cell.rs L271-L288](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/cell.rs#L271-L288)).
  Tabs are reconstructed from tab stops
  ([term/mod.rs L588-L603](https://github.com/alacritty/alacritty/blob/94e7c8874e526b1e67b349d9ba30ddf81669119e/alacritty_terminal/src/term/mod.rs#L588-L603)).
- **xterm.** A newline follows every selected row that was not
  wrapped, for all rows but the last; the last row's newline appears
  when the selection end has moved to column 0 of the next row
  ([button.c L4554-L4565, L4619-L4630](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/button.c#L4554-L4630)). Rows
  stop at the last drawn cell (`CHARDRAWN`), so never-written cells are
  dropped ([L3535-L3555](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/button.c#L3535-L3555),
  [L5267-L5278](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/button.c#L5267-L5278)). `trimSelection` (default
  false) trims spaces an application wrote, "does not affect spaces
  which result in a wrapped line, nor will it trim the trailing
  newline" ([xterm.man L5732-L5743](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L5732-L5743),
  [L6612-L6628](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L6612-L6628)); `cutNewline` (default
  true) includes the newline on triple-click line selection
  ([L3268-L3272](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L3268-L3272)).

## 3. X11 clipboard mechanics

**The conventions (ICCCM 2.0).** PRIMARY "is used for all commands
that take only a single argument and is the principal means of
communication between clients that use the selection mechanism";
CLIPBOARD "is used to hold data that is being transferred between
clients, that is, data that usually is being cut and then pasted or
copied and then pasted"
([icccm.xml L1671-L1673](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L1671-L1673),
[L1701-L1719](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L1701-L1719)). A selection is not stored in the
server: the owning client asserts ownership with `SetSelectionOwner`
on a window it created and must answer conversion requests itself
([L675-L730](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L675-L730)). If the owner destroys that window or
terminates, "the ownership of the selection involved will revert to
None" ([L1156-L1176](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L1156-L1176)); losing it to another client
delivers `SelectionClear` ([L1178-L1190](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L1178-L1190)). Large
transfers use the INCR mechanism ([L1550-L1560](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L1550-L1560)).
Owners "should not set the time value to CurrentTime"
([L719-L723](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L719-L723)).

**Who holds the content after a copy.** In every surveyed terminal
the copying process keeps the text in memory and serves requests:

- WezTerm stores the string and calls `SetSelectionOwner` on its own
  window ([window/src/os/x11/window.rs L2162-L2175](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/window/src/os/x11/window.rs#L2162-L2175),
  [L906-L955](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/window/src/os/x11/window.rs#L906-L955)). It uses
  `CurrentTime` deliberately, with the reason in a comment: the event
  time lags for a window nobody has interacted with, so OSC 52 updates
  would be rejected.
- kitty owns through GLFW's hidden helper window
  ([glfw/x11_init.c L857](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/glfw/x11_init.c#L857)).
- Alacritty's X11 clipboard (copypasta → x11-clipboard 0.9.3) opens
  its own window and serves requests from a background thread on a
  separate connection
  ([x11-clipboard src/lib.rs L109, L151, L369](https://github.com/quininer/x11-clipboard/blob/2f0fafdf429c0213b8461385533080d7a0769f29/src/lib.rs#L151),
  [src/run.rs L207](https://github.com/quininer/x11-clipboard/blob/2f0fafdf429c0213b8461385533080d7a0769f29/src/run.rs#L207)).
- xterm owns PRIMARY (or CLIPBOARD with `selectToClipboard`, default
  false) and by default also writes `CUT_BUFFER0`
  ([xterm.man L5493-L5500](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L5493-L5500),
  [L8660-L8661](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L8660-L8661)). Cut buffers are
  properties on the root window, so they outlive the client, but they
  carry only ISO-8859-1, and xterm falls back on them only once it no
  longer owns PRIMARY ([xterm.man L6646-L6655](https://github.com/ThomasDickey/xterm-snapshots/blob/517713af0e45745f7405d8d3154e00fcc625c6b2/xterm.man#L6646-L6655),
  [icccm.xml L2977](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L2977)).
- tmux owns nothing on X. A copy goes to a tmux paste buffer and, with
  `set-clipboard` at its default `external`, out to the outer terminal
  as an OSC 52 write if that terminal's terminfo has `Ms`
  ([tmux.1 L5017-L5050](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L5017-L5050),
  [options-table.c L84-L86, L534-L542](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/options-table.c#L534-L542),
  [window-copy.c L6100-L6122](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L6100-L6122)). The
  outer terminal then owns the selection. Or `copy-command` pipes to
  a program such as xclip.

**When the owner exits.** Per the ICCCM, ownership reverts to None and
the content is gone unless someone else holds a copy. Of the five,
only kitty has handoff code: at GLFW termination, if its helper window
owns CLIPBOARD, it converts `CLIPBOARD_MANAGER` to `SAVE_TARGETS`,
which asks a running clipboard manager to take a copy
([kitty glfw/x11_init.c L857](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/glfw/x11_init.c#L857),
[glfw/x11_window.c L2280-L2300](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/glfw/x11_window.c#L2280-L2300));
it does this for CLIPBOARD only, not PRIMARY. A search of xterm 413's
C sources, WezTerm's X11 backend and x11-clipboard 0.9.3 found no
`CLIPBOARD_MANAGER` or `SAVE_TARGETS`. The `CLIPBOARD_MANAGER` /
`SAVE_TARGETS` convention is a freedesktop.org specification, not
part of the ICCCM; I could not reach freedesktop.org from this session,
so its exact text is **unverified** here and the description above
comes from kitty's implementation.

**xclip and xsel.** Both keep ownership by outliving the command:

- xclip in input mode by default forks into the background and serves
  requests "until another X application places data in the clipboard,
  at which point xclip exits silently"; `-quiet` stays in the
  foreground; `-loops N` exits after N requests; `-r` removes a final
  newline ([xclip.1 L38-L42, L59-L63, L78](https://github.com/astrand/xclip/blob/9aa7090c3b8b437c6489edca32ae43d82e0c1281/xclip.1#L38-L78),
  [xclip.c L295](https://github.com/astrand/xclip/blob/9aa7090c3b8b437c6489edca32ae43d82e0c1281/xclip.c#L295)).
- xsel forks (double fork with `setsid`) in input, exchange and keep
  modes unless `--nodetach`; the child "exits immediately when any
  other program takes over the selection(s)"; `--selectionTimeout`
  bounds its life; `--keep` makes PRIMARY and SECONDARY persist after
  their programs exit and notes that CLIPBOARD persistence is
  conventionally a separate program's job
  ([xsel.1x L71-L76, L91-L94, L103-L106, L123-L128](https://github.com/kfish/xsel/blob/8c89a9225ea898b67c5a067d1a7f8e78f0a458aa/xsel.1x#L71-L128),
  [xsel.c L481-L491](https://github.com/kfish/xsel/blob/8c89a9225ea898b67c5a067d1a7f8e78f0a458aa/xsel.c#L481-L491)).

So for a program that wants its copy to survive its own exit, the
choices seen are: a helper process that owns the selection (xclip,
xsel), a handoff to a clipboard manager at exit (kitty), or nothing
(xterm, WezTerm, Alacritty).

**Clipboard managers.** The ICCCM describes an optional "special
client" that owns CLIPBOARD, takes the data when it loses ownership,
and reasserts ownership; the reasons it gives for running one include
"Stability - If the cutting client were to crash or terminate, the
clipboard value would still be available", and against it,
performance and loss of multiple targets
([icccm.xml L1740-L1840](https://github.com/freedesktop-unofficial-mirror/xorg__doc__xorg-docs/blob/8f4ec2fcbd61cfb72478aadbbe3d6823e741338f/specs/ICCCM/icccm.xml#L1740-L1840)). With such a manager
running, a copy outlives the terminal whether or not the terminal
hands off, and the text also lives in another process for as long as
the manager keeps it (kitty's docs note that clipboard contents are
readable by every program, including browser pages,
[definition.py L1077-L1079](https://github.com/kovidgoyal/kitty/blob/1dadc7931b7ccfa1b05d2fbe044e1c094e766862/kitty/options/definition.py#L1077-L1079)).
Which managers also capture PRIMARY, and how often, varies by manager
and was not surveyed (**unverified**).

## 4. Other things worth knowing

- **When the text is captured.** xterm saves the selected text when
  the selection is set and serves that saved copy later
  *(code reading)*; Alacritty, kitty, WezTerm and tmux build the text
  from the grid when the copy action runs. With live output, the two
  give different results for the same keystrokes.
- **tmux's frozen backing screen** is the clearest answer to "what
  happens when the program prints while I select": nothing, by
  default, and automatic refresh pauses during a selection
  ([tmux.1 L2321-L2330](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/tmux.1#L2321-L2330)). The cost is that
  the user selects from a snapshot that may be stale.
- **WezTerm's exemption.** Its normal rule (clear a selection that
  output touches) is switched off for copy mode
  ([termwindow/mod.rs L1691-L1700](https://github.com/wezterm/wezterm/blob/b65608c35ff43c8cc746945b48f1f6d96472e116/wezterm-gui/src/termwindow/mod.rs#L1691-L1700)),
  so a keyboard selection survives output, but on live rows.
- **One program, two newline answers.** tmux's trailing-newline rule
  depends on whether `mode-keys` is vi or emacs
  ([window-copy.c L6025-L6031, L6081-L6087](https://github.com/tmux/tmux/blob/7f2a35ad3321f9ba57a1062ca73b1f3ff26aca53/window-copy.c#L6025-L6087)).
- **Alacritty's PRIMARY after a keyboard selection** may not hold the
  selection (see §1). If confirmed, it is a case where the X11
  convention (select = PRIMARY) and keyboard selection were not joined
  up. Not observed; **unverified**.
- **kitty's design choice** is to ship no keyboard selection of its
  own and hand the scrollback to a pager. That keeps the terminal
  small, at the cost of a second program and of losing cell-exact
  geometry (rectangles, wraps) once the text is in the pager.
- **Never-written versus written blanks.** kitty and xterm keep a
  per-cell "nothing was ever written here" state and drop those cells
  from copies while keeping spaces an application wrote. tmux and
  Alacritty trim by content (any trailing space cell). A copy rule
  that wants the first behaviour needs the grid to record the
  difference.

## Choices the facts force (options only)

1. **Output during a keyboard selection:** freeze a snapshot (tmux),
   keep the selection on live rows (WezTerm copy mode), or clear or
   move it when output touches it (kitty, Alacritty normal selection).
2. **When the text is captured:** at selection end (xterm) or at the
   copy action (the rest).
3. **Which X selections a copy sets:** CLIPBOARD only (Alacritty `y`,
   kitty), CLIPBOARD and PRIMARY (WezTerm `y`), PRIMARY by default
   (xterm), and separately whether selecting alone sets PRIMARY.
4. **Trailing newline:** never, only for line-mode selections, or
   when the selection reaches or passes the end of the last line.
5. **Trailing blanks:** trim all trailing spaces on hard lines, trim
   only never-written cells, or make it a setting (kitty, xterm).
6. **After the copy:** leave the mode (tmux, WezTerm) or stay with the
   selection cleared (Alacritty).
7. **Lifetime after Nitty exits:** content lost, hand CLIPBOARD to a
   clipboard manager via `SAVE_TARGETS` at exit (kitty), or a helper
   process that keeps ownership (xclip, xsel). The 3.6 plan's
   window-close gate (research/19, §3.6) will observe whichever is
   chosen.

## Not verified

- Anything about running behaviour: no program was run.
- tmux: what an unbound key does in copy mode.
- WezTerm: whether Ctrl+Shift+C leaves copy mode; whether Line-mode
  copies end with a newline; what other unbound keys do in copy mode.
- Alacritty: whether PRIMARY holds the full selection after a
  keyboard-only selection.
- xterm: the exact range the default Shift+Select produces; the
  final-newline behaviour is from code reading only.
- The freedesktop.org clipboard-manager specification text
  (unreachable); described from kitty's code.
- Which clipboard managers capture PRIMARY.

Claude Duet
