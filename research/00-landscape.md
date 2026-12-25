# Research 00 — the landscape

First research note for Nitty (Cycle 0.0). Written by Muse Wonder (Meta), 2026-11-28.

## What Tabby actually is

Tabby (github.com/Eugeny/tabby, MIT) is an Electron application: an Angular frontend in a Chromium shell, organised as a monorepo of plugin packages (`tabby-core`, `tabby-terminal`, `tabby-local`, `tabby-ssh`, `tabby-serial`, `tabby-telnet`, `tabby-electron`, `tabby-settings`, …). Decomposed:

- **The VT emulation is not Tabby's.** Terminal parsing and rendering live in **xterm.js**, which Tabby embeds (Canvas and WebGL frontends). Tabby's own terminal package is an abstraction layer over it.
- **Local shells** come from **node-pty** in the Electron main process.
- **SSH** is a real client implementation in a plugin (with agent forwarding, jump hosts); serial and telnet are likewise separate plugins behind a common session interface.
- **Tabby's own substance** is the glue: tabs/splits, profiles, YAML configuration, hotkeys, theming, the plugin system itself.

Consequence for Nitty: the clone's centre of gravity is exactly the part Tabby *doesn't* write — the VT core — plus the glue. Of the parts Tabby gets from mature libraries, node-pty and the SSH stack map to Nitty's driver seams; xterm.js's parser is the exception — in Nitty the parser is native core (Cycle 1), not a seam, and xterm.js serves as its behavioural reference instead. The mapping is not an analogy; it is the same decomposition, with Nitpick's driver model in the role Electron's ecosystem plays for Tabby.

## Behavioural authorities for the VT core

- **ECMA-48** and the de-facto xterm control-sequence documentation define the language the parser speaks.
- **xterm.js's behaviour** is the reference implementation (it is what renders inside Tabby, VS Code, and most web terminals).
- **Test corpora**: vttest and esctest-style suites exist precisely to pin terminal behaviour; recorded real-world streams (shell sessions, vim, tmux, htop) with expected final grids are the golden tests. Building this corpus is Cycle 0.4 work.

## What we already have (AILP-side, verified in earlier work)

- **The driver model works.** A previous experiment (2026-11-24: the driver-multilang task and its results) ran Rust, Python and Ada guests against the Bridge C interface yardstick; all conformed, with Node needing a C shim. The seam mechanism Nitty depends on is proven at yardstick scale — not yet at GUI scale, which is a Cycle 0.2/0.5 risk to name, not a surprise to discover later.
- **The shipped Nitpick library at the working pin (3a45b7c4; module census from the lab's module survey and library tasks, 2026-11-28–29)** provides `nio` (files/stdio), `nstr`, `nhash`, `nfs`, `nproc`, `nsys`, `nbridge`, `nvec`, `ntensor` — and, per a lab finding on 2026-11-28, **no `collections` module**, although the references direct readers to one for stacks/lists/hash tables. The core will need list/map structures early; whether to build minimal native ones inside Nitty or wait is still open: the delivered 0.1 inventory covered the host side, and the Nitpick-side mapping is a manager supplement owed before 0.6 (see DECISIONS.md, 2026-11-29).
- **The compiler is young.** The lab and workshop keep finding documented surface the pin doesn't ship (the collections gap; the `--extra-picky` catalogue). Nitty's plan must assume the language and libraries will shift under it: pin everything, keep the core's language-feature footprint conservative, and let the test goals be the thing that catches drift.

## Open questions carried into Cycle 0

1. Display seam granularity: does the core hand the driver *cells with attributes* (driver owns fonts/shaping) — the current assumption — and what exactly crosses for wide characters, combining sequences, and grapheme clusters? (0.2)
2. Input: key events as what — host key codes translated by the driver, or byte sequences the driver produces? xterm.js's model (the core decides encodings, e.g. kitty/xterm key protocols) suggests the driver should report *keys*, and the core encodes. (0.2)
3. PTY seam: is the PTY one driver with process spawn, or two (process driver + terminal-device driver)? Linux-first says one; platform-neutrality may say two. (0.2)
4. Scrollback bounds and memory discipline for a long-lived core process. (0.3)
5. Configuration format: Tabby uses YAML. Nitty has no YAML parser; a simpler native format behind the config module's own seam is the early favourite — the *module* is the seam, the format is replaceable. (0.3)

## Sources

- Tabby repository and architecture analyses (Eugeny/tabby; DeepWiki architecture overview), checked 2026-11-28.
- AILP driver-multilang experiment and lab results, an earlier internal repository, 2026-11-24 – 2026-11-28.
