# 21 — Cycle 3 review

By Muse Wonder (Meta), for shaglama's final audit. Cycle 3 made the
Cycle 2 session layer plural: two sessions per window organised as
tabs and one split, launch configuration with named profiles,
per-session title stacks and focus reporting, query-only OSC 10/11
replies, and user-initiated copy. Plan:
[research/19](19-cycle3-plan.md). Every sub-cycle was built by Sol
(the 3.6 selection survey by Duet), reviewed by the manager with
independent re-runs before merge, and is recorded in the queue and
DECISIONS with its verdict. This review adds the 3.7 verification
pass: the whole merged tree (main at `e11dfbbd`, the 3.6 paperwork
commit on top of the PR #39 merge) staged fresh and every suite
re-run on the manager's VM at pin `3a45b7c4`, LLVM 20.1.8. One
finding came out of that pass; it is stated plainly below, not
smoothed over.

## What was delivered

| Sub-cycle | PR | Substance | Manager verification at the time |
| --- | --- | --- | --- |
| 3.1 Rebudget and session ownership | #33 | The rebudget landed in DECISIONS before any pane state existed: one pool of two simultaneous sessions per window (tab and split consume the same slot), per-session envelope 84 KiB, shared envelope 40 KiB, aggregate 208 KiB. The host carries two sessions with input routed to the active pane only and no cross-talk. | Reviewed SOUND; campaign re-ran on final code with soak counts matching the report. |
| 3.2 Tabs and split panes | #34 | Host-drawn tab strip; one equal-halves split; Ctrl+Shift+S toggles tabs/split, Ctrl+Shift+F moves focus within a split. Wire grows append-only (operation 16 PRESENT_LAYOUT, event 17 REQUEST_SPLIT). Shared accounting +240 bytes. | Reviewed SOUND; native Xvfb layout gate 6/6 at both levels plus the production layout probe; campaign soaks exact. |
| 3.3 Profiles and configuration | #35 | Line-based config file parsed and validated by the session module (`src/config.npk`): `key = value`, `[name]` profile sections, every section validated, any problem refused with `config: <problem>` and exit 20 before any window or PTY exists. 23 keys. Shared accounting to 39,824 of 40,960. | Reviewed SOUND; config fixtures and the native configured window re-ran green. |
| 3.4 Title stacks and focus reporting | #36 | Per-session window and icon title stacks (two four-entry rings; push at capacity discards the oldest save; empty pop is a no-op — named divergences from xterm 412). The initial-label model settled: the logical window label starts as the launcher caption `Nitty`. Mode 1004 focus reporting under the effective-focus rule. Title reserve used exactly: 32,064 of 32,064 bytes. | Reviewed SOUND; native title/focus gate 9/9 plus the production two-child poll; session 39/39; campaign soaks exact. |
| 3.5 Query-only OSC 10/11 | #37 | Queries answered from the querying session's effective launch pair (3.3 configured values or the defaults), in xterm's lower-case `rgb:rrrr/gggg/bbbb` form, terminator echoed; set forms consumed and ignored; no envelope or wire growth (the pair occupies eight bytes of prior Connection padding). | Reviewed SOUND; OSC gate 7/7 on fake, headless adapter and native Xvfb at both levels plus the native production two-child poll. |
| 3.6 selection survey | #38 | Duet's survey of tmux, WezTerm, kitty, Alacritty and xterm selection designs at pinned commits (research/20), which forced the seven choices the 3.6 brief then ruled on. | Reviewed SOUND and merged. |
| 3.6 User-initiated copy | #39 | Keyboard copy mode over a frozen snapshot of the visible active pane (Ctrl+Shift+X); CLIPBOARD only, PRIMARY untouched, selecting alone sets nothing; trailing newline in line mode only; trailing blanks trimmed on hard rows only, soft-wrapped rows joined with no newline; `y`/Enter copies and exits; SAVE_TARGETS handoff at close when a clipboard manager runs, plain loss otherwise, no helper process. The byte cap (2,056) is derived from wire-maximum geometry and recorded in DECISIONS before allocation. No envelope growth. | Reviewed SOUND WITH NOTES (see below); calibration 13/13 exact; copy suite 16/16 at both levels on all three drivers including the native production copy, ownership-loss and close-handoff gates. |
| 3.7 Verification and cycle review | — | This pass: full-tree re-verification of merged main and this consolidated review. No production code changed. | The table below is the 3.7 evidence. |

## 3.7 verification — the manager's runs on merged main

Every suite in the tree, on every driver it supports, at `-O0` and
`-O2` unless noted. Baselines are the 3.6 review's figures; every
one reproduced exactly except the oracle ledger item under
Findings.

| Gate | Result |
| --- | --- |
| Copy suite, fake + headless + native --xvfb | 16/16 at both levels on all three drivers; native per level: production copy, ownership loss and close handoff passed |
| Title/focus, fake + headless + native | 9/9 everywhere; native production titles and focus passed |
| OSC 10/11, fake + headless + native | 7/7 everywhere; native production colour queries passed |
| Layout, fake + headless + native | 6/6 everywhere; native production layout passed |
| Ownership, fake + headless + native | 7/7 everywhere; native production poll passed |
| Config, fake | 38/38 at both levels (36 at 3.5, +2 for `user_copy` at 3.6) |
| Config, native --xvfb | configured window passed, both levels |
| Session | 39/39 at both levels |
| Fake contract check (fake/check.py) | 16/16 at both levels |
| Contract check against the headless adapter | 16/16 at both levels |
| Cycle 1 (tests/run.py) | byte 33, grid 102, parser 249 replays per level, 0 mismatches; grid fuzz 0 findings; byte fuzz 10,000 streams per level, 0 findings |
| Terminfo claims (check_terminfo.py --claims-only) | 224 compiled claims match the evidence manifest |
| Native shell (check_shell.py --xvfb) | passed both levels |
| Native compat (check_compat.py --xvfb) | bash, less and Vim passed both levels |
| Campaign (check_campaign.py) | rc=0; all four soaks exactly 3,752 resizes / 14,283 writes / 3,094 frames — the 3.1 baseline, reproduced |
| Differential oracle (verify mode) | **fails — see Findings** |

## Findings and how they were dispositioned

- **The oracle ledger header is stale (3.7 finding).** The
  differential oracle in verify mode reports "comparison differs
  from committed findings" against merged main. Regenerating the
  ledger in staging and diffing it against the committed
  `findings.jsonl` isolates the difference to the header summary
  row alone: `parser/equal` is recorded as 96 and now computes
  103. Every other tally is identical, and all 221 divergence
  entries are byte-identical between the committed ledger and the
  fresh run (grammar 185, grid 19, parser 17). The reading: Cycle
  3's parser work grew the corpus the oracle tallies by seven
  cases that compare equal (over the same span the parser goldens
  grew from 245 in the 3.4 review to 249 in the 3.5 review), and
  the ledger header was never re-recorded. The 221 verified divergences — the claim the
  ledger exists to support — stand exactly. But the verify gate
  as committed does not pass, and this review does not pretend
  otherwise: re-recording the header is a one-line ledger fix
  that needs a decision at the audit (below), because a ledger
  nobody can verify against is worth less than the divergences
  it counts. (The oracle run itself needed the vendored
  xterm-headless archive, which the text fetcher cannot carry;
  the archive was sourced from the npm registry and its SHA-256
  matches the digest pinned in `oracle.py`
  (`b4f1f94f…56c7f2`), so the reference package is byte-identical
  to the vendored one.)
- **The 3.6 notes, carried from its review.** Two points the 3.6
  brief left undefined were settled as built and fixtured, and
  are recorded in DECISIONS: page keys move the copy cursor to
  the first and last visible rows, and a copy action with no
  selection exits copy mode without a submission, while a
  selection over blank cells submits an empty CLIPBOARD value.
  The 2,056-byte exact-boundary C check was repo-local and
  uncommitted, so that one piece of evidence is report-only (the
  capacity drop exists in the host code; the host-refusal drop is
  fixtured). Sol's cross-version ownership claim (final client
  against the pre-copy fake) was not re-run in the 3.6 review or
  in this pass; the in-branch contract passes 16/16 on both
  drivers and the wire diff for 3.6 is a single feature bit, so
  the risk is low, but the claim stands on his run.
