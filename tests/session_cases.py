# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Expected Cycle 2.2 transcripts from research/05, /12 and /15."""

from dataclasses import dataclass
from struct import pack

from cases import BLANK, CASES, CPR, OK, frame, frame_checksum


def output(data):
    return "output " + data.hex() + "\n"


@dataclass(frozen=True)
class Scenario:
    script: str
    frames: tuple = ()
    writes: tuple = ()
    titles: tuple = ()
    endings: tuple = ("normal",)
    outcome: str = "closed"
    drops: tuple = ()
    operations: tuple = ()
    status: int = 0
    deadline_ms: int = 500


DONE = "exit 0\nend normal\n"
START = ("open 8 2", "spawn 8 2", "palette")
QUERY = b"\x1b[c"
DA = b"\x1b[?63;22c"
LAST = frame((tuple("abc·····"), BLANK), (0, 3))
RESIZED_BLANK = frame((tuple("······"), tuple("······")), (0, 0))
POPULATED = frame((tuple("ok····"), tuple("······")), (0, 2))

def blank_frame(visible, bell, attributes=0):
    cell = (attributes, 256, 0, 0, 0, 0)
    data = pack("<7Q", 8, 2, 0, 0, visible, 0, bell)
    data += pack("<6Q", *cell) * 16
    return ("accepted", 8, 2, 0, 0, frame_checksum(data), (cell,) * 3)


SCENARIOS = {
    "bell": Scenario(output(b"\x1bPignored\x07") + output(b"\x1b\\")
                     + output(b"\x1b]2;name\x07") + output(b"\x1b[\x07m")
                     + "redraw\nidle\n" + DONE,
                     (blank_frame(1, 1), blank_frame(1, 0)), titles=("110 97 109 101",)),
    "reverse-hidden-cursor": Scenario(output(b"\x1b[?5h\x1b[?25l") + DONE,
                                      (blank_frame(0, 0, 32),)),
    "short-deadline": Scenario(CASES["dispatch-deadline-poison"].script, (OK,),
                               endings=("cancelled",), outcome="deadline", deadline_ms=80),
    "resize-previous": Scenario("resize-error\nresize 6 2\n" + output(b"ok") + "idle\n" + DONE,
                                (RESIZED_BLANK, POPULATED),
                                operations=("resize 6 2 previous 8 2",)),
    "oversize": Scenario("oversize\n", endings=("cancelled",), outcome="failed",
                         operations=(*START, "close pty", "close display"), status=11),
    "idle-wake": Scenario(CASES["idle-key-and-immediate-output"].script, (OK,), ((b"\r", 1),)),
    "paused-capacity": Scenario(CASES["paused-capacity-keeps-lifecycle"].script,
                                CASES["paused-capacity-keeps-lifecycle"].frames,
                                endings=("errored",), operations=("pause", "discard 61", "resume")),
    "midstream-death": Scenario(CASES["midstream-death"].script, (OK,), endings=("cancelled",),
                               outcome="lost", operations=("die",)),
    "loss-during-close": Scenario("resize-error\ndrop-frame\nresize 6 2\nredraw\nidle\ndie-close\nclose\n",
                                 (("dropped", *RESIZED_BLANK[1:]), RESIZED_BLANK),
                                 endings=("cancelled",), outcome="lost",
                                 operations=("resize 6 2 previous 8 2", "close pty interrupted")),
    "write-capacity": Scenario("limit 0\n" + ("text " + "61" * 64 + "\n") * 5,
                               writes=((b"a" * 64, 0),), endings=("cancelled",),
                               outcome="failed", status=12),
    "serial": Scenario(CASES["one-serial-batch"].script, (OK,), ((b"a", 1),),
                       operations=START),
    "partial": Scenario(CASES["partial-zero-and-reply-order"].script, (OK,),
                        CASES["partial-zero-and-reply-order"].writes),
    "composition": Scenario(CASES["printable-composition-and-modified-key"].script,
                            CASES["printable-composition-and-modified-key"].frames,
                            CASES["printable-composition-and-modified-key"].writes),
    "pause-exit": Scenario(CASES["exit-before-paused-final-output"].script, (OK,),
                           operations=("pause", "resume", "close pty")),
    "end-before-exit": Scenario(CASES["output-completion-before-exit"].script, (OK,)),
    "explicit-close": Scenario(CASES["descendant-close-while-paused"].script,
                               endings=("cancelled",), operations=("pause", "close pty")),
    "close-race": Scenario(CASES["exit-races-write"].script, writes=((b"a", 0),)),
    "truncation": Scenario(CASES["truncation"].script, (OK,), endings=("errored",)),
    "loss": Scenario(CASES["loss-after-output-completion"].script, (OK,), outcome="lost"),
    "deadline": Scenario(CASES["dispatch-deadline-poison"].script, (OK,),
                         endings=("cancelled",), outcome="deadline"),
    "refusal": Scenario("refuse\n", endings=(), outcome="refused",
                        operations=("version refused",)),
    "geometry": Scenario("open-size 6 2\n" + output(b"ok") + DONE, (POPULATED,),
                         operations=("open 6 2", "spawn 6 2", "palette")),
    "geometry-ceiling": Scenario("open-size 16 8\nredraw\nresize 1 1\nidle\nresize 16 8\nidle\n" + DONE,
                                 (frame((tuple("·" * 16),) * 8, (0, 0)),
                                  frame((("·",),), (0, 0)),
                                  frame((tuple("·" * 16),) * 8, (0, 0))),
                                 operations=("open 16 8", "spawn 16 8", "palette",
                                             "resize 1 1 applied", "resize 16 8 applied")),
    "late-geometry": Scenario("open-size 0 0\nresize 6 2\n" + output(b"ok") + DONE,
                              (POPULATED,), operations=("open 0 0", "spawn 6 2", "palette")),
    "late-mixed-batch": Scenario("open-size 0 0\nbatch 2\nresize 6 2\ntext 61\n"
                                 + output(b"ok") + DONE, (POPULATED,), ((b"a", 1),),
                                 operations=("open 0 0", "spawn 6 2", "palette")),
    "focus-before-geometry": Scenario(
        "open-size 0 0\nbatch 3\nwindow-focus 1\nresize 6 2\ntext 61\n"
        + output(b"\x1b[?1004hok") + "window-focus 0\n" + DONE,
        (POPULATED,), ((b"a", 1), (b"\x1b[O", 3)),
        operations=("open 0 0", "spawn 6 2", "palette")),
    "invalid-geometry": Scenario("open-size 17 2\n", endings=(), outcome="failed",
                                 operations=("open 17 2", "close display"), status=17),
    "invalid-resize": Scenario(output(b"ok") + "resize 17 2\n", (OK,), endings=("cancelled",), outcome="failed",
                               operations=(*START, "close pty", "close display"), status=17),
    "title": Scenario(output(b"\x1b]2;Caf\xc3") + output(b"\xa9\x07")
                      + output(b"\x1b]1;icon\x07") + output(b"\x1b]2;\x1b\\")
                      + "idle\n" + DONE,
                      titles=("67 97 102 233", ""), operations=START),
    "reply-drop": Scenario(output(QUERY * 20) + output(QUERY) + DONE,
                           writes=(((DA * 14)[:64], 64), ((DA * 14)[64:], 62), (DA, 9)), drops=("6",)),
    "coalesce": Scenario(output(b"a") + output(b"b") + output(b"c") + "idle\n" + DONE,
                         (frame((tuple("a·······"), BLANK), (0, 1)), LAST)),
    "redraw-after-drop": Scenario("drop-frame\n" + output(b"ok") + "redraw\nidle\n" + DONE,
                                  (("dropped", *OK[1:]), OK)),
    "pty": Scenario("pty\nresize 6 2\npty-size 6 2\ntext 61\npty-read 61\n"
                    + output(b"ok\x1b[6n") + "pty-read " + CPR.hex() + "\n" + DONE,
                    frames=(RESIZED_BLANK, POPULATED), writes=((b"a", 1), (CPR, len(CPR))),
                    operations=(*START, "resize 6 2 applied", "pty size 6 2",
                                "pty read 61", "pty read " + CPR.hex())),
    "fragmented-paste": Scenario(output(b"\x1b[?2004h") + "paste 61 1\npaste 62 4\npaste 63 2\n" + DONE,
                                 writes=((b"\x1b[200~a", 7), (b"b", 1), (b"c\x1b[201~", 7))),
}


