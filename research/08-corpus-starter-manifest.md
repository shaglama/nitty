By Luna (OpenAI), task by Muse Wonder (Meta).

# Cycle 1 starter corpus manifest

This is a source manifest and adoption order, not a vendoring decision. Cycle 1 should begin with Nitty-authored byte-stream cases whose expected cells, cursor and replies are reviewed independently. External suites below are pinned references and selective translation sources. Keep each translated case's provenance and label the expected behavior as standards-based or an explicit compatibility choice.

## Recommended source set

### 1. Nitty-authored golden streams (primary corpus)

- **Identity/location:** New, versioned cases under Nitty's future test tree; no upstream source revision.
- **Licence/adoption:** Nitty-authored, repo's applicable licence. Store only short stimuli and explicit expected results; no third-party corpus content is needed.
- **Coverage:** Deterministic parser and grid fundamentals, including cursor-only effects and terminal replies.
- **Consumption:** Feed exact output bytes to a fixed-size, initialized core; compare every cell (character, attributes and wide-cell state), final cursor, relevant modes and ordered reply bytes. Include chunk-boundary variants without changing expected outcomes.
- **Observability gap:** None by design: each case states the cursor and, when queried, reply bytes explicitly. Keep screen assertions even on reply cases.

### 2. Alacritty reference recordings — selective, independently specified comparisons

