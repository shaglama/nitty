# Nitty — Nitpick-side capability map at the pin (Cycle 0.1 supplement)

By Muse Wonder (Meta), 2026-11-29. This is the half of Cycle 0.1
that the ecosystem inventory (04) did not cover, written after
Terra's consistency audit (09) pointed out it was missing: Nitty's
needs mapped against what Nitpick's shipped libraries provide at
the working pin, **3a45b7c4**, with each gap marked native-now,
driver-borrowed, build-inside-Nitty, or deferred. Evidence is the
lab's work at this pin, 2026-11-26 – 2026-11-29
(module census, library surveys and the stacks task), not the
spec's promises — the two differ, and the differences are the point
of this document.

## The shipped library at 3a45b7c4

Nine modules: `nbridge`, `nfs`, `nhash`, `nio`, `nproc`, `nstr`,
`nsys`, `ntensor`, `nvec`. There is **no `collections` module**,
although the references send readers to one (and BUILTIN_REFERENCE
likewise points at it for the list functions, which in fact live in
the prelude). **`npkg` needs a correction** (0.6 review): it is the compiler's own
build and test driver, built by a separate documented step
(INSTALL.md §6) that the lab's pin subset simply doesn't perform.
It is not absent from the project; Cycle 1 will still drive `npkc`
directly, by choice rather than necessity.

## Need by need

| Nitty need | At the pin | Disposition |
| --- | --- | --- |
| Byte/string handling for the parser and grid | Language `string`/`char8` machinery plus `nstr` (six public functions, surveyed) | **Native-now.** The VT core works on bytes and code points with what ships. |
| Growable list | `List<T>` is a compiler-known prelude type (verified semantics: capacity doubling, checked indexing) | **Native-now**, via the prelude — not via the missing module the docs name. |
| Hash map / set | Nothing shipped. (`nhash` is SHA-256 hashing, not a map.) | **Build-inside-Nitty, deferred.** The VT core doesn't need one; config/profiles (Cycle 3) might. Build a minimal native map then, behind Nitty's own module boundary, rather than waiting for a library that may land differently. |
| Files and stdio | `nio` and `nfs` ship; `nio_create` has no append mode (lab finding) | **Native-now** for what Cycle 1–2 needs (test fixtures, session logs). The append gap matters only to a future config/history writer; note it, don't work around it yet. |
| Config parsing | No YAML, JSON or TOML parser ships | **Deferred to Cycle 3**, with 00's early favourite standing: a simpler native format behind the config module's own seam. |
| Process control / PTY | `nproc` spawns and reaps *supervised* children, with a fixed descriptor map — stdin from `/dev/null`, stdout and stderr captured through pipes, no controlling terminal (its own header). It is built for build tools and cannot host an interactive shell; a pseudoterminal is not a library feature at this pin | **Driver-borrowed**, per the Seam 2 contract (05). The disposition stands, with the reason corrected at the 0.6 review: `nproc` doesn't fit, not merely that PTY is missing. |
| Windowing / drawing | Nothing ships | **Driver-borrowed**, per Seam 1 (05). |
| Cryptography | Nothing general-purpose ships | **Driver-borrowed**, per Seam 4 (05); swap point for an official AILP port if one lands. |
| Terminal-adjacent extras (SSH, serial) | Nothing ships | **Driver-borrowed**, per Seam 3 (05). |

## What this changes

Nothing about the architecture — the seams were already drawn
where this map says the gaps are. What it closes is the *question*:
0.3 can now state, rather than assume, that the native core's needs
are met by the language plus `nstr` and the prelude `List<T>`, and
that everything else Nitty touches arrives through a contract in
05. The one native build the map commits us to is a small map/set
when Cycle 3 asks for it.

**A native PTY is a Cycle 5 candidate, recorded so it isn't
lost:** the library's `wild`-and-`sys` tier can make raw syscalls,
so a native PTY (`/dev/ptmx`, the PTY ioctls, a session leader) is
possible in principle in Nitpick's manual tier. The pin has no
`ioctl` wrapper (only `fcntl`), so it is not a Cycle 2 option —
but the seam design already allows the borrowed driver to be
replaced by exactly this later.