def key_case(*steps, frames=()):
    """Named key events and independently authored PTY writes, in serial order."""
    script = ""
    writes = []
    for stimulus, expected in steps:
        if stimulus == "idle":
            script += "idle\n"
        elif isinstance(stimulus, bytes):
            script += output(stimulus)
        else:
            key, *mods = stimulus if isinstance(stimulus, tuple) else (stimulus,)
            script += f"key {key} {mods[0] if mods else 0}\n"
            writes.append((expected, len(expected)))
    return Scenario(script + DONE, frames=frames, writes=tuple(writes))


# xterm PC cursor/editing keys and DEC application keypad sequences.
LEFT, RIGHT, UP, DOWN, HOME, END, PGUP, PGDN, INS, DEL = range(0x110000, 0x11000a)
KP_LEFT, KP_RIGHT, KP_UP, KP_DOWN, KP_HOME, KP_END, KP_PGUP, KP_PGDN, KP_INS, KP_DEL, KP_BEGIN = range(0x110017, 0x110022)
KP_ENTER, KP_TAB, KP_SPACE, KP_MULT, KP_ADD, KP_SEP, KP_SUB, KP_DEC, KP_DIV, KP_EQ = range(0x110022, 0x11002c)
SCENARIOS.update({
    "cursor-modes": key_case(
        (LEFT, b"\x1b[D"), (RIGHT, b"\x1b[C"), (UP, b"\x1b[A"), (DOWN, b"\x1b[B"),
        (HOME, b"\x1b[H"), (END, b"\x1b[F"), (PGUP, b"\x1b[5~"), (PGDN, b"\x1b[6~"),
        (INS, b"\x1b[2~"), (DEL, b"\x1b[3~"),
        (b"\x1b[?1h", None),
        (LEFT, b"\x1bOD"), (RIGHT, b"\x1bOC"), (UP, b"\x1bOA"), (DOWN, b"\x1bOB"),
        (HOME, b"\x1bOH"), (END, b"\x1bOF"), (PGUP, b"\x1b[5~"), (PGDN, b"\x1b[6~"),
        (INS, b"\x1b[2~"), (DEL, b"\x1b[3~"),
        (KP_LEFT, b"\x1bOD"), ((LEFT, 2), b"\x1b[1;5D"), ((HOME, 1), b"\x1b[1;2H"), ((PGDN, 4), b"\x1b[6;3~"),
        (b"\x1b[?1l", None), (LEFT, b"\x1b[D")),
    "keypad-modes": key_case(
        (KP_ENTER, b"\r"), (KP_TAB, b"\t"), (KP_SPACE, b" "),
        (KP_LEFT, b"\x1b[D"), (KP_HOME, b"\x1b[H"), (KP_INS, b"\x1b[2~"),
        (KP_DEL, b"\x1b[3~"), (KP_BEGIN, b"\x1b[E"),
        (KP_MULT, b"*"), (KP_ADD, b"+"), (KP_SEP, b","), (KP_SUB, b"-"),
        (KP_DEC, b"."), (KP_DIV, b"/"), (KP_EQ, b"="),
        (b"\x1b=", None),
        (KP_ENTER, b"\x1bOM"), (KP_TAB, b"\x1bOI"), (KP_SPACE, b"\x1bO "),
        (KP_MULT, b"\x1bOj"), (KP_ADD, b"\x1bOk"), (KP_SEP, b"\x1bOl"), (KP_SUB, b"\x1bOm"),
        (KP_DEC, b"\x1bOn"), (KP_DIV, b"\x1bOo"), (KP_EQ, b"\x1bOX"),
        (KP_INS, b"\x1bOp"), (KP_END, b"\x1bOq"), (KP_DOWN, b"\x1bOr"), (KP_PGDN, b"\x1bOs"),
        (KP_LEFT, b"\x1bOt"), (KP_BEGIN, b"\x1bOu"), (KP_RIGHT, b"\x1bOv"), (KP_HOME, b"\x1bOw"),
        (KP_UP, b"\x1bOx"), (KP_PGUP, b"\x1bOy"), (KP_DEL, b"\x1bOn"),
        (UP, b"\x1b[A"), (b"\x1b>", None), (KP_ENTER, b"\r"),
        (b"\x1b[?66h", None), (KP_ENTER, b"\x1bOM"),
        (b"\x1b[?66l", None), (KP_ENTER, b"\r")),
    "named-keys": key_case(
        (0x11000a, b"\x1bOP"), (0x11000b, b"\x1bOQ"), (0x11000c, b"\x1bOR"), (0x11000d, b"\x1bOS"),
        (0x11000e, b"\x1b[15~"), (0x11000f, b"\x1b[17~"), (0x110010, b"\x1b[18~"),
        (0x110011, b"\x1b[19~"), (0x110012, b"\x1b[20~"), (0x110013, b"\x1b[21~"),
        (0x110014, b"\x1b[23~"), (0x110015, b"\x1b[24~"),
        ((0x110014, 3), b"\x1b[23;6~"), ((0x110015, 15), b"\x1b[24;16~"), ((0x110016, 1), b"\x1b[Z"), ((3, 1), b"\x1b[Z")),
    "input-mode-batch": Scenario(
        "pty\nbatch 5\nkey 1114114 0\n" + output(b"\x1b[?1h\x1b=")
        + "key 1114114 0\nkey 1114146 0\n" + output(b"\x1b[?1l\x1b>")
        + "key 1114146 0\npty-read 1b5b411b4f411b4f4d0d\n" + DONE,
        writes=((b"\x1b[A", 3), (b"\x1bOA", 3), (b"\x1bOM", 3), (b"\r", 1))),
    "input-mode-order": key_case(
        (b"\x1b[?1h", None), (b"\x1b=", None), (LEFT, b"\x1bOD"), (KP_ENTER, b"\x1bOM"),
        (b"\x1b[?1047h\x1b[?1l\x1b>", None), ("idle", None), (LEFT, b"\x1b[D"), (KP_ENTER, b"\r"),
        (b"\x1b[?1047l", None), ("idle", None), (LEFT, b"\x1b[D"), (KP_ENTER, b"\r"),
        ("idle", None), (b"\x1b[?1h\x1b=", None),
        (b"\x1bc", None), (LEFT, b"\x1b[D"), (KP_ENTER, b"\r"),
        frames=(blank_frame(1, 0),) * 3),
})
