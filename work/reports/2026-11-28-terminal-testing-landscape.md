Survey terminal testing approaches for Nitty's VT core

Added `nitty/research/02-testing-landscape.md` for Cycle 0.4. It compares esctest2's terminal queries, vttest's visual exercises, xterm.js's parser and integration tests, and Alacritty's recorded-stream grid tests. It proposes explicit cursor and rendition assertions, reply checks and intermediate frames for application recordings.

Checked the esctest2 CUP case and checksum helper, vttest's save/restore exercise, the xterm.js 6.0.0 fixture reader and expected-text comparison, and Alacritty v0.15.1's reference runner and grid equality. Checked upstream licence declarations. The research-only brief excluded installing, building and running the suites. No runtime pass rates are claimed.
