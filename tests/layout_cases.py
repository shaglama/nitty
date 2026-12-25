# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Cycle 3.2 expectations written from the layout brief before replay."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LayoutCase:
    script: str
    sizes: tuple
    frames: tuple
    writes: tuple = ()
    selections: tuple = ()
    dropped_frames: tuple = ()
    closes: tuple = (73, 74)
    endings: tuple = ("cancelled", "cancelled")


# Each frame is (mode, active handle, tab labels, visible panes).
# A pane is (handle, columns, rows, first cell). ASCII first cells denote scalars.
CASES = {
    "split-resize-and-exit": LayoutCase(
        """spawn
after 50000000
batch 3
output 41
target 2
output 42
split
after 50000000
window
resize 11 4
after 50000000
focus
text 62
after 50000000
exit 7
end normal
after 50000000
text 61
close
""",
        ((73, 3, 2), (74, 3, 2), (73, 5, 4), (74, 5, 4), (73, 11, 4)),
        (
            ("tabs", 73, ("", ""), ((73, 8, 2, "\x00"),)),
            ("split", 73, (), ((73, 3, 2, "A"), (74, 3, 2, "B"))),
            ("split", 73, (), ((73, 5, 4, "A"), (74, 5, 4, "B"))),
            ("split", 74, (), ((73, 5, 4, "A"), (74, 5, 4, "B"))),
            ("plain", 73, (), ((73, 11, 4, "A"),)),
        ),
        writes=((74, "62"), (73, "61")),
        selections=(74, 73), closes=(74, 73), endings=("normal", "cancelled"),
    ),
    "tabs-hidden-and-exit": LayoutCase(
        """spawn
after 50000000
batch 2
output 411b5d323b6c65667407
target 2
output 421b5d323b726967687407
after 50000000
output 0d43
after 50000000
window
resize 10 3
target 2
pty-size 8 2
after 50000000
activate
pty-size 10 3
after 50000000
text 62
target 1
exit 0
end normal
after 50000000
text 63
close
""",
        ((73, 10, 3), (74, 10, 3)),
        (
            ("tabs", 73, ("", ""), ((73, 8, 2, "\x00"),)),
            ("tabs", 73, ("left", "right"), ((73, 8, 2, "A"),)),
            ("tabs", 73, ("left", "right"), ((73, 10, 3, "A"),)),
            ("tabs", 74, ("left", "right"), ((74, 10, 3, "C"),)),
            ("tabs", 74, ("right",), ((74, 10, 3, "C"),)),
        ),
        writes=((74, "62"), (74, "63")),
        selections=(74,), endings=("normal", "cancelled"),
    ),
    "switch-layout-preserves-both": LayoutCase(
        """spawn
after 50000000
batch 2
output 41
target 2
output 42
after 50000000
split
after 50000000
focus
after 50000000
split
after 50000000
activate
after 50000000
split
after 50000000
close
""",
        ((73, 3, 2), (74, 3, 2), (74, 8, 2), (73, 8, 2), (73, 3, 2), (74, 3, 2)),
        (
            ("tabs", 73, ("", ""), ((73, 8, 2, "\x00"),)),
            ("tabs", 73, ("", ""), ((73, 8, 2, "A"),)),
            ("split", 73, (), ((73, 3, 2, "A"), (74, 3, 2, "B"))),
            ("split", 74, (), ((73, 3, 2, "A"), (74, 3, 2, "B"))),
            ("tabs", 74, ("", ""), ((74, 8, 2, "B"),)),
            ("tabs", 73, ("", ""), ((73, 8, 2, "A"),)),
            ("split", 73, (), ((73, 3, 2, "A"), (74, 3, 2, "B"))),
        ),
        selections=(74, 73),
    ),
    "narrow-window-and-hidden-label": LayoutCase(
        """spawn
after 50000000
batch 3
output 41
target 2
output 42
split
after 50000000
window
resize 2 2
after 50000000
target 2
output 1b5d323b6e657707
after 50000000
split
after 50000000
close
""",
        ((73, 3, 2), (74, 3, 2), (73, 2, 2)),
        (
            ("tabs", 73, ("", ""), ((73, 8, 2, "\x00"),)),
            ("split", 73, (), ((73, 3, 2, "A"), (74, 3, 2, "B"))),
            ("tabs", 73, ("", ""), ((73, 2, 2, "A"),)),
            ("tabs", 73, ("", "new"), ((73, 2, 2, "A"),)),
        ),
    ),
    "active-tab-exit-fits-survivor": LayoutCase(
        """spawn
after 50000000
activate
after 50000000
resize 12 4
after 50000000
target 1
pty-size 8 2
target 2
exit 0
end normal
after 50000000
target 1
pty-size 12 4
text 61
close
""",
        ((74, 12, 4), (73, 12, 4)),
        (
            ("tabs", 73, ("", ""), ((73, 8, 2, "\x00"),)),
            ("tabs", 74, ("", ""), ((74, 8, 2, "\x00"),)),
            ("tabs", 74, ("", ""), ((74, 12, 4, "\x00"),)),
            ("tabs", 73, ("",), ((73, 12, 4, "\x00"),)),
        ),
        writes=((73, "61"),), selections=(74, 73),
        closes=(74, 73), endings=("normal", "cancelled"),
    ),
    "largest-frame-and-retry": LayoutCase(
        """spawn
after 50000000
drop-frame
resize 16 8
after 50000000
split
after 50000000
close
""",
        ((73, 16, 8), (73, 7, 8), (74, 7, 8)),
        (
            ("tabs", 73, ("", ""), ((73, 8, 2, "\x00"),)),
            ("tabs", 73, ("", ""), ((73, 16, 8, "\x00"),)),
            ("tabs", 73, ("", ""), ((73, 16, 8, "\x00"),)),
            ("split", 73, (), ((73, 7, 8, "\x00"), (74, 7, 8, "\x00"))),
        ),
        dropped_frames=(1,),
    ),
}
