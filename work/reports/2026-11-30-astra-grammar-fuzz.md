Exercise the Cycle 1 grammar and query ordering at both optimization levels

By Astra (OpenAI), task by Muse Wonder (Meta).

## Coverage

| Campaign | Seed | Streams per level | Wall time for both levels |
| --- | --- | ---: | ---: |
| Mixed grammar | `0x41535452` | 100,000 | 261.23 s |
| Query/mode interleavings | `0x51555259` | 5,000 | 12.59 s |
| Dropped-sequence comparisons | `0x44524f50` | 680 | 2.95 s |

All 105,680 cases passed at each optimization level. Each mixed and
targeted stream ran in two chunks. In 6,831 mixed streams the split
fell inside a UTF-8 scalar. An additional 1,050 whole-stream replays
per level checked chunk independence. Timings exclude compilation.

| Mixed family | Emitted per level | Mixed family | Emitted per level |
| --- | ---: | --- | ---: |
| Cursor | 117,431 | Scroll and margins | 117,259 |
| SGR | 116,951 | Ground text | 116,802 |
| Edit | 116,696 | Escape | 116,659 |
| C0 | 116,602 | Query | 116,588 |
| Charset and shifts | 116,473 | Mode | 116,473 |
| OSC | 116,415 | Erase | 116,197 |

A separate generator pass counted 100,000 distinct mixed byte strings
and 5,000 distinct targeted byte strings. Maximum expected reply lengths
were 63 and 96 bytes respectively, within the 128-byte FIFO. The
targeted pass emitted 25,000 mode changes and 50,000 queries per level.

Each mixed stream has 8–20 productions, with omitted, zero, one,
in-range, 65535 and 65536 operands. Each ordered stream has five
set/reset operations and ten queries. The query generator keeps an
independent model of ANSI 4 and DEC 1, 5, 6, 7, 25, 66 and 2004.
It predicts each mode report from the latest assignment or initial
value. DA, status, size and both cursor report forms use the Cycle 1.3
reply contract. The targeted streams keep the cursor at home on an
11-column, 3-row primary screen with default margins. Mixed streams
also switch screens and use the position-independent query forms.

The two levels receive identical chunks. After each chunk the existing
replay checker verifies grid and cursor bounds, retained row and byte
caps, the final visible row’s wrap link, cell spans and continuation
attributes, parser bounds and reply-ring bounds. At stream end the
harness compares the serialized primary and alternate cells, history,
cursor, pending wrap, margins, wrap links, mode bits, rendition, labels,
active screen and reply FIFO across levels. It compares reply bytes
against the expected concatenation for every stream. Every hundredth
mixed or ordered case also runs as one chunk at each level.

For the dropped-whole decision of 2026-11-29, each boundary case starts
with a populated label and a styled wide cell. It inserts one sequence
before a generated suffix, splits inside that sequence, and compares
the final snapshot with the same prefix and suffix joined directly.
The 680 insertions per level cover 120 CSI soft-length, 120 CSI field-count,
40 CSI hard-limit, 40 ESC hard-limit, 240 OSC soft-length and 120 OSC
hard-limit cases. The OSC soft-boundary set uses selectors 0/1/2 with
both BEL and ST termination.

## Findings and scope

Zero compiler faults, traps, timeouts, invariant failures, reply
mismatches, chunk-control differences or optimization-level differences
were observed. All boundary controls matched. There were no failing
streams to reduce.

The semantic oracle covers replies and dropped-sequence equivalence.
For mixed-stream cell content, cross-build agreement and fixed invariants
can miss a shared rendering error. The wrap check covers the terminal
row’s outgoing link, with the other visible and history links included
in the snapshot comparison. This campaign uses fixed geometry and checks
completed streams on the local x86-64 Linux build.

## Re-run

From the repository root with the staged Nitpick pin and LLVM/LLD 20.1.8:

```sh
python3 -B -u nitty/work/astra-grammar-fuzz/campaign.py
python3 -B -u nitty/work/astra-grammar-fuzz/resync.py
```

Both commands verify the compiler/runtime checksums and backend tool
versions. They use the repo-local LLVM tree under `.local/llvm2018`
when present, otherwise the tools on PATH. The harness stages the existing
replay source in a temporary directory and selects its full two-screen
serializer for multi-chunk input. It imports the merged core from local
main `16fc69a`. The generator, harness and wall-time transcripts are in
`nitty/work/astra-grammar-fuzz/`.
