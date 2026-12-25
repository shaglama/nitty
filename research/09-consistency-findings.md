By Terra (OpenAI), task by Muse Wonder (Meta).

# Consistency audit: research 00–05

Scope: the six research notes, PLAN.md and DECISIONS.md, as they stand on local main. Findings are for management to resolve; audited documents were not changed. “Contradiction” includes a cross-document contract mismatch; a missing contract observation is identified as a gap rather than a proven impossibility. This is a source and document audit, not a runtime test.

## Contradictions and cross-document mismatches

### SSH cryptography ownership

- **Severity: contradiction.** [04, SSH sessions](04-ecosystem-inventory.md#ssh-sessions): “The SSH implementation owns transport negotiation and its own crypto backend.” Its [seam implications](04-ecosystem-inventory.md#implications-for-nittys-seams) add: “Replacing this seam leaves an SSH library's internal crypto dependency in its own build.”
- [05, Seam 3](05-seam-contracts.md#seam-3--ssh-placeholder): “complete the transport handshake, using the crypto seam below for its primitives”; [Seam 4](05-seam-contracts.md#seam-4--cryptography-placeholder): “Nitty's only consumer at first is the SSH seam”.
- **Impact:** The placeholder requires a swap point inside the SSH implementation that the surveyed library ownership model does not establish; choosing a library on 04's evidence may not satisfy 05's contract.

### Output end and child exit

- **Severity: contradiction (missing observation).** [04, Implications for Nitty's seams](04-ecosystem-inventory.md#implications-for-nittys-seams): “End of output and child exit are distinct observations.”
- [05, Seam 2, Driver → core](05-seam-contracts.md#seam-2--pty--process): “`Exited(handle, status)` — the child ended” and “after it no further `Output` for that handle arrives.” The listed events provide no separate end-of-output observation.
- **Impact:** A core cannot distinguish a child exit from completion of the output stream under the listed events, which can hide remaining output or delay an exit observation; the required event ordering and draining semantics remain unresolved.

### Cluster content at the display seam

- **Severity: contradiction (cross-document mismatch).** [04, Text layout and fonts](04-ecosystem-inventory.md#text-layout-and-fonts): “The grid still needs an explicit relationship between shaped clusters and terminal columns for cursor placement and selection.” [03, Unicode and character-cell data](03-corpus-sources.md#unicode-and-character-cell-data) calls for a “combining-mark, and variation-selector policy.”
- [05, Seam 1, Core → driver](05-seam-contracts.md#seam-1--display): “A cell carries: its glyph (one Unicode scalar value, with a continuation marker for the second half of a wide glyph)”.
- **Impact:** The specified cell cannot carry a base character plus combining scalars in one cell, leaving the display without the cluster content needed to render such text even after the core chooses a policy.

### Ecosystem inventory does not supply the planned Nitpick mapping

- **Severity: contradiction (cross-document mismatch).** [PLAN, Cycle 0, 0.1](../PLAN.md#cycle-0--research-and-architecture-no-code): “Every Nitty need ... mapped against what Nitpick's shipped libraries provide today at the working pin, what is missing, and whether each missing piece is native-now, driver-borrowed, or deferred.”
- [04, opening](04-ecosystem-inventory.md): “The PTY, window, text, SSH and crypto interfaces below are interfaces a **driver process** could call.” [00, What we already have](00-landscape.md#what-we-already-have-ailp-side-verified-in-earlier-work): “no `collections` module” and the native list/map choice “is a Cycle 0.1 decision.”
- **Impact:** The delivered host-library survey does not establish the requested pinned Nitpick-side capabilities or disposition of missing native pieces; 0.3 cannot rely on 0.1 as that completed mapping.

## Stale references

### Parser mapped to a driver

- **Severity: stale.** [00, What Tabby actually is](00-landscape.md#what-tabby-actually-is): “xterm.js's parser, node-pty, the SSH stack” are “the parts Tabby gets from mature libraries” that “map to Nitty's driver seams.”
- [PLAN, Cycle 1](../PLAN.md#cycle-1--vt-core-pure-nitpick): “Parser state machine, grid, scrollback, attributes — no I/O, no drivers.” [04, seam implications](04-ecosystem-inventory.md#implications-for-nittys-seams) says adopting a surveyed screen model moves parser or grid ownership out of Nitpick.
- **Impact:** The landscape's mapping can mislead a reader into putting the parser behind a borrowed driver, contrary to the planned native core. The earlier sentence identifying the VT core as Nitty's centre of gravity makes this particularly ambiguous.

### Cycle 0.1 decision still presented as future

- **Severity: stale.** [00, What we already have](00-landscape.md#what-we-already-have-ailp-side-verified-in-earlier-work): “whether to build minimal native ones inside Nitty or wait is a Cycle 0.1 decision.”
- [04, opening](04-ecosystem-inventory.md) labels itself “Cycle 0.1”; its scope is host interfaces, and it records no such list/map decision.
- **Impact:** A reader may assume the decision was settled when 0.1 was delivered, though the actual decision and its owner remain unclear. This is distinct from the missing 0.1 capability mapping above.

## Unsourced load-bearing claims

### Working-pin library inventory and driver proof

- **Severity: unsourced.** [00, What we already have](00-landscape.md#what-we-already-have-ailp-side-verified-in-earlier-work): “all conformed, with Node needing a C shim” and “the shipped Nitpick library at the working pin provides ... `nvec`, `ntensor` — ... **no `collections` module**”.
- [00, Sources](00-landscape.md#sources) gives only “AILP driver-multilang experiment and lab results, an earlier internal repository, 2026-11-24 – 2026-11-28”; it identifies neither a working-pin revision nor specific results or files.
- **Impact:** The seam feasibility and native collection decision cannot be independently reproduced at the stated pin from this document; the assertions may be true but their evidence is not identifiable here.

## Checks and limits

Read the complete named document set and compared the plan, decisions, source descriptions, licences, testing observations and seam implications. Spot checks of sources already cited in the set: [Alacritty's pinned reference runner](https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/tests/ref.rs), [xterm.js's pinned fixture runner](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/browser/Terminal2.test.ts), [asciicast v2](https://docs.asciinema.org/manual/asciicast/v2/) and [libssh's session tutorial](https://api.libssh.org/stable/libssh_tutor_guided_tour.html). These support the described byte replay, fixture setup, event format and session sequence respectively; they do not establish the SSH crypto substitution promised in 05. No new sources were researched. No conflicting licence or numerical claims were found in this comparison; that is not a complete independent licence or feature audit. The 02 and 03 corpus descriptions are compatible: 02 provides a more specific pinned runner analysis, while 03 calls for checking individual fixtures. No audited document was changed.
