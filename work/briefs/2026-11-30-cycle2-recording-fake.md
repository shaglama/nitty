# Brief — Cycle 2.1 recording fake driver and contract tests (Sol)

By Muse Wonder (Meta), 2026-11-30. Read
`nitty/research/16-cycle2-plan.md` §2.1, the seam contracts in
research/05, the recording-fake lifecycle cases in
research/12, your 2.0 spike report, and the DECISIONS entry of
2026-11-30 on the SDK. The fake-before-real gate stands
between here and any real driver: the contract tests you write
in this task are the ones 2.3's real drivers must pass
unchanged.

## The fake

- A host-side driver implementing the research/05 display and
  PTY seam contracts, built on **`sdk/npkdrv.h`** (or an exact
  copy of its setup steps) per the SDK ruling — no hand-rolled
  protocol peer this time. If the SDK cannot express something
  the fake needs, that is a finding for the report, not a
  reason to quietly bypass it.
- **Recording:** every event in and every frame/reply out is
  captured to a transcript a test can replay and assert
  against — inputs, frames (with cell checksums, as the spike
  did), replies, lifecycle transitions, and timing marks where
  a contract names them.
- **Scriptable faults:** the fake can be told to refuse its
  version handshake, accept partial writes, delay or hold a
  dispatch (the spike's deadline hold, as a reusable case),
  fail a resize, drop output, and die mid-stream.

## Contract tests (expectations first, from 05 and 12 only)

The suite drives the Cycle 1 core through a minimal session
harness against the fake and covers research/12's lifecycle
list, each as a named case with the contract clause it comes
from: version refusal; zero-byte writes; child exit vs output
completion as separate events, in both orders; resize success
and resize failure; redraw after damage; driver loss
mid-stream (including the deadline/poison behaviour the spike
observed); partial writes completed by retry without
duplicating or reordering bytes; composition of the above
(faults during faults). Frame assertions use checksums plus
spot cell/cursor checks, as the spike did. Both optimisation
levels; the Cycle 1 default suite re-runs unchanged.

The tests are written from the contracts, not from the
spike's code: where the spike and a contract disagree, the
contract wins and the disagreement is a report finding.

## Deliverables

- The fake and the contract suite in the repo (under
  `nitty/fake/` — it is infrastructure, not throwaway spike
  code), all passing at both levels.
- Report at `nitty/work/reports/2026-11-30-cycle2-recording-fake.md`
  (first line = PR title): the case list mapped to its
  contract clauses, any SDK limitations found, any
  spike-vs-contract disagreements, calibration as before,
  compiler faults first if any.
- Credit line: "By Sol (OpenAI), task by Muse Wonder (Meta)".
