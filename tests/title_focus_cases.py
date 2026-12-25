# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Cycle 3.4 stimuli and expected records shared by the Bridge hosts."""

from ownership_cases import Case
from session_cases import output


SETTLE = "after 60000000\n"
ENABLE = output(b"\x1b[?1004h")
DISABLE = output(b"\x1b[?1004l")
GAIN, LOSS = "1b5b49", "1b5b4f"
UP, DOWN = "window-focus 1\n", "window-focus 0\n"
PUSH = output(b"\x1b[22;2t")
POP = output(b"\x1b[23;2t")


def title(label):
    return output(b"\x1b]2;" + label.encode("utf-8") + b"\x07")


def labels(*values):
    return tuple(" ".join(str(ord(scalar)) for scalar in value) for value in values)


CASES = {
    "startup-and-explicit-empty": Case(
        POP + PUSH + title("temporary") + SETTLE + POP + SETTLE
        + title("") + SETTLE + PUSH + title("Ω") + SETTLE + POP + SETTLE
        + POP + SETTLE + "close\n",
        writes=(), titles=labels("temporary", "Nitty", "", "Ω", ""),
        closes=(73,), endings=("cancelled",),
    ),
    "window-stack-overflow": Case(
        "".join(title(label) + PUSH + SETTLE for label in "abcde")
        + title("current") + SETTLE + (POP + SETTLE) * 5 + "close\n",
        writes=(), titles=labels(*"abcde", "current", "e", "d", "c", "b"),
        closes=(73,), endings=("cancelled",),
    ),
    "title-ownership": Case(
        "layout\nspawn\n" + SETTLE + title("left") + PUSH + SETTLE + title("left-new") + SETTLE
        + "target 2\n" + title("right") + PUSH + title("right-new") + SETTLE
        + "activate\n" + SETTLE + POP + SETTLE + "activate\n" + SETTLE
        + "target 1\n" + POP + SETTLE + "close\n",
        writes=(), titles=labels("left", "left-new", "right-new", "right", "left-new", "left"),
        selections=(74, 73),
    ),
    "mode-enable-and-close": Case(
        UP + ENABLE + UP + "close\n",
        writes=((73, LOSS),), closes=(73,), endings=("cancelled",),
    ),
    "only-one-child-enabled": Case(
        "spawn\n" + UP + ENABLE + "activate\n" + DOWN + UP + "close\n",
        writes=((73, LOSS),), selections=(74,),
    ),
    "window-and-tab-transitions": Case(
        "layout\nspawn\n" + UP + ENABLE + UP + DOWN + DOWN + UP
        + "activate\n" + DOWN + UP + "target 2\n" + ENABLE
        + "batch 2\nactivate\ntext 61\n"
        + "target 1\n" + DISABLE + "activate\n" + DOWN + UP
        + "target 2\n" + DISABLE + "close\n",
        writes=((73, LOSS), (73, GAIN), (73, LOSS), (74, LOSS),
                (73, GAIN), (73, "61"), (74, GAIN), (74, LOSS), (74, GAIN)),
        selections=(74, 73, 74),
    ),
    "split-switch-and-retire": Case(
        "layout\nspawn\n" + UP + ENABLE + "target 2\n" + ENABLE
        + "focus\nsplit\nfocus\n" + "exit 0\nend normal\n"
        + DOWN + UP + "close\n",
        writes=((73, LOSS), (74, GAIN), (73, GAIN), (73, LOSS), (73, GAIN), (73, LOSS)),
        sizes=((73, 3, 2), (74, 3, 2), (73, 8, 2)), selections=(74, 73),
        closes=(74, 73), endings=("normal", "cancelled"),
    ),
    "reset-and-partial-write": Case(
        ENABLE + "limit 1\n" + UP + "limit 64\nwritable\n"
        + output(b"\x1b[!p") + DOWN + output(b"\x1bc") + UP + "close\n",
        writes=((73, GAIN), (73, "5b49"), (73, LOSS)), prefixes=(1, 2, 3),
        closes=(73,), endings=("cancelled",),
    ),
    "switch-with-backpressure": Case(
        "spawn\n" + UP + ENABLE + "limit 1\n" + "target 2\n" + ENABLE
        + "activate\ntext 61\nactivate\ntarget 1\nlimit 64\nwritable\n"
        + DISABLE + "close\n",
        writes=((73, LOSS), (73, "5b4f"), (74, GAIN), (74, "61" + LOSS), (73, GAIN)),
        prefixes=(1, 2, 3, 4, 3), selections=(74, 73),
    ),
}
