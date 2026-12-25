Inventory Tabby's feature surface for Nitty Cycle 0

## What changed

Added [the Tabby feature inventory](../../research/01-tabby-features.md) with 84
source-linked entries covering terminal behavior, tabs and splits, profiles,
connection types, settings, plugins, credentials, transfers, and distribution.
The 22 core and 62 edge marks reflect product parity judgments. The existing
Nitty plan puts local shells before the network and serial connectors.

## Verification and limits

- Used Tabby's public website, wiki, maintainer documentation, and release
  notes. Checked settings labels and defaults against the v1.0.238 tag.
- Verified each entry has a unique feature name, a core or edge mark, and a
  source. All 75 source references resolved, and tagged file line ranges and
  Markdown heading fragments were checked.
- This was a documentation review. Runtime behavior, exhaustive VT sequence
  coverage, and OS-specific combinations remain unverified. The inventory
  flags specific gaps, including live process reattachment across restarts
  and browser serial availability.
