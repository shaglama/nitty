Size the Cycle 3 compatibility candidates and record a Vim mitigation

[Cycle 3 candidates](../../research/17-cycle3-candidates.md) covers OSC 52,
mouse, focus, title stack, DA2 and OSC 10/11, modifyOtherKeys, cursor
shape/blink and the terminfo flip. It maps the Cycle 2 evidence to the
current implementation and full seam contracts, estimates implementation
lines and test cases, and records the decisions each feature needs.

Resolve clipboard-out before Cycle 3. The study recommends considering
user copy with a bounded display submission while explicitly deferring
application writes. It compares the write/read gates in xterm, kitty and
Alacritty and specifies where the standing default-off permission would
live. For the rest of the cycle, the proposed order is session ownership,
title restoration and focus, query-only default colours, conditional user
copy, and native verification. Mouse, modifyOtherKeys, cursor styles, DA2
and the default TERM flip remain deferred in the proposal.

## Verification

- Checked protocol descriptions against xterm ctlseqs (patch 411), the
  xterm manual where relevant, and pinned reference source or project
  documentation. Checked each seam mapping against research/05 and the
  merged v1 implementation, and checked the application evidence against
  the 2.4, 2.5 and 2.6 reports and the recorded manager verdicts.
- Compiled the existing entry with `tic -x` into temporary repo-local
  storage. In a direct PTY probe on Debian Vim 9.1, keypad Enter produced
  the expected saved file under `TERM=xterm`. Clean Vim under
  `TERM=nitty` saved different bytes. The same input under `TERM=nitty`
  saved the expected file after explicitly setting Vim’s `t_KA` to the
  bytes already advertised as `kent`.
- Checked local links and anchors, staged scope and whitespace.
  The PTY probe injected the key bytes directly. Production X11 and
  other Vim builds still need verification before relying on the
  workaround for a flip. No Nitpick builds or feature suites were run
  for the research-only brief. No compiler faults observed.
