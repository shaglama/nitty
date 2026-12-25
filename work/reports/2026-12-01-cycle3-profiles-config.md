Add launch configuration and named profiles to Nitty

By Sol (OpenAI), task by Muse Wonder (Meta).

## Launch format

Use `python3 -B nitty/real/launch.py --config ./nitty.conf --profile desk`.
A supplied file must be a readable regular file. With no launch options,
Nitty uses the existing hardcoded defaults and skips the configuration
handshake. An empty file also selects those defaults. With a file and no
profile selector, the launch uses its base settings. A supplied profile
name must match a section.

Base lines precede the first section. A section opens with `[name]` and
extends through the next section or end of file. Names are case-sensitive
and contain 1–32 ASCII letters, digits, underscores or hyphens. Sections
are unique. Within the base or a section, each key may appear once. The
selected section overrides the base key by key. The selected values apply
to every PTY spawned by that launch.

A setting uses its first `=` as the separator. Outer ASCII spaces are
trimmed from lines, keys and values. Blank lines and whole-line `#`
comments are accepted. LF, CRLF and a final unterminated line are accepted.
Values are byte literals. Quotes, dollar signs, backslashes and additional
`=` characters have their literal meaning. TAB separates arguments in
`args`. The other spawn fields require a single nonempty value without TAB.
A control byte other than TAB, a line terminator or a CR before LF is
invalid. All sections are validated, including unselected ones.

Configuration problems write `config: <problem>` to stderr and exit 20.
Line-specific errors include the one-based file line number. Refusal
precedes window or PTY creation and sends no spawn settings to the host.
Program existence, execution and directory accessibility are handled at
spawn through the existing PTY failure path. A relative configured
directory uses the launcher's `--cwd` as its base.

## Settings reference

| Key | Type and accepted range | Default |
| --- | --- | --- |
| `program` | Literal executable pathname or command name for `execvp`, 1–247 bytes within line cap | Launcher's program argument, or `$SHELL` with `/bin/sh` as fallback |
| `args` | 0–8 arguments after the program name, split at literal tabs, up to 250 bytes total within line cap. Each argument is nonempty. An empty value supplies zero arguments. | Arguments after the launcher's program, or `-i` for its default shell |
| `cwd` | Literal absolute or relative directory, 1–251 bytes within line cap | `--cwd`, which defaults to the launcher's working directory |
| `columns` | One or two decimal digits, 1–16 | 8 |
| `rows` | One or two decimal digits, 1–8 | 2 |
| `foreground` | RGB `#RRGGBB`, case-insensitive hex | `#c0c0c0` |
| `background` | RGB `#RRGGBB`, case-insensitive hex | `#000000` |
| `color0` | RGB `#RRGGBB` | `#000000` |
| `color1` | RGB `#RRGGBB` | `#800000` |
| `color2` | RGB `#RRGGBB` | `#008000` |
| `color3` | RGB `#RRGGBB` | `#808000` |
| `color4` | RGB `#RRGGBB` | `#000080` |
| `color5` | RGB `#RRGGBB` | `#800080` |
| `color6` | RGB `#RRGGBB` | `#008080` |
| `color7` | RGB `#RRGGBB` | `#c0c0c0` |
| `color8` | RGB `#RRGGBB` | `#808080` |
| `color9` | RGB `#RRGGBB` | `#ff0000` |
| `color10` | RGB `#RRGGBB` | `#00ff00` |
| `color11` | RGB `#RRGGBB` | `#ffff00` |
| `color12` | RGB `#RRGGBB` | `#0000ff` |
| `color13` | RGB `#RRGGBB` | `#ff00ff` |
| `color14` | RGB `#RRGGBB` | `#00ffff` |
| `color15` | RGB `#RRGGBB` | `#ffffff` |

`program`, `args` and `cwd` override their corresponding launcher
defaults independently. The window uses the configured geometry for
its first open and negotiates later resizes through the existing display
seam. Palette entries 16–255 come from the existing cube and grayscale
ramp. Cycle 3.5 can use the effective pair passed to `install_palette`
for display slots 256 and 257. The child gets `TERM=xterm` and primary
DA is `63;22`.

## Bounds and ownership

| Bound | Reason |
| --- | --- |
| 4,096 file bytes | Allows a base and four typical complete profiles, including 115 setting slots and space for local paths and argument lists. A one-byte read past the cap distinguishes an exact fit from overflow. |
| 255 bytes per line, excluding LF or CRLF | Fits a long local path or a short argument vector. The length fits in the low eight bits of each packed byte span. The full-line check includes comments and padding. |
| Four named profiles, each name up to 32 bytes | Covers multiple named local launch choices and needs only four 32-bit source spans and a 32-byte selector slot. Only one profile is active per launch. |
| 23 keys per base or profile | The exact schema above. A fixed 23-slot table and a per-section bitmask cover every setter and duplicate check. |
| Eight arguments plus the executable | Covers short shell and tool invocations in ten pointer slots including the null terminator. |

