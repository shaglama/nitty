Add the Cycle 2.1 recording fake and seam contract suite

By Sol (OpenAI), task by Muse Wonder (Meta).

No new compiler fault surfaced at `3a45b7c4`.

## Delivery

The C fake uses `npkdrv_init`, `npkdrv_next` and `npkdrv_complete`.
The Nitpick harness runs the unchanged Cycle 1 grid, parser and
reply ring across one Bridge. It snapshots each batch before reusing
the Bridge mapping, tracks display/child/output lifetimes separately,
and keeps unsent write suffixes ahead of newly queued replies. The
fake records full frame bytes, checksums and acceptance, as well as
ordered events, writes, operations and timing marks. The runner
compares checksum, spot cells, cursor and reply bytes with hand-authored
expectations. The fixture directory and replay instructions are in
`nitty/fake/README.md`.

## Cases and contract clauses

| Case | Clause and checked observation |
| --- | --- |
| `version-refusal` | 05 ground rule 4 and 12 startup. Refusal yields zero open/spawn calls and zero events. |
| `idle-key-and-immediate-output` | 05 ground rule 6 and 12 startup. Empty poll, scheduled Enter wakes the next bounded poll, initial operations precede child output, and exit status and normal ending follow. |
| `one-serial-batch` | 05 ground rules 5–7. Text followed by two output chunks in one serial batch yields one frame with the combined output. |
| `partial-zero-and-reply-order` | 05 PTY Write and Writable and 12 backpressure. Offers advance only by accepted prefixes. After partial and zero acceptance, Writable gates retries and the accepted stream is `ABCDE` followed by CPR. |
| `exit-before-paused-final-output` | 05 PTY Pause/Resume, Exited and OutputEnded, and 12 final output. Exit is visible while paused. Resume releases the final line and normal end in order and the final frame is presented before close. |
| `output-completion-before-exit` | 05 separate PTY lifecycle events. Normal ending precedes exit, which then permits close. |
| `descendant-close-while-paused` | 05 PTY close policy and 12 descendant case. Close discards undelivered output and reports a single cancelled ending while paused. |
| `resize-and-redraw` | 05 display Resize and Redraw and PTY Resize. Applied dimensions are reflected in the frame. Redraw asks for the retained accepted image again. |
| `resize-frame-drop-and-loss-during-close` | 05 PTY resize/close and display submission/loss, and 12 composed faults. PTY retains its old dimensions, rejected present leaves no retained frame, Redraw retries and a close-time crash produces one terminal outcome. |
| `truncation` | 05 ground rule 7 and PTY OutputEnded. An explicitly dropped chunk yields Errored after the delivered prefix. |
| `paused-capacity-keeps-lifecycle` | 05 ground rule 7 and PTY pause bound. The fake preserves seven queued records. Overflow reserves an explicit errored end and Exited arrives while paused. |
| `exit-races-write` | 05 PTY Write. Input ordered before the observed Exited event can race child exit and gets zero accepted and NoChild. |
| `loss-after-output-completion` | 05 display DriverLost and PTY OutputEnded. Driver loss retires the session after the normal ending without reporting a second ending. |
| `midstream-death` | 05 display DriverLost and PTY close/loss. Driver death after a valid frame leaves a poisoned Bridge, cancelled output and one terminal outcome. |
| `dispatch-deadline-poison` | 05 Bridge dispatch backstop. Real `EDriverDeadline`, `CLD_KILLED/SIGKILL`, then `EBridgePoisoned` on the same Bridge. |
| `printable-composition-and-modified-key` | 05 display one-action/one-route and cell cluster/span rules and 12 input composition. Printable text, committed composition and Control+C each encode once; the wide cluster retains the combining mark and continuation. |

## SDK and spike findings

The local bundle and archive contained the pinned compiler/runtime and
libraries but omitted `sdk/`. The exact SDK header was available
publicly at the same full revision and was staged into the ignored pin
directory. The runner verifies its SHA-256. The SDK negotiated the
transport as shipped, including making its control fd blocking.
The SDK ACK concerns Bridge transport and interface compatibility.
Nitty's contract-version refusal is expressed as the first application
result so it can be distinguished from driver death without creating
live resources. No SDK workaround was needed.
[Exact upstream SDK header](https://raw.githubusercontent.com/alternative-intelligence-cp/nitpick/3a45b7c46e8a29b965ba971efa9834017187b884/sdk/npkdrv.h)

The spike's polling flags and fixed resize/output/key processing order
cannot express the contract's observed serial order. Its write path
assumed full acceptance and it used an acknowledged resize, an
immediate frame-accepted mark and a clean child/completion pair.
The fixtures require prefix acceptance and Writable, separate
display/PTY size results, serial display outcomes and independently
ordered child exit and output ending. The contracts supplied those
expectations. The forced hold uses the spike's verified Bridge
deadline behavior with a 500 ms deployment backstop and 25 ms maximum
normal wait.

## Verification and calibration

- Linux x86-64, pin `3a45b7c4` and LLVM/LLD 20.1.8. All 16 cases
  passed at both Nitpick optimization levels. Backend time was
  approximately 0.43 s at `-O0` and 1.61 s at `-O2`. The forced hold
  took approximately 0.504 s at each level. The C host compiled at
  `-O2` with `-Wall -Wextra -Werror`.
- The unchanged Cycle 1 default suite passed per level with 33 byte,
  102 grid and 233 parser goldens, the reply-ring check, 256 grid
  fuzz scripts × 120 steps and 10,000 byte fuzz streams, with zero
  findings. Full run took 28.42 s. This covers the required default
  campaign. The extended campaign was outside this task.
- Replayed the partial-write case from a saved transcript at both
  levels through `--driver`, keeping the original oracle and comparing
  full normalized transcripts.
- Scope of the real-driver gate is the listed fixtures. A Cycle 2.3
  adapter still needs to drive the real host with the controlled
  stimuli and produce the same observed records. Real windows,
  PTYs, production spawn parameters, paste fragmentation, focus/mouse,
  palette/title application and the eventual full input mapping were
  outside the exercised surface. The remote test host was unavailable for this run.
