# Brief — Cycle 3.3: profiles and configuration

Worker: Sol. Plan: [research/19](../../research/19-cycle3-plan.md)
§3.3 and ruling 5 (configuration is trusted and local). Builds on
3.1 ownership and 3.2 layout. Pin `3a45b7c4`, both levels, standing
test goals (research/12). Sequenced after 3.2; do not start until
3.2 is merged.

## Shape

- The **host reads the configuration file** at launch (the host is
  trusted local code; file I/O stays host-side). The **session
  module parses and validates** the bytes — parsing is Nitpick
  work, fixture-testable without a filesystem, under the same
  bounded, fail-visible discipline as the rest of the codebase.
- Format: a line-based `key = value` text format of your design
  within these rules — one setting per line, comments and blank
  lines allowed, named profile sections that override base keys,
  values literal (no variable expansion in this slice).
- **Fail visible, never half-apply.** Malformed syntax, an
  oversized file, an overlong line, an unknown key, a duplicate
  key, or a requested profile that does not exist each refuse the
  launch with a diagnostic naming the problem. No config file at
  all is not an error: today's hardcoded behaviour is the default
  profile, bit for bit.

## Settings in scope

Only settings the program already takes, given a file home:

- Spawn: program, arguments, working directory.
- Initial geometry: columns and rows, inside the wire limits.
- Palette defaults: default foreground and background (the pair
  3.5's OSC 10/11 replies will answer from) and the 16-colour
  palette the display contract's `set_palette` carries.
- Profile selection by name at launch; a profile overrides only
  the keys it names.

Everything else stays out: no per-key keybindings, no font or
window-chrome settings, no clipboard permission yet (that key's
home is designed here only if it costs nothing — the setting
itself arrives, if ever, with 3.6's brief and the D1 ruling).

## Bounds

- Caps, each defended in the report from the format's own needs
  and accounted against the shared envelope: file size, line
  length, number of profiles, number of keys. Config parsing
  allocates nothing outside the recorded budgets.
- Ruling 5 is absolute: nothing arriving over the PTY — no escape
  sequence, no child output, no title — can change, reload or
  select a setting. There is no runtime reload in this slice.

## Gates

- Fixtures at both levels: a full valid config, a minimal config,
  no config (defaults), and one fixture per refusal above, each
  asserting the diagnostic names the problem.
- A profile-driven native session matching its fixture: the
  spawned program, initial geometry and palette defaults all
  observable in the production window.
- All prior suites green unchanged, including with no config
  file present (the default path is the regression gate).

## Report

`work/reports/2026-12-01-cycle3-profiles-config.md`: the format
as built, the settings inventory (every key, its type, range and
default — this table is the reference later slices cite), the
caps and their defences, case counts per suite per level with
the calibration table, and every surprise dispositioned. No
compiler faults expected; report any immediately if one appears.
