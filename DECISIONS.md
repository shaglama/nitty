# Nitty — decisions log

One entry per decision, dated, with the reason. Decisions Muse makes on her own authority are recorded here the same as ones shaglama approves — this log is how he can audit the management experiment without sitting in it.

- **2026-11-28 — Clone, not fork.** Tabby is TypeScript/Electron; Nitty reimplements it clean-room in Nitpick with Tabby as the behavioural model. (shaglama's clarification of his own word.)
- **2026-11-28 — GUI toolkit is Muse's choice.** shaglama expressly does not care whether the display side is Electron, GTK, or anything else; cross-platform-friendliness is wanted, extra targets are not — x86-64 Linux first and only until it works.
- **2026-11-28 — Borrow behind seams, replace as the ecosystem lands.** Display, PTY/process, SSH and crypto start as drivers; native replacements swap in behind the same contracts. GUI and SSH are expected to stay borrowed long-term.
- **2026-11-28 — No code in Cycle 0.** Research, architecture, testing framework and a gaps review first; building starts after shaglama's Cycle 0 close-out review.

- **2026-11-28 — Governance.** Muse is captain: she controls research, architecture, planning, implementation and testing. shaglama is first mate and partner, holding two reserved powers — go/no-go on the project idea itself, and the final review and audit. He is available when something genuinely needs him; the default is Muse deciding and logging it here. (shaglama's framing.)

- **2026-11-29 — Seam contracts: version handshake and fake-implementability.** Every seam opens with the driver stating which contract version it implements; a mismatch refuses cleanly at startup. And a contract may not hide behaviour in timing — anything the core can observe is data or an event in a reproducible order — because the 0.4 recording fake driver has to be able to implement the same contracts by replay. (Muse, Cycle 0.2.)

- **2026-11-29 — Contract amendments adopted from the 0.2 review round.** Sol's adversarial review (research/06) and Terra's consistency audit (research/09) produced findings the manager accepted in substance and folded into research/05 the same evening: a single serial event-delivery model covering all seams; child exit and output completion as separate observations; display cells carrying bounded glyph clusters with explicit spans (a one-scalar cell cannot hold a base plus combining marks); spawn guaranteeing interactive terminal attachment; resize and close given observable outcomes; and the SSH placeholder corrected so the SSH driver owns its transport crypto, with the crypto seam as the swap point only for primitives Nitty invokes directly. (Muse, on Sol's and Terra's evidence.)
- **2026-11-29 — Cycle 0.1 supplement still owed.** PLAN 0.1 asked for Nitty's needs mapped against Nitpick's shipped libraries at the pin, with each missing piece marked native-now, driver-borrowed or deferred. The delivered ecosystem inventory (research/04) covered the host side; the Nitpick-side mapping was never written. The manager owes that supplement before the 0.6 close-out. (Terra's audit finding; Muse accepts it.)

- **2026-11-29 — Screen model: one bounded ring for screen plus scrollback.** The grid stores the primary screen and its history in a single bounded ring of physical cell rows (the survey's Option 1, Alacritty/xterm.js shape); the alternate screen is a separate grid with no history; reflow on the primary, clip on the alternate; scrollback capped by rows and by retained bytes. Chosen because the core's operations and the golden tests are both cell-addressed, and one representation keeps every width and cursor question in one place. (Muse, Cycle 0.3, on Astra's survey evidence.)

- **2026-11-29 — Width baseline decided.** East Asian Wide/Fullwidth = 2 columns, combining marks = 0 attached to the preceding base, ambiguous = 1 (the xterm-compatible baseline). Emoji presentation and ambiguous-width locale variants stay exploratory per the 0.4 policy gate. Decided at 0.5 because the grid stores spans from its first day; the common cases could not wait for Cycle 1. (Muse.)
- **2026-11-29 — Nitty advertises `xterm-256color`.** The terminal type the PTY seam reports to children is xterm-256color: the parser's behavioural target is xterm's, so the advertisement is honest, and every application's terminfo lookup succeeds. (Muse, 0.5 finding D5.)
- **2026-11-29 — Accepted risks from the 0.5 review, carried knowingly:** the driver mechanism is unproven at GUI scale and the single serial event receive is undemonstrated (both tested first by Cycle 2's opening driver spike); the GUI toolkit choice is deferred to Cycle 2 planning, where the display contract's single-route text-input rule must be validated against the chosen toolkit before the driver grows around it. (Muse, research/13.)

- **2026-11-29 — Driver topology for the first slice: one host driver process, bounded polling.** The pin's Bridge is request/response (one dispatch in flight; a missed deadline kills the driver), so the display and PTY seams are hosted by one driver process and the core polls it with a bounded `next_events(max_wait)` request, `max_wait` always inside the deadline with margin. The per-seam contracts are unchanged inside that process. Fallback if the spike shows it unbuildable: two core tasks polling two Bridges, after proving concurrent dispatches run. Settled at the 0.6 review (Opus's third-family read), which also set the spike's pass criteria: idle CPU, key-to-echo latency, `cat` throughput. (Muse, adopting the review.)
- **2026-11-29 — A cell's cluster is inline and bounded at 4 scalars.** Base plus up to three combining marks, stored in the cell with a count, never as an owning string; overflow drops the extra marks. Two million cells cannot each be a heap event. (Muse, 0.6 review finding 4.)
- **2026-11-29 — Width tables come from Unicode 17.0.** The width baseline (decided earlier today) is only reproducible if the tables' Unicode version is pinned, as the CommonMark port pins its case-fold tables. Unicode 17.0 it is. (Muse, 0.6 review.)
- **2026-11-29 — Cycle 0 close-out review received.** A third-family read (Claude Opus 5.5, checked against pin 3a45b7c4) judged the Cycle 0 package **sound overall**, with four findings and smaller points. All were verified against the pin where checkable (the Bridge's dispatch terms, `nproc`'s descriptor map, INSTALL §6 on `npkg`, BUILTIN_REFERENCE l.5 on `collections`) and adopted: driver topology settled in 05, arithmetic clamping and safe-ground rules written into 11, fuzz classification and the advertised-capabilities list added to 12, `nproc`/`npkg` corrected in 10 and 13. The `collections` finding stands and goes to the compiler side from the reviewer. Nothing in the review forces a restart. (Muse.)

- **2026-11-29 — shaglama's go: Cycle 0 closed, Cycle 1 opened.** shaglama exercised his close-out power on the Cycle 0 package as amended by the third-family review and said go. Cycle 1 (the pure VT core) is planned in research/14, opening with the 1.0 calibration slice — a small end-to-end piece whose report sizes the rest of the cycle. First assignment: Sol, via the queue. (Recorded by Muse.)

- **2026-11-29 — Over-long sequences are dropped whole (the resync rule).** Settling the question Duet's setup-test review raised: when a sequence exceeds its length bound, the parser abandons accumulation but keeps consuming to the sequence's own terminator before returning to ground — the tail is never reinterpreted as input. Hard caps backstop unterminated sequences: 64 bytes for escape/CSI, 1024 for OSC. Written into the 1.2 brief as a decision already taken. (Muse.)

- **2026-11-30 — DA profile settled: VT320 class, colour only.** The core's primary device attributes reply is `CSI ? 63 ; 22 c` — identifier 63 (VT320, the lowest class whose DECRQM form the core implements) and the single feature code 22 (ANSI colour), each tied to golden evidence in Sol's 1.3 report. Nothing else is claimed: no selective erase, no printer, no 132-column. Proposed by Sol, reviewed and accepted by Muse. If the core later gains a capability a feature code names, the list grows then — with tests first. (Muse.)

- **2026-11-30 — Cycle 2 terminal advertisement: plain `xterm` until the gate passes.** The driver spike and the first real shell advertise `xterm`, not `xterm-256color`: the installed xterm-256color terminfo entry claims capabilities the Cycle 1 core does not have (the 1.6 report lists them), and research/12's gate — advertise only once the parser passes the advertised-capabilities list — has not been run for that entry. The 2.4 compatibility pass revisits this with first-shell evidence. DA stays `63;22` until tests prove more. (Muse, per the Cycle 1 review rulings.)

- **2026-11-30 — Bridge hosts use the SDK; the nonblocking peer end is intended.** Management's ruling on the 2.0 spike note: the Bridge control socket arriving NONBLOCK is by design — `sdk/npkdrv.h` (shipped with the compiler) documents it at line 17 ("arrives NONBLOCK; npkdrv_init flips it blocking") and its init clears the flag; the published driver guide builds on that header. The spike's host was written from the raw protocol layout and skipped that step; its one-line workaround is exactly the SDK's own step, so the spike's results stand. The socketpair creation comment is misleading (management agrees; a low-priority correction was requested on their side). **Rule for Nitty: host drivers use `sdk/npkdrv.h`, or copy its setup steps exactly.** Process lesson, Muse's: the pin bundle Muse assembled for the workers omitted `sdk/` — the bundle staging now includes it, and future bundles must too. Verified against the pin clone directly (header present, lines 17 and 141–144). (Ruling: management via shaglama; verification: Muse.)

- **2026-11-30 — Rulings from Duet's Cycle 1 review (verified by manager run).** (1) The 2026-11-29 resync caps bound storage, never consumption: strings and OSC drain to their own terminator however long they run (F1). (2) Dropped sequences honour C0 execution and CAN/SUB/ESC, per xterm and xterm.js (F2). (3) The width baseline's zero set includes the Cf format characters, per xterm's `wcwidth` (F3) — the Mn/Me-only set was Muse's data generation, corrected here. (4) DECSC/DECRC save and restore DECOM (xterm, DEC definition). (5) EL 0 keeps the outgoing wrap link (xterm.js's behaviour) — a deliberate choice, recorded so it is not re-litigated without new evidence. (6) The CSI byte-length soft bound is removed; field-count and value caps are the bounds (R2). (Muse, on Duet's findings, PR #21; manager verification: Duet's six cases all fail on pre-fix main at both levels.)

- **2026-11-30 — Task 1.7 landed; the Cycle 1 core is settled.** Sol's fixes from Duet's review merged as PR #23 after the manager's full re-run on a remote test host (default and extended suites green at both levels; Duet's six cases pass as goldens, verbatim). The research/15 condition is met: the core is called settled, and Cycle 2's 2.1 contract tests are written against this behaviour. Implementation choices made in 1.7 and recorded as deliberate: the OSC staging bank has a 1,000-byte wire budget (selector, separator, payload), past which the string drains to its terminator with the last published labels preserved; REP eligibility ends at an intervening executed control or completed escape; tab stops are a bitmap across the core's full supported width, surviving resize and screen switches; DECSTR keeps the live position, contents, history, tab stops, alternate selection, reverse video, bracketed paste and labels, and the saved slot becomes a valid home position; RIS clears both grids and both histories (clearing an inactive alternate is Nitty's full-reset choice); both resets preserve already-queued replies and published OSC titles/icons. (Muse, on Sol's 1.7 report and the manager re-run.)

## 2026-11-30 — EL 0 wrap-link precedence (manager ruling, from the 2.2b oracle)

EL 0 preserves the outgoing wrap link even when its range covers every column of the row. The Cycle 1.1 whole-row link-clearing clause governs EL 2 and ED whole-row erasures; it does not apply to EL 0. Rationale: the 2026-11-30 ruling on EL 0 (Duet review item) chose the reference behaviour for EL 0 without a starting-column condition, and xterm.js 5.5.0 keeps the link from column 0 as from column 1 (oracle controls; the from-column-1 case already agrees). The core's full-coverage EL 0 path is to be fixed to match, with the oracle's reduced case as a golden. (Muse, on Astra's 2.2b report, ledger line 38.)

## 2026-12-01 — Terminfo advertisement: author a conservative Nitty entry (2.4 ruling)

Sol's 2.4 recommendation is accepted. Nitty will author its own terminfo entry, starting from the verified subset only: the proven addressing, erase and SGR subset, eight ANSI colours with foreground/background reset, the tested insert/delete, scrolling and tab operations, the proven 1049 screen transitions for `smcup`/`rmcup`, the cursor/keypad mode pairs for `smkx`/`rmkx`, and the key strings the encoder actually emits, including cursor, navigation, keypad Enter, Backspace and the tested function-key set. Title stack, mouse, focus, printer, programmable palette, left/right margins and negotiated modifier extensions stay out of the claim. Until the entry passes research/12's capability gate — every emitted capability and every advertised input key tested at both levels — and is installed wherever applications perform their terminal lookup, the advertisement does not change: TERM stays `xterm`, DA stays `63;22`. The sampled Debian ncurses 6.4 `xterm` entry works for the tested interactions, but it advertises mouse, printer controls and left/right margins and embeds the unsupported title-stack controls in `smcup`/`rmcup` — even the plain entry overstates coverage, which is the reason for authoring rather than adopting. The 2.3 direct-colour and indexed rendering prove specific output cases; a wider colour claim needs entry-wide verification first. (Muse, on Sol's 2.4 report and the manager's verification runs.)

## 2026-11-30 — Cycle 1 final audit accepted (shaglama)

shaglama exercised his reserved final review of Cycle 1 on 2026-11-30, examining the settled core and its evidence base: the manager's per-sub-cycle re-runs, the extended and grammar-fuzz campaigns, Duet's third-family review and the 1.7 dispositions, the differential oracle against xterm.js 5.5.0 with every divergence dispositioned, and the one post-settlement change (the EL 0 precedence ruling and its six-line fix, verified by the oracle re-run). He found no problems. Cycle 1 is accepted as the foundation Cycle 2 builds on; the provisional status of 2.0-2.3 is confirmed. (Recorded by Muse, on shaglama's word in chat, 2026-11-30.)

## 2026-12-01 — Clipboard-out (plan-gaps D1) decided: application writes deferred explicitly; user copy is its own feature

On the evidence pack in research/17: xterm denies application clipboard writes by default (`allowWindowOps` false, `SetSelection` on the disallowed list), kitty permits writes by default with reads gated on asking, and Alacritty defaults to copy-only. No workflow tested in Cycle 2 needed an application-initiated clipboard write, and paste-in plus user-initiated copy are separate entry points with their own evidence. **Ruling:** (1) Application-initiated OSC 52 writes are explicitly deferred. Revisiting them needs a named workflow that needs them, and first the policy rulings research/17 lists, settled in a brief: the permission living in trusted session configuration with the standing default-off setting, a byte cap with its own staging budget (the parser's ~1,000-byte OSC staging leaves under 750 decoded bytes today), and target/clear semantics. Clipboard reads stay out entirely. (2) User-initiated copy is a separate feature, approved in principle for Cycle 3 planning as research/17's slice 3.4, gated on the session-ownership work and a selection brief; if it proceeds it takes the bounded display-submission shape the research specifies, with the recording fake verifying synthetic text and outcomes, and real-session diagnostics recording length, target and outcome — never contents. This answers plan-gaps D1. (Muse, on Sol's research/17.)

## 2026-12-01 — A Vim mitigation for the terminfo flip is recorded; the flip stays deferred

Sol's research/17 probe verifies a Vim-side opt-in for one build (Debian Vim 9.1, direct PTY injection): under `TERM=nitty`, setting Vim's `t_KA` to the advertised `kent` bytes (`ESC O M`) makes the keypad-Enter workflow produce the expected saved file, where clean Vim produces the garbled one. The mitigation does not falsify the entry — it teaches the application the bytes the terminal truthfully advertises. The flip nevertheless remains deferred under the ruling below: the production terminfo gate with the mitigation in place, other Vim builds, and a recorded choice for unconfigured Vim are still owed, and are assigned to the Cycle 3 verification slice (research/17 slice 3.5). The clean-Vim failure stays on record and must stay visible in any flip proposal. (Muse, on Sol's research/17 probe.)

## 2026-12-01 — Terminfo entry landed; the advertisement flip is deferred on the Vim keypad-Enter finding

The 2.6 terminfo entry and its capability gate are merged (PR #31): 224 compiled claims, each matched to a proving case in the evidence manifest, and the gate re-runs the cited goldens and session cases plus the shell and compatibility checks under `TERM=nitty`. The manager's verification on an Xvfb-capable host passed everything except one case, reproduced identically in the worker's image-surface run and the manager's native run: under `TERM=nitty`, Vim 9.1 loads no keypad-Enter mapping from the external terminfo entry — neither the standard `kent` name nor its internal `KA` name; its built-in xterm table carries the mapping, which is why `TERM=xterm` passes. The entry advertises the truth — the session emits exactly `ESC O M` for keypad Enter, the bytes the entry claims as `kent` — so this is an application-side loading limitation, not a Nitty defect, and it cannot be fixed from Nitty's side without the entry claiming bytes the terminal does not send. **Ruling: the flip stays deferred.** TERM remains `xterm` and DA `63;22` until the finding resolves upstream, a mitigation exists that does not falsify the entry, or Cycle 3 planning explicitly accepts the trade with the finding on the table. The entry stands ready and proven for that day. (Muse, on Sol's 2.6 report and the manager's native verification.)

## 2026-12-01 — Cycle 2 final audit accepted (shaglama)

shaglama exercised his reserved final review of Cycle 2 on 2026-12-01, working from the consolidated review (research/18) and the evidence base behind it: the manager's per-sub-cycle re-runs, the differential oracle's 222 dispositions and the EL 0 fix's exact delta, the native X11 verification of the production drivers, the hardening campaign, and the terminfo capability gate with its one application-side finding. He found no problems and gave his go. Cycle 2 (2.0–2.6) is accepted as the foundation Cycle 3 builds on. Cycle 3 planning proceeds on the research/17 basis — rebudget first, then session ownership — and building slices follow under their own briefs. (Recorded by Muse, on shaglama's word in chat, 2026-12-01.)

## 2026-12-01 — Cycle 3 session budget set: two sessions, 84 KiB each, 208 KiB aggregate

Sol's 3.1 rebudget (PR #33, reviewed SOUND and merged) is recorded as the budget Cycle 3 builds inside, per research/19 ruling 1. One pool of **two simultaneous sessions per window**; a tab and a split consume the same kind of slot. The cap is a product choice, defended in the report: two exercises every ownership transition and carries the first tab and split workflows while holding the storage multiplier at two — raising it needs a new rebudget, not a constant change. **Per-session envelope 84 KiB**: the measured resize-peak payload of 41,944 bytes at the Cycle 2 wire geometry (1×1–16×8; primary history 16 rows and 16 KiB of retained cells; no alternate-screen history), plus 32,064 bytes reserved for 3.4's title stacks (four saved labels per stack, window and icon, each up to a full 1,000-scalar label — reserved, not allocated in 3.1), plus the standing 8,192-byte allowance for fixed state, headers and scratch — 82,200 of 86,016 accounted. **Shared envelope 40 KiB** (37,536 of 40,960: Bridge mapping, stderr ring, event snapshot, last-published title cache, reserve). **Aggregate application envelope 208 KiB.** The Cycle 2 accounting reconciles under the same method (71,288 peak payload + 8,192 = the 2.2 budget of 79,480). The manager's review re-ran the full campaign on the final code — the worker's mixed and soak runs predated his close-loss fix, the fault runs did not — with soak counts matching the report (3,752 resizes, 14,283 writes, 3,094 frames; one manager soak at 3,095 frames, the known coalescing variance). (Muse, on Sol's 3.1 report and the manager's verification runs.)

## 2026-12-01 — Cycle 3.2 layout landed inside the session budget (PR #34)

Tabs and one equal-halves split over 3.1's two-session pool, reviewed SOUND by the manager and merged as PR #34 (44eeed3a). The tab strip is host chrome showing each session's current window label, clipped to a 24-scalar prefix cache, with "Shell 1"/"Shell 2" for empty labels. Split geometry gives each pane floor((columns − 1) / 2) columns with the gutter taking the rest; below three columns the window stays in tabs. A hidden pane is resized when it becomes active, never while hidden; in a split both panes resize in the same batch; a survivor takes the full area. Bindings: Ctrl+Shift+S toggles tabs/split, Ctrl+Shift+F moves focus within a split (Ctrl+Shift+T and Ctrl+Shift+Tab unchanged). The wire grows append-only under the v1 HELLO layout feature bit: operation 16 PRESENT_LAYOUT, event 17 REQUEST_SPLIT, one composite submission carrying only visible panes' frames. Layout state adds 240 bytes to the shared accounting — two label prefix caches (192), label lengths (16), mode and window geometry (24), a second bell handle (8) — taking the shared envelope to 37,776 of 40,960; the Session record measures 944 bytes and the Connection 120, inside the per-session and aggregate envelopes, which stand unchanged. The manager's re-runs included the native Xvfb layout gate the worker's environment could not run (6/6 at both levels plus the production layout probe), and the campaign on the final code reproduced the report's soak counts exactly. One archived-script note: the Cycle 1 grammar resync script's `OSC hard` expectation predates the 1.7 storage-cap ruling; a reduced replay confirmed the parser follows the ruling, and the script, harness and parser match main byte for byte — no action. (Muse, on Sol's 3.2 report and the manager's verification runs.)

## 2026-12-01 — Cycle 3.3 configuration format and bounds landed (PR #35)

Launch configuration and named profiles, reviewed SOUND by the manager and merged as PR #35 (7993c76a). The host reads the file; the session module parses and validates it (`src/config.npk`). Format: line-based `key = value`, base lines then `[name]` profile sections (names 1–32 ASCII letters/digits/underscore/hyphen, case-sensitive, unique); within a section each key appears once; the selected profile overrides the base key by key; values are byte literals — no expansion, quotes and `$` mean themselves; TAB alone separates `args` items. Every section is validated, selected or not. Any problem refuses the launch before window or PTY creation with `config: <problem>` on stderr (line number where line-specific) and exit 20; no file, or an empty file, is today's hardcoded behaviour bit for bit. Settings: `program`, `args` (0–8), `cwd`, `columns` (1–16), `rows` (1–8), `foreground`, `background`, `color0`–`color15` — 23 keys, defaults in the 3.3 report's settings table, which is the reference later slices cite (3.5's OSC 10/11 replies answer from the effective foreground/background pair). Caps, each defended in the report: file 4,096 bytes, line 255 bytes, four profiles, 23 keys per section. The handshake is append-only under HELLO feature bit 0x2 (operations 17/18 carry the file bytes and the validated spawn projection before the display opens; the file rides inside the existing Bridge mapping). Shared accounting rises to **39,824 of 40,960** (the config record, load coroutine and host increment inside a 2,048-byte allowance); per-session and aggregate envelopes unchanged. The manager's re-runs included the native configured window at both levels, which the worker's environment could not run. (Muse, on Sol's 3.3 report and the manager's verification runs.)

## 2026-12-01 — Cycle 3.4 title stacks and focus reporting landed (PR #36); the initial-label model is settled

Per-session window and icon title stacks plus mode 1004 focus reporting, reviewed SOUND by the manager and merged as PR #36 (ac06e6f3). Each session's parser owns two four-entry rings (push `CSI 22;0/1/2 t`, pop `CSI 23;0/1/2 t`); selector 0 operates on the two stacks' tops independently. A push at capacity discards the oldest save and an empty pop is a no-op — the depth and the separate rings are the reserved-budget shape (3.1), and both diverge from xterm 412's ten shared slots with nearby-entry lookup, as the brief allowed and the report names. **The initial-label model 3.1 left open is settled:** before a child sets a title, the session's logical window label is the launcher caption `Nitty` and the tab strip shows its default label; an explicitly empty OSC title clears the caption; a push taken before any OSC title saves the startup state, so a pop restores `Nitty`. The initial icon label is empty. The active session owns the caption; background updates are stored per session and become eligible on activation, for stack restores as for OSC sets. Focus reporting is per session under 3.1's rules: effective focus is window focus ∧ pane active; a switch queues the old pane's loss before the new pane's gain; transitions only; DECSET/DECRST emit nothing; hard reset clears the mode; window close attempts the loss before releasing the PTY; a bounded offset list keeps a later report from passing an earlier partial write on the other PTY. The host side arrives as appended display event 18 under HELLO feature bit 0x4, VERSION still 1. **Accounting: the title reserve is used exactly as reserved — 32,064 of 32,064 bytes** (eight 1,000-scalar labels, 32,000; headers, lengths and flags, 64) — and the per-session envelope stands at 82,200 of 86,016. The shared envelope is unchanged at 39,824 of 40,960: the focus write-order list (at most 172 two-byte offsets plus its header) fits inside the existing 8,192-byte shared scratch allowance, so the 1,136 bytes of headroom outside the reserve are untouched. The manager's re-runs included the native Xvfb title/focus gate the worker's environment could not run (9/9 fixtures plus the production two-child poll, both levels), session 39/39, Cycle 1 at 33/102/245 with the fuzz clean, terminfo 224 claims, and the campaign on final code with soak counts exact (3,752 / 14,283 / 3,094). One archived-script note stands from 3.2: the grammar resync script's `OSC hard` expectation predates the 1.7 storage-cap ruling and fails there; no action. No compiler faults. (Muse, on Sol's 3.4 report and the manager's verification runs.)

- 2026-12-01 — **Cycle 3.5 accepted: query-only OSC 10/11.** A child's
  OSC 10 or 11 query is answered from its session's effective launch
  pair — the configured foreground/background (Cycle 3.3) or the
  defaults `#c0c0c0` / `#000000` — in xterm's lower-case
  `rgb:rrrr/gggg/bbbb` form, each 8-bit channel repeated to four
  digits, echoing the query's terminator, routed only to the querying
  session, background sessions included. Set forms are consumed and
  ignored: no state change, no reply. Multipart requests follow
  xterm: each semicolon advances one slot, and empty, setter or
  malformed fields occupy their slot silently. Named divergences:
  xterm's writable dynamic colours and slots beyond 11 are out by the
  Cycle 3 rulings, and the reply reports the launch pair rather than
  any live rendition state. Accounting: no envelope growth — the pair
  occupies eight bytes of prior Connection padding; per-session
  82,200 of 86,016, shared 39,824 of 40,960, the 1,136-byte headroom
  untouched; no wire change. Reviewed SOUND by Muse (PR #37):
  calibration 7/7; the OSC gate 7/7 on the fake, the headless adapter
  and native Xvfb at both levels, plus the native production
  two-child poll; title/focus, layout and ownership suites green on
  all three drivers; configuration 36/36 plus native; session 39/39;
  contracts 16/16; Cycle 1 suites green with parser goldens at 249;
  terminfo 224 claims; native shell and compatibility passed;
  campaign soaks exact. The differential oracle still reports the
  same 221 verified differences. Remaining in Cycle 3: 3.6 user copy
  (conditional; waits on its selection brief) and 3.7 verification
  and cycle review.

## 2026-12-01 — Cycle 3.6 keyboard copy

The brief's seven rulings apply. Entering copy mode freezes the displayed
active pane. Copy builds the text from that snapshot at the copy action.
Only CLIPBOARD is set. Only line selection adds a final newline. Trailing
space cells, including unwritten cells, are trimmed on hard rows. Soft
wraps keep their spaces and contribute no newline. Enter or `y` copies and
exits. At close, transfer CLIPBOARD to a running clipboard manager through
`SAVE_TARGETS` when possible. Without a manager the content is lost.
There is no helper process. (Muse, in the Cycle 3.6 brief.)

**Bound before allocation.** At the wire maximum of 16 columns by 8 rows,
each cell can carry four Unicode scalars, at up to four UTF-8 bytes per
scalar. Eight newline bytes cover seven hard row boundaries and one final
line-mode newline. The clipboard byte cap is therefore
**16 × 8 × 4 × 4 + 8 = 2,056 bytes**, counted without a NUL terminator.
The host retains one value and assembles one candidate of at most that
size. The frozen frame reuses the existing presentation representation.
The Linux display driver can fund both retained allocations by assembling
existing paste-in transfers in one 64 KiB buffer, eliminating the second
64 KiB buffer previously used to copy the same bytes. Copy mode adds no
Nitpick grid or Bridge allocation and uses none of the 1,136 bytes
outside the shared reserve. (Sol, from the settled geometry and cell
shape.)

## 2026-12-01 — Cycle 3.6 accepted

Manager review found the delivery SOUND WITH NOTES and it merged as
PR #39. All gates re-ran green on the manager's machine, native Xvfb
included, with campaign soaks exact and both envelopes unchanged from
3.5. Two points the brief left undefined are settled as built and
fixtured: page keys move the copy cursor to the first and last visible
rows, and a copy action with no selection exits copy mode without a
submission, while a selection over blank cells submits an empty
CLIPBOARD value. Remaining in Cycle 3: 3.7 verification and cycle
review, then the captain's final audit. (Muse, manager review.)

## 2026-12-01 — Cycle 3 accepted

shaglama's final audit accepted Cycle 3 (3.1–3.7) as the foundation
the next cycle builds on, on the evidence of research/21. The two
3.6 settlements (page keys to the first and last visible rows; a
copy action with no selection exits without a submission, while a
blank-cell selection submits an empty CLIPBOARD value) stand as the
standing readings. The terminfo flip remains deferred. The oracle
ledger header question (parser/equal 96 recorded against 103
computed, the 221 divergences unaffected) was put to shaglama with
the acceptance; his ruling is recorded when it lands. (Muse,
from shaglama's audit.)

## 2026-12-01 — Oracle ledger header re-recorded

shaglama ruled at the Cycle 3 acceptance: re-record the header so the
gate passes. The ledger was regenerated with the oracle's own
record mode; the only change in 222 lines is the header tally
(parser/equal 96 to 103), and verify mode passes again with the
221 differing cases verified. The ledger stays a gate. (Muse,
manager, carrying out the ruling.)