The v1 handshake appends feature bit `0x2`. A host advertises it when the
launcher supplied a path or profile. Operations 17 and 18 carry the config
bytes and the validated spawn projection before the display opens. The
file is read directly into the 16,384-byte Bridge mapping. Its reserved
800-byte request prefix leaves all source bytes beyond the maximum
789-byte projected request. The GET reply occupies at most 4,160 bytes
including its header, selector and oversize probe byte. It ends at offset
5,248 in the mapping. Nitpick uses borrowed byte views and fixed spans.
It converts argument separators to NUL in the wire projection. The host
deserializes the projection once. The PTY, title and resize paths have no
configuration entry point.

The shared accounting rises from **37,776 to 39,824 of 40,960 bytes**.
The added 2,048-byte allowance covers the measured 864-byte Linux host increment
(from 6,728 to 7,592 bytes for three 256-byte fields, ten argv pointers,
the cwd pointer, state and alignment), the 92-byte Nitpick config record, the 312-byte load coroutine,
and transient structured state and headers. The existing Bridge buffer
holds the file, selector and projected fields. At the pin, the startup
dispatch coroutine records total at most 2,440 bytes including the session
run, open, config load, call, Bridge dispatch, wait and read. This is
inside the standing 8,192-byte runtime scratch allowance. The 84 KiB
per-session and 208 KiB aggregate envelopes still apply.

## Verification

Pin `3a45b7c4`, LLVM/LLD 20.1.8. Counts are per optimisation level unless
stated otherwise.

| Gate | -O0 | -O2 |
| --- | ---: | ---: |
| Config on recording fake, including exact spawn projection and 258 palette slots | 36/36 | 36/36 |
| Configured production PTY and Cairo image surface | 1/1 | 1/1 |
| Session | 38/38 | 38/38 |
| Seam contracts, recording fake and Linux image-surface adapter | 16/16 each | 16/16 each |
| Ownership, recording fake and Linux image-surface adapter | 7/7 each | 7/7 each |
| Layout, recording fake and Linux image-surface adapter | 6/6 each | 6/6 each |
| Cycle 1 byte, grid, and parser goldens | 33/102/235 | 33/102/235 |
| Reply-ring partial drain and refill | 1/1 | 1/1 |
| Cycle 1 byte and grid fuzz | 10,000 streams, 256 × 120 grid steps, 0 findings | 10,000 streams, 256 × 120 grid steps, 0 findings |
| Terminfo gate and cited replay evidence | 224 claims matched, 7 byte / 34 parser / 9 session cases | 224 claims matched, 7 byte / 34 parser / 9 session cases |
| Cycle 2.5 campaign across fake and Linux adapter | 8 mixed, 10 fault, 2 × 3,000-round soaks | 8 mixed, 10 fault, 2 × 3,000-round soaks |
| Production shell, Bash, less and Vim with injected display input | 4/4 | 4/4 |

Each soak checks state and pacing over 3,752 resizes and 14,283 writes.

The configured production PTY ran the selected shell with literal arguments
and a relative configured directory, verified `TERM` and the 10×4 PTY,
and drew a 120×88 surface. The image check sampled default foreground
via reverse video, default background, and ANSI blue after the child
sent OSC 4, 10 and 11 setters. All three pixels matched. The public
launcher also rejected an explicitly missing file with the expected
stderr diagnostic and status 20 before consulting the X11 display.

The native X11 check is included in `python3 -B nitty/tests/config_run.py --xvfb`.
Xvfb could not open a local listener, including on the approved retry.
The production PTY and Cairo image evidence used the prior local test shim
with an image size probe. The actual X11 window and XTest input are pending
a host-side rerun. The archived differential oracle verified its 221 recorded differences.
The archived grammar resync script still fails its
pre-Cycle 1.7 `OSC hard` expectation. The script, core parser and replay
binary source are identical to the local base.

The first Linux build exposed a C feature-macro error from pulling the
file reader into the public window header. Scoping the include to the
two driver translation units resolved it. The local image probe also
initially looked for rendered bytes in the wrong working directory.
The runner now places probe invocations in the fixture directory. No
Nitpick compiler faults were found.

## Calibration

| Source or test file | Lines |
| --- | ---: |
| `src/config.npk` | 255 |
| `src/session.npk` | 1,367 |
| `fake/config.h` | 97 |
| `fake/driver.c` | 648 |
| `fake/wire.h` | 31 |
| `real/adapter.c` | 348 |
| `real/driver.c` | 496 |
| `real/host.h` | 97 |
| `real/launch.py` | 128 |
| `real/terminal.c` | 164 |
| `real/xprobe.c` | 151 |
| `tests/config_cases.py` | 103 |
| `tests/config_run.py` | 125 |

The configuration fixture runner's backend times were 0.781 s at -O0
and 2.479 s at -O2 in this checkout.