- **Identity/location:** Alacritty `v0.15.1`, release commit `0c405d5`; reference runner and examples in [`alacritty_terminal/tests/ref.rs`](https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/tests/ref.rs) and [`alacritty_terminal/tests/ref/`](https://github.com/alacritty/alacritty/tree/v0.15.1/alacritty_terminal/tests/ref). Terminal crate declares Apache-2.0 in its [manifest](https://github.com/alacritty/alacritty/blob/v0.15.1/alacritty_terminal/Cargo.toml).
- **Licence/adoption:** Apache-2.0 permits reuse subject to its conditions and notices; for Cycle 1, prefer reference-only or independently authored equivalents. If particular fixture bytes or expected grids are copied later, preserve applicable notices and verify each fixture's provenance and licence; the crate licence alone should not be treated as proof that every fixture has identical provenance.
- **Coverage:** Real captured output streams exercising styled cells, editing, origin mode and application redraws. The suite's pinned examples are richer than minimal parser cases.
- **Consumption:** Extract/replay the byte recording at its declared geometry and compare cell state. A Nitty adapter must normalize only documented representation differences, not erase meaningful attributes.
- **Observability gap:** The reference grid omits current and saved cursors; its mock listener drops events. Nitty must add final-cursor assertions and ordered reply-byte assertions itself. A recording that contains output after a query cannot prove the query reply was correct.

### 3. xterm.js escape-sequence fixtures and tests — selective translation

- **Identity/location:** xterm.js `6.0.0`, release commit `f447274`; paired fixtures in [`fixtures/escape_sequence_files/`](https://github.com/xtermjs/xterm.js/tree/6.0.0/fixtures/escape_sequence_files), runner in [`src/browser/Terminal2.test.ts`](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/browser/Terminal2.test.ts), plus parser and input-handler tests at that tag. Project licence: [MIT](https://github.com/xtermjs/xterm.js/blob/6.0.0/LICENSE).
- **Licence/adoption:** MIT permits copying with its notice and disclaimer retained. Prefer translating small cases into Nitty-authored input and expected records, with source and compatibility rationale attached; review fixture-specific provenance notes before copying expected files.
- **Coverage:** Useful parser transitions, insert/delete and wrapping behavior. Paired `.in`/`.text` files provide concrete streams and screen text at 80x25.
- **Consumption:** Fixture runner feeds UTF-8 through a pseudo-terminal and reads terminal rows after a marker. Nitty should instead use exact bytes, explicit geometry, and assertions against its model; account for the pseudo-terminal and UTF-8 decoding in the original harness when translating.
- **Observability gap:** Expected `.text` compares row text while ignoring trailing whitespace; it does not establish final cursor, attributes or reply bytes. Add each needed assertion in Nitty.

### 4. Unicode 17.0.0 property and grapheme data — targeted data adoption after policy choice

- **Identity/location:** Unicode Character Database `17.0.0`, [`EastAsianWidth.txt`](https://www.unicode.org/Public/17.0.0/ucd/EastAsianWidth.txt), [`auxiliary/GraphemeBreakTest.txt`](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakTest.txt), and, if emoji width policy is in scope, [`emoji/emoji-data.txt`](https://www.unicode.org/Public/17.0.0/ucd/emoji/emoji-data.txt). Pin the release directory, not `latest`.
- **Licence/adoption:** Unicode License v3 / Unicode Terms of Use apply; retain supplied notices and terms if redistributing data. The grapheme file is conformance data; East Asian Width and emoji files are property inputs, not a terminal-width oracle.
- **Coverage:** Grapheme segmentation and character properties that inform display width. They do not settle Nitty's ambiguous-width, emoji-presentation, combining-at-column-zero or variation-selector behavior.
- **Consumption:** A parser/grid harness should have focused assertions on code-point attachment, occupied cells and cursor movement only after Cycle 0 architecture selects those policies. A grapheme conformance reader is a separate test from VT byte parsing.
- **Observability gap:** These files contain no terminal frames, cursor outcomes or reply bytes. Nitty must define and assert all terminal-specific results itself; defer wholesale conformance until policy and implementation scope are fixed.

## Sources not selected as an automated Cycle 1 corpus

- **esctest2:** Thomas Dickey's repository (use the commit pinned in `research/02-testing-landscape.md`, `2798f12149a19c3295e9b4853ab2da4b2eff1b2b`); GPL-2.0. It is an executable terminal-side suite, not a static replay corpus. Its cursor-query, reply and screen-rectangle assertions are useful design references, but do not import its code or tests into Nitty. A Nitty-native adapter could be considered separately; early core tests can directly inspect the model and reply buffer.
- **vttest:** Maintained source is published at [invisible-island.net/vttest](https://invisible-island.net/vttest/); the maintainer documents BSD terms after agreement with the original author. It is an interactive C program with human-visible instructions, not deterministic expected records. Use as later manual display smoke testing or inspiration; do not make it a Cycle 1 automated dependency.
- **asciinema recordings and `script` transcripts:** The asciicast v2 format and util-linux `script` timing format can inform a future recording importer, but neither supplies expected grids, cursor results or reply assertions. Do not adopt public recordings without a clear per-recording reuse licence and provenance. Create Nitty recordings when a repeatable session is useful.

## First ten cases, in adoption order

Fix one modest geometry (for example 10 columns by 4 rows), initial modes and a documented 1-based external / 0-based internal cursor convention. Expected frames must include blank cells and cursor location. These are proposed authored cases, not claims that an upstream fixture is a complete oracle.

1. **Printable bytes and ordinary advance:** `abc` at home. Establish baseline cell placement, untouched blanks and cursor after a simple stream.
2. **CR and LF independently:** Write on a middle row, then CR, then LF in separate cases/checkpoints. Make carriage-return and line-feed effects explicit instead of assuming LF implies CR.
3. **CUP default and explicit coordinates:** Exercise omitted parameters and a non-default row/column. Catch parameter defaults, origin convention and final cursor directly; use the esctest2 CUP case as a reference only.
4. **Erase in line:** Write a patterned row, move within it, and test erase-to-end, erase-to-start and whole-line modes. Compare erased cell contents and attributes, not just visible text.
5. **SGR persistence and reset:** Write differently styled adjacent cells, reset, then move onto a blank cell. Check stored foreground/background/rendition and cursor with no post-move glyph to reveal it.
6. **Insert and delete characters:** Seed a short row, position inside it, insert and delete counts including omitted/default count. Compare every shifted and vacated cell; use xterm.js paired fixture behavior as reference.
7. **Scroll region and scroll up:** Set a partial region, fill rows with distinct markers, scroll, and verify both region movement and unaffected outside rows. This tests stateful grid operations without a full-screen recording.
8. **Save, restore, then write:** Save at a non-home position, move elsewhere, restore, and write a marker. The write exposes restore position even in implementations whose grid snapshots omit cursor.
9. **Device status cursor report:** Position the cursor, send DSR 6, assert exact ordered CPR reply bytes and unchanged/expected frame plus final cursor. A visible frame alone cannot detect a bad reply.
10. **Combining mark and wide character boundary:** Place a base plus combining mark and a width-two character near the right edge. Assert cell occupancy and cursor only after recording the Cycle 0 width/wrap policy; if undecided, keep this as a blocked policy probe rather than a normative golden.

The tenth item is deliberately policy-gated. If Cycle 0 has not decided the relevant Unicode placement and wrap semantics when Cycle 1 starts, replace it temporarily with a second explicit scrolling/editing boundary case and keep Unicode examples labelled exploratory. Do not let an upstream emulator's current behavior silently decide Nitty's policy.

## Adoption sequence

1. Write and review the first small authored cases before importing any upstream files; they define the harness contract and reveal parser/grid gaps directly.
2. Use Alacritty recordings and xterm.js fixtures as candidate stimuli, translating only cases whose expected semantics Nitty has chosen and whose provenance is clear.
3. Add Unicode 17 data only when the matching width/grapheme scope is settled; record the exact UCD release and preserve its notices.
4. Keep esctest2 reference-only during Cycle 1. Consider vttest for later interactive display checks and asciicast/script replay only when a recording importer has a defined expected-result format.
