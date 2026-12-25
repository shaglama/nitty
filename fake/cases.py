# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Contract fixtures authored from research/05 and research/12 before implementation."""

from dataclasses import dataclass
from struct import pack


@dataclass(frozen=True)
class Case:
    clause: str
    script: str
    events: tuple[str, ...]
    writes: tuple[tuple[bytes, int], ...] = ()
    frames: tuple[tuple, ...] = ()
    session: str = "closed"
    operations: tuple[str, ...] = ()
    replies: tuple[str, ...] = ()
    no_child: bool = False
    retained_frames: tuple[str, ...] = ()


def frame_checksum(data):
    checksum = 0xcbf29ce484222325
    for byte in data:
        checksum = (checksum ^ byte) * 0x100000001b3 & ((1 << 64) - 1)
    return f"{checksum:016x}"


def frame(rows, cursor, outcome="accepted"):
    """Encode explicitly expected cells, including continuation and cluster spans."""
    cells = []
    for row in rows:
        for index, glyph in enumerate(row):
            scalars = [] if glyph in ("·", "›") else list(map(ord, glyph))
            span = 0 if glyph == "›" else 1 + (row[index + 1:index + 2] == ("›",))
            cells.append((0, span * 256 + len(scalars), *scalars, *([0] * (4 - len(scalars)))))
    cols, count = len(rows[0]), len(rows)
    data = pack("<7Q", cols, count, *cursor, 1, 0, 0)
    data += b"".join(pack("<6Q", *cell) for cell in cells)
    # Spot checks accompany the checksum, including a continuation in the wide case.
    spots = tuple(cells[index] for index in sorted({0, min(1, len(cells)-1), min(2, len(cells)-1)}))
    return (outcome, cols, count, *cursor, frame_checksum(data), spots)


BLANK = tuple("········")
OK = frame((tuple("ok······"), BLANK), (0, 2))
CPR = b"\x1b[1;3R"

