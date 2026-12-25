Survey grid and scrollback storage for Nitty Cycle 0.3

The [survey](../../research/07-grid-scrollback-survey.md) compares cell layout, retention limits, width changes, damage tracking and Unicode representation across Alacritty, WezTerm, kitty, xterm.js and libvterm. It presents two native storage options for Muse and identifies a display-contract question about preserving combining text.

Checked all 23 versioned upstream file references, internal links and reference labels. Traced resize, eviction and damage handling in source, including the main/alternate distinction and the libvterm embedding callbacks. Runtime behavior and memory costs remain unverified because this assignment was a source survey.