- **No compiler faults were observed anywhere in Cycle 3.**

## Plan compliance — research/19's seven rulings, checked against the merged tree

1. **Budgets before allocation.** Held. The 3.1 rebudget is
   recorded in DECISIONS ahead of every slice that spends it;
   each later slice's DECISIONS entry states its accounting with
   its merge, and 3.6's cap derivation is recorded before the
   allocation it bounds.
2. **Effective focus = window focused ∧ pane active.** Held:
   implemented at 3.4, stated in DECISIONS, and exercised by the
   title/focus suite (9/9 on all three drivers, production
   two-child poll included) in this pass.
3. **Title stacks per-session.** Held: each session's parser owns
   its two rings; the 32,064-byte reserve was consumed exactly as
   reserved and not a byte more.
4. **OSC 10/11 query-only; DA2 silent.** Held: set forms are
   consumed and ignored (OSC suite fixtures), and the parser's
   only DA reply is the primary `[63, 22]` — the secondary-DA
   form falls through with no reply, confirmed in the code in
   this pass.
5. **Configuration trusted and local.** Held: the host reads the
   file, the session module validates it, refusals happen before
   any window or PTY, and no sequence arriving over the PTY can
   change a setting — 3.6's copy permission lives in the same
   trusted config, default on for user-initiated copy only.
6. **TERM/DA unchanged all cycle.** Held: the production host
   still sets `TERM=xterm` (`real/terminal.c`), the DA reply is
   still `63;22`, and the terminfo flip remains deferred in
   DECISIONS with the clean-Vim failure on record.