CASES = {
    "version-refusal": Case(
        "05 ground rule 4 / 12 version refusal", "refuse\n", (), session="refused",
        operations=("version refused",)),
    "idle-key-and-immediate-output": Case(
        "05 ground rule 6 / 12 idle PTY and immediately printing child",
        "idle\nafter 1000000\nkey 1 0\noutput 6f6b\nexit 7\nend normal\n",
        ("idle", "key 1 0", "output 6f6b", "accepted", "exit 7", "end normal"),
        ((b"\r", 1),), (OK,), operations=("open 8 2", "spawn 8 2", "close pty", "close display")),
    "one-serial-batch": Case(
        "05 ground rules 5–7 / 05 bounded receive from both seams",
        "batch 3\ntext 61\noutput 6f\noutput 6b\nexit 0\nend normal\n",
        ("text 61", "output 6f", "output 6b", "accepted", "exit 0", "end normal"),
        ((b"a", 1),), (OK,)),
    "partial-zero-and-reply-order": Case(
        "05 PTY write prefix and Writable / 12 suffix ahead of replies",
        "limit 2\npaste 4142434445\nlimit 0\nwritable\noutput 6f6b1b5b366e\n"
        "idle\nlimit 2\nwritable\nwritable\nexit 0\nend normal\n",
        ("paste 4142434445", "writable", "output 6f6b1b5b366e", "accepted", "idle",
         "writable", "writable", "exit 0", "end normal"),
        ((b"ABCDE", 2), (b"CDE", 0), (b"CDE" + CPR, 2), (b"E" + CPR, 7)), (OK,),
        replies=(CPR.hex(),)),
    "exit-before-paused-final-output": Case(
        "05 pause/resume and Exited vs OutputEnded / 12 final line while paused",
        "pause\noutput 6f6b\nexit 3\nend normal\nresume\n",
        ("pause", "idle", "exit 3", "idle", "resume", "output 6f6b", "end normal", "accepted"),
        frames=(OK,), operations=("pause", "resume", "close pty")),
    "output-completion-before-exit": Case(
        "05 Exited vs OutputEnded (reverse order)", "output 6f6b\nend normal\nexit 3\n",
        ("output 6f6b", "accepted", "end normal", "exit 3"), frames=(OK,)),
    "descendant-close-while-paused": Case(
        "05 PTY close discards / 12 descendant holds terminal open",
        "pause\noutput 6f6b\nexit 3\nclose\n",
        ("pause", "idle", "exit 3", "close", "end cancelled"),
        operations=("pause", "close pty", "close display")),
    "resize-and-redraw": Case(
        "05 display Resize and Redraw / 05 PTY resize applies geometry",
        "resize 6 2\noutput 6f6b\nredraw\nexit 0\nend normal\n",
        ("resize 6 2", "accepted", "output 6f6b", "accepted", "redraw", "accepted", "exit 0", "end normal"),
        frames=(frame((tuple("······"), tuple("······")), (0, 0)),
                frame((tuple("ok····"), tuple("······")), (0, 2)),
                frame((tuple("ok····"), tuple("······")), (0, 2))),
        operations=("resize 6 2 applied",),
        retained_frames=(frame((tuple("ok····"), tuple("······")), (0, 2))[5],)),
    "resize-frame-drop-and-loss-during-close": Case(
        "05 resize previous-size outcome, Dropped and exactly one terminal outcome / 12 composed faults",
        "resize-error\ndrop-frame\nresize 6 2\nredraw\ndie-close\nclose\n",
        ("resize 6 2", "dropped", "redraw", "accepted", "close"),
        frames=(frame((tuple("······"), tuple("······")), (0, 0), "dropped"),
                frame((tuple("······"), tuple("······")), (0, 0))), session="lost",
        operations=("resize 6 2 previous 8 2", "close pty interrupted"),
        retained_frames=("none",)),
    "truncation": Case(
        "05 ground rule 7 / 05 OutputEnded Errored", "output 6f6b\ndrop-output 21\nexit 1\n",
        ("output 6f6b", "accepted", "end errored", "exit 1"), frames=(OK,),
        operations=("discard 21",)),
    "paused-capacity-keeps-lifecycle": Case(
        "05 ground rule 7 / PTY pause bound, loss and lifecycle visibility",
        "pause\n" + "output 61\n" * 8 + "exit 1\nresume\n",
        ("pause", *("idle",) * 8, "exit 1", "resume", *("output 61",) * 7, "end errored", "accepted"),
        frames=(frame((tuple("aaaaaaa·"), BLANK), (0, 7)),),
        operations=("pause", "discard 61", "resume", "close pty")),
    "exit-races-write": Case(
        "05 PTY write to an already exited child yields NoChild",
        "batch 2\ntext 61\nexit 3\nend normal\n",
        ("text 61", "exit 3", "end normal"), ((b"a", 0),), no_child=True),
    "loss-after-output-completion": Case(
        "05 DriverLost and single output end / PTY exit remains unknown",
        "output 6f6b\nend normal\ndie\n",
        ("output 6f6b", "accepted", "end normal"), frames=(OK,), session="lost",
        operations=("die",)),
    "midstream-death": Case(
        "05 Display DriverLost and PTY terminal loss", "output 6f6b\ndie\n",
        ("output 6f6b", "accepted"), frames=(OK,), session="lost", operations=("die",)),
    "dispatch-deadline-poison": Case(
        "05 Bridge bounded polling and deadline poison", "output 6f6b\nhold\n",
        ("output 6f6b", "accepted"), frames=(OK,), session="deadline", operations=("hold",)),
    "printable-composition-and-modified-key": Case(
        "05 Display one action one route and cluster/span / 12 composition",
        "text 61\ntext c3a9\nkey 99 2\noutput e7958ccc81\nexit 0\nend normal\n",
        ("text 61", "text c3a9", "key 99 2", "output e7958ccc81", "accepted", "exit 0", "end normal"),
        ((b"a", 1), ("é".encode(), 2), (b"\x03", 1)),
        (frame((("界́", "›", *tuple("······")), BLANK), (0, 2)),)),
}
