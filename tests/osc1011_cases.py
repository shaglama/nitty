# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Cycle 3.5 stimuli and independently specified PTY replies."""

from ownership_cases import Case
from session_cases import output

BEL, ST = b"\x07", b"\x1b\\"
CONFIG = b"foreground=#ffffff\nbackground=#ffffff\n[query]\nforeground=#1234ab\nbackground=#00cdff\n"


def osc(command, fields, end=BEL):
    return b"\x1b]" + command + b";" + fields + end


FG_BEL = osc(b"10", b"rgb:1212/3434/abab")
BG_BEL = osc(b"11", b"rgb:0000/cdcd/ffff")
FG_ST = osc(b"10", b"rgb:1212/3434/abab", ST)
BG_ST = osc(b"11", b"rgb:0000/cdcd/ffff", ST)
PAIR = osc(b"10", b"?;?", ST)
SETS = osc(b"10", b"#abcdef;#102030") + osc(b"11", b"red", ST)
MALFORMED = (osc(b"10", b"??") + osc(b"11", b"? ")
             + osc(b"10", b"?\x00;?") + osc(b"10", b"")
             + b"\x1b]10?\x07" + b"\x1b]10;?\x18"
             + b"\x1b]10;?\x1b[5n")
STATUS = b"\x1b[0n"


def single(script, *replies):
    return Case(script + "close\n", writes=tuple((73, data.hex()) for data in replies),
                closes=(73,), endings=("cancelled",))


# Config text is shared across hosts, including the production probe.
CASES = {
    "defaults": (None, single(
        output(osc(b"10", b"?")) + output(osc(b"11", b"?", ST)),
        osc(b"10", b"rgb:c0c0/c0c0/c0c0"), osc(b"11", b"rgb:0000/0000/0000", ST),
    )),
    "configured": (CONFIG, single(
        output(osc(b"10", b"?", ST)) + output(osc(b"11", b"?")), FG_ST, BG_BEL,
    )),
    "sets-ignored": (CONFIG, single(output(SETS) + output(PAIR), FG_ST + BG_ST)),
    "mixed-fields": (CONFIG, single(
        output(osc(b"10", b"#abcdef;?")) + output(osc(b"10", b"?;red"))
        + output(osc(b"10", b";?")) + output(osc(b"11", b"?;?;?"))
        + output(osc(b"10", b"?;?;?") + osc(b"12", b"?") + osc(b"4", b"1;?")),
        BG_BEL, FG_BEL, BG_BEL, BG_BEL, FG_BEL + BG_BEL,
    )),
    "malformed-and-aborted": (CONFIG, single(output(MALFORMED), STATUS)),
    "background-and-active": (CONFIG, Case(
        "spawn\ntarget 2\n" + output(PAIR) + "target 1\n" + output(PAIR) + "close\n",
        writes=((74, (FG_ST + BG_ST).hex()), (73, (FG_ST + BG_ST).hex())),
    )),
    "fragmented-and-backpressured": (CONFIG, Case(
        "limit 3\n" + "".join(output(bytes([byte])) for byte in PAIR)
        + output(b"\x1b[6n") + "text 78\nlimit 64\nwritable\nclose\n",
        writes=((73, (FG_ST + BG_ST).hex()),
                (73, ((FG_ST + BG_ST)[3:] + b"\x1b[1;1Rx").hex())),
        prefixes=(3, 54), closes=(73,), endings=("cancelled",),
    )),
}