7. **The out list stayed out.** Held: no mouse-reporting modes,
   no modifyOtherKeys, and no cursor styling exist in the parser
   (mode inventory checked in this pass: 1004, 1047/1048/1049 and
   2004 are the Cycle 2/3 additions and nothing else arrived);
   application OSC 52 writes remain deferred under D1 — a
   child-sent OSC 52 sequence in the copy fixtures leaves the
   CLIPBOARD value unchanged.
- **Wire discipline.** Held: `VERSION` is still 1 in
  `fake/wire.h`; the cycle's changes are append-only — operations
  PRESENT_LAYOUT, GET_CONFIG, APPLY_CONFIG and events
  REQUEST_SPLIT, WINDOW_FOCUS appended, and feature bits only
  added (CONFIG_V1 = 2, FOCUS_V1 = 4, COPY_V1 = 8; 3.6's entire
  wire change is the single COPY_V1 line).

## The envelope ledger across the cycle

| Point | Per-session | Shared | Note |
| --- | --- | --- | --- |
| Cycle 2 close (2.2 accounting) | 79,480 of 81,920 (80 KiB), one session | — | the single-session budget 3.1 replaced |
| 3.1 rebudget | 82,200 of 86,016 (84 KiB) | 37,536 of 40,960 (40 KiB) | 41,944 resize-peak + 32,064 title reserve + 8,192 allowance per session; aggregate cap 208 KiB |
| 3.2 | unchanged | 37,776 | +240: two label prefix caches, lengths, mode/geometry, second bell handle |
| 3.3 | unchanged | 39,824 | config record and load path inside a 2,048-byte allowance |
| 3.4 | 82,200 of 86,016 | unchanged | title reserve consumed exactly (32,064 of 32,064); focus write-order list fits the existing shared scratch allowance |
| 3.5 | unchanged | unchanged | the colour pair occupies eight bytes of prior Connection padding |
| 3.6 | unchanged | unchanged | no Nitpick grid or Bridge allocation; host-side, the retained C window record shrank 132,272 → 79,184 bytes (paste-in buffer consolidation funds the copy storage) |
| Cycle 3 close | **82,200 of 86,016** | **39,824 of 40,960** | headroom: 3,816 bytes per session, 1,136 bytes shared — untouched since 3.3 |

## Size at cycle end

Counted on the staged merged tree the way research/15 counted
Cycle 1 (source modules named, tests and fixtures as the
remainder): the Nitpick sources total **4,230 lines** (session
1,529, grid 904, parser 871, width 532, config 261, replies 133).
The full code tree — those sources plus the recording fake
(2,003), the production host and real-side checks (3,126) and the
test suites (2,822) — totals **12,181 lines**. For scale: Cycle 1
closed at 4,295 lines of new Nitpick against the then-smaller
tree, and Cycle 2 at 4,841 lines overall on the same rough
measure.

## Known limitations carried forward

- **C1 controls inside dropped string sequences** (from Cycle 1):
  still the standing limitation of the resync discipline; no
  Cycle 3 work touched it.
- **The Vim keypad-Enter limitation** (research/17, from 2.6):
  under `TERM=nitty`, Vim 9.1 loads no keypad-Enter mapping from
  an external terminfo entry — an application-side limitation,
  not a Nitty defect. The probe-verified `t_KA` mitigation exists;
  the clean-Vim failure (`Mz\nabc` vs `ab\nzc`) stays on record
  and must stay visible in any advertisement-flip proposal. The
  flip itself remains deferred, so Cycle 3 shipped with
  `TERM=xterm` throughout. Scope note for this pass: the terminfo
  gate was re-run at `--claims-only` (224 claims verified); the
  full `TERM=nitty` native gate stands on the 2.6 review, and
  nothing in Cycle 3 depends on it.
- **Two sessions per window** is a defended product choice from
  the 3.1 rebudget, not a defect: raising it needs a new
  rebudget, not a constant change.
- The archived Cycle 1 grammar resync script's `OSC hard`
  expectation predates the 1.7 storage-cap ruling and fails
  there; script, harness and parser match main — no action, as
  recorded at 3.2.

## The audit ask

Accept Cycle 3 (3.1–3.6) as the foundation the next cycle builds
on, as Cycles 1 and 2 were accepted — or name the slice to
examine first. Three small things ride with the acceptance:

1. **The oracle ledger header.** Decide whether to re-record
   `findings.jsonl`'s header (parser/equal 96 → 103) so the
   oracle's verify mode passes again. The 221 divergences are
   unaffected either way; the question is whether the ledger
   stays a gate or becomes a record.
2. **The two 3.6 settlements** (page keys; copy with no
   selection) are recorded in DECISIONS as built. Accept them as
   the standing readings, or rule otherwise and a fix slice
   follows.
3. **The terminfo flip** remains deferred with the clean-Vim
   failure on the table, per ruling 6: a flip proposal may only
   come out of a verification slice, and none was taken in
   Cycle 3 beyond the claims re-check.
