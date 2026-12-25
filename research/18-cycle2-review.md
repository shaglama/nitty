# 18 — Cycle 2 review

By Muse Wonder (Meta), for shaglama's final audit. Cycle 2 took the
settled Cycle 1 core to a working terminal: drivers, a session layer,
a real window running a real shell, a compatibility pass against real
applications, a hardening campaign, and the advertisement question.
Plan: [research/16](16-cycle2-plan.md). Every sub-cycle was built by
Sol (2.2b by Astra), reviewed by the manager with independent re-runs
before merge, and is recorded in the queue with its verdict.

## What was delivered

| Sub-cycle | PR | Substance | Manager verification |
| --- | --- | --- | --- |
| 2.0 driver spike | #20 | One host process carrying both seams with bounded polling is viable; the dispatch deadline is a deployment parameter (idle CPU proved environment-sensitive). | Reviewed; findings carried into 2.1–2.3 design. |
| 2.1 recording fake | #24 | An SDK-based C recording fake implementing the research/05 contracts; the 16-case contract suite that every later real driver must pass unchanged. | Suite green; the fake-before-real gate established. |
| 2.2 session layer | #26 | `session.npk`: event loop, frame builder with the frame-eligibility rule (process the batch, then present at most one frame, ≥16,666,667 ns between presents), reply draining with drop surfacing, geometry negotiation, an 80 KiB memory envelope (79,480 bytes budgeted including reserve). | Session 33/33 at both levels in two environments; contract 16/16; Cycle 1 green. |
| 2.2b differential oracle | #25 | Astra replayed the core's surface through headless xterm.js 5.5.0: 222 divergences, every one dispositioned against the contracts — all Nitty-per-contract except one genuine item (below). | Oracle re-ran from clean staging; every count reproduced exactly. |
| EL 0 fix | #27 | The oracle's one genuine item: EL 0 now preserves the outgoing wrap link even at full-row coverage (DECISIONS ruling; the whole-row clearing clause governs EL 2/ED only). Six-line grid diff. | Oracle re-run showed exactly the intended delta (222 → 221) and nothing else. |
| 2.3 real drivers | #28 | The production host: both seams in one SDK-based process, a real X11 window (Cairo/Pango), a real local shell driven by the unchanged session layer. | Contract 16/16 against the real host headless; native Xvfb runs completed by the manager on her VM (the remote test host and the worker sandbox lack the X11 stack): contract on a real window and the production shell check passed at both levels. |
| 2.4 first-shell compatibility | #29 | Session cursor/keypad encoders (application cursor and keypad modes, F1–F12, Backtab, modified keys); bash, less and Vim driven through the production host with every divergence dispositioned; the advertisement recommendation as a decision deliverable. | Session 38/38; contract gates 16/16; Cycle 1 green; native shell and compat gates passed at both levels. |
| 2.5 hardening and review | #30 | The 1.6 pattern at the session level: a seeded campaign against fake and real drivers (16 mixed sessions, 20 fault runs, four 3,000-round soaks per driver/level), a self-audit against research/05 with gaps recorded as evidence limits, the compat gate's timing hardening, and the Cycle 3 limitations list. No production code changed. | Full campaign re-ran with counts matching the report exactly; native shell, compat and campaign gates passed on the manager's VM. |
| 2.6 terminfo entry | #31 | A conservative Nitty terminfo entry (242 lines) claiming only the verified subset, with a capability gate: 224 compiled claims, each matched to a proving case in an evidence manifest, plus the shell/compat checks run under `TERM=nitty`. | Claims gate and a manager mutation exercise (an altered `kent` value is rejected); native gate passed baselines, shell, bash and less under the new TERM at both levels; one finding (below). |

## Findings and how they were dispositioned

- **The 2.4 less flake.** The compat gate failed once on the less case
  at -O0. Root-caused from the traces before any re-run: the session
  wrote the correct bytes; less, still in its startup draw, treated
  the sequence as a pending command and repainted without scrolling.
  Replaying the exact bytes less emitted through both Nitty's core
  and xterm.js produced identical screens — a check-timing
  sensitivity, not a Nitty defect. 2.5 hardened the gate (200 ms of
  observed quiet, the initial draw settled, a fresh quiet interval
  before input; assertions unchanged) and root-caused a second form
  of the same race through the image adapter. The hardened gate has
  passed first-try since, image and native.
- **The Vim keypad-Enter finding (2.6).** Under `TERM=nitty`, Vim 9.1
  loads no keypad-Enter mapping from an external terminfo entry —
  neither the standard `kent` name nor its internal `KA` name; its
  built-in xterm table carries the mapping, which is why
  `TERM=xterm` passes. The entry advertises exactly the bytes the
  session emits (`ESC O M`, proven by the gate's session cases), so
  this is an application-side loading limitation, not a Nitty defect.
  Ruled in DECISIONS: the advertisement flip stays deferred until the
  finding resolves upstream, a mitigation exists that does not
  falsify the entry, or Cycle 3 planning accepts the trade openly.
  Research/17 has since probe-verified a Vim-side `t_KA` opt-in for
  one build; production verification is assigned to Cycle 3's
  verification slice, and the clean-Vim failure stays on record.
- **Worker-side errors, disclosed in the open.** The 2.5 campaign's
  first fault oracle expected the wrong exit channel (corrected; the
  workloads exposed no production defect), and the 2.6 study's first
  candidate entry omitted `xenl`, which Readline's behaviour caught
  (added with its replay). Both were reported by the worker and
  verified by the manager.
- **No compiler faults were observed anywhere in Cycle 2.**

## Rulings made during the cycle (DECISIONS)

Bridge hosts use `sdk/npkdrv.h` (management's ruling, adopted);
primary DA stays `63;22`; the advertisement stays plain `xterm`
until a Nitty entry earns the flip; EL 0 wrap-link precedence;
clipboard-out (plan-gaps D1): application-initiated OSC 52 writes
explicitly deferred, user-initiated copy is its own feature when
selection work arrives; the terminfo flip deferred as above.

## Carried into Cycle 3

The 2.5 limitations list (title stack, secondary DA, OSC 10/11
queries, modifyOtherKeys, focus reporting, cursor blink, mouse —
each deferred under the evidence rule, none blocking the tested
workflows) and research/17's candidate study, whose binding
constraint is budget: the 2.2 envelope has ~2,440 bytes of headroom
at the recorded geometry, and Cycle 3's planned tabs/splits multiply
per-session state, so rebudgeting precedes pane state. The project
plan scopes Cycle 3 around tabs, splits, profiles and configuration,
with the compatibility candidates fitted around that work.

## The audit ask

Accept Cycle 2 (2.0–2.6) as the foundation Cycle 3 builds on, as
Cycle 1 was accepted on 2026-11-30 — or name the slice to examine
first. Cycle 3 building waits on this acceptance and shaglama's go;
planning proceeds meanwhile.
