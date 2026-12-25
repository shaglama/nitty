# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Ownership cases with independently specified per-child observations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    script: str
    writes: tuple
    sizes: tuple = ()
    selections: tuple = ()
    closes: tuple = (73, 74)
    endings: tuple = ("cancelled", "cancelled")
    drops: tuple = ()
    titles: tuple = ()
    cells: tuple = ()
    outcome: str = "closed"
    prefixes: tuple = ()


CASES = {
    "interleaved": Case(
        """spawn
batch 6
text 61
output 411b5b366e
resize 6 2
target 2
output 421b5b366e
resize 7 3
activate
pty-size 7 3
after 50000000
text 62
target 1
pty-size 6 2
exit 7
end normal
text 63
close
""",
        writes=((73, "61"), (73, "1b5b313b3252"), (74, "1b5b313b3252"),
                (74, "62"), (74, "63")),
        sizes=((73, 6, 2), (74, 7, 3)), selections=(74,),
        endings=("normal", "cancelled"), cells=((74, 66),),
    ),
    "activate-and-title": Case(
        """output 411b5d323b6f6e6507
after 50000000
spawn
target 2
output 421b5d323b74776f07
after 50000000
activate
after 50000000
text 62
activate
after 50000000
text 61
close
""",
        writes=((74, "62"), (73, "61")), selections=(74, 73),
        titles=("111 110 101", "116 119 111", "111 110 101"),
        cells=((73, 65), (74, 66), (73, 65)),
    ),
    "refusal-and-reuse": Case(
        """spawn
spawn
text 61
exit 0
end normal
after 50000000
text 62
spawn
activate
text 63
close
""",
        writes=((73, "61"), (74, "62"), (75, "63")), selections=(74, 75),
        closes=(73, 74, 75), endings=("normal", "cancelled", "cancelled"),
        drops=("capacity",),
    ),
    "window-close-with-live-children": Case(
        """spawn
pause
target 2
activate
pause
output 62
close
""",
        writes=(), selections=(74,),
    ),
    "exit-during-paste": Case(
        """spawn
paste 61 1
exit 0
end normal
paste 62 2
text 63
close
""",
        writes=((73, "61"), (74, "63")), selections=(74,),
        endings=("normal", "cancelled"),
    ),
    "driver-loss-on-window-close": Case(
        """spawn
die-close
close
""",
        writes=(), closes=(), outcome="lost",
    ),
    "partial-writes-and-paste": Case(
        """spawn
limit 1
text 6162
paste 63 1
activate
paste 64 2
target 2
output 421b5b366e
target 1
writable
activate
text 65
close
""",
        writes=((73, "6162"), (74, "1b5b313b3252"), (73, "626364"), (74, "65")),
        selections=(74,), drops=("paste in progress",), prefixes=(1, 6, 3, 1),
    ),
}
