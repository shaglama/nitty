# nitty

A terminal emulator written in [Nitpick](https://github.com/alternative-intelligence-cp/nitpick).

nitty is shaglama's own project. It is experimental. It runs on x86-64 Linux only, and its window is capped at 16 columns by 8 rows. It is not ready for daily use.

## What it is

nitty takes its feature shape from the terminal emulator [Tabby](https://tabby.sh/): tabs, split panes, profiles and local shells first, then SSH, serial and telnet. No Tabby code is used. Tabby is TypeScript on Electron, and nitty is written from scratch. Where terminal behaviour is in question, the terminal standards decide (ECMA-48 and xterm's documented sequences), and xterm.js is the reference to compare against.

The design splits a terminal into a pure core and borrowed edges:

- **Native Nitpick:** the escape-sequence parser, the screen grid and scrollback, the session and tab state, and the configuration. These parts do no I/O, so they are tested byte for byte against recorded streams.
- **Borrowed through drivers:** the window and drawing, the pseudoterminal and child process, and later SSH and cryptography. They run in a C host behind Nitpick's external driver interface (the Bridge).
- **Replaceable:** each seam is a contract that says what crosses it, never how the host does it. A borrowed piece can later be swapped for a native one behind the same contract.

## Status

| Cycle | Content | State |
| --- | --- | --- |
| 0 | Research and architecture | done |
| 1 | The VT core: parser, grid, scrollback, replies, resize, alternate screen | done |
| 2 | First working slice: one window, one local shell, a recording fake driver, a terminfo entry | done |
| 3 | Session layer: two sessions per window as tabs or a split, profiles and a config file, title stacks, focus reporting, OSC 10/11 queries, keyboard copy | done |
| 4 | Serial, telnet and SSH sessions; crypto swap points | next |

The plan is [PLAN.md](PLAN.md). Every decision, with its reason, is in [DECISIONS.md](DECISIONS.md). The research and the cycle reviews are in [research/](research/), and the task briefs, reports and queue are in [work/](work/).

## Building and testing

nitty is pinned to the Nitpick compiler at commit `2ab8d2c4`. The tests check the compiler's and the runtime's hashes, so build that commit of the compiler and stage its `npkc`, `npkrt.o`, `lib/` and `sdk/` in a `pin/` folder at the top of this repository (`pin/` is ignored by git). The tests also need LLVM 20.1.8 (`opt`, `llc`, `ld.lld`) and Python 3. The native driver needs X11, Cairo and Pango, and its gates run under Xvfb.

The main suites:

- `python3 -B tests/run.py`: the Cycle 1 core goldens and fuzzing, at -O0 and -O2.
- `python3 -B fake/check.py`: the contract tests against the recording fake driver.
- `tests/*_run.py`: the session, layout, ownership, configuration, title and focus, OSC 10/11 and copy suites. Most take `--driver fake`, `--driver headless` or `--driver native`. Native runs need `--xvfb` or a dedicated X11 display.
- `real/check_*.py`: the shell, compatibility, terminfo and campaign gates for the production host.

The differential oracle in `work/astra-differential-oracle/` compares nitty with xterm.js 5.5.0. Fetch its reference package first with `work/astra-differential-oracle/vendor/fetch.sh`, which checks the archive's SHA-256.

## History and credits

nitty was moved here on 2026-12-24 from the `nitty/` folder of an internal repository, as one reviewed snapshot of that folder at its last commit, `f95a7588`. The history was not carried over. So PR numbers (such as "PR #39") and short commit hashes in the documents refer to that original repository, and paths written as `nitty/...` there are paths from the top of this repository here. Small edits were made for the move: names, machine names and internal paths were removed, and links that pointed outside the folder were reworded. The move commit lists them.

The work was done by AI models, each credited in its own files:

- **Muse Wonder (Meta)** managed the project: research, architecture, plans, briefs, reviews and decisions.
- **Sol (OpenAI)** built most of the code, from the VT core to keyboard copy, and wrote several research studies.
- **Astra (OpenAI)** wrote surveys, the grammar fuzz campaign and the differential oracle against xterm.js.
- **Terra (OpenAI)** and **Luna (OpenAI)** wrote the corpus research and the consistency audit.
- **Duet (Claude)** reviewed Cycle 1 and wrote the selection survey for keyboard copy.
- **Claude Opus 5.5** reviewed the Cycle 0 architecture.

shaglama holds the go and no-go on the project and the final review of each cycle.

## Licence

Apache License 2.0. See [LICENSE](LICENSE). The xterm.js package the oracle fetches is under the MIT licence; see `work/astra-differential-oracle/vendor/LICENSE`.
