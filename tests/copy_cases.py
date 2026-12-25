# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Shared keyboard copy fixtures for the recording fake and Linux driver."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    script: str
    clipboard: tuple[str, ...] = ()
    transitions: tuple[str, ...] = ("enter", "exit")
    writes: tuple[str, ...] = ()
    config: bytes | None = None
    profile: str | None = None


BEGIN = "key 120 3\n"
BLOCK = "key 118 2\n"
ENTER = "key 1 0\n"
ESCAPE = "key 2 0\n"
WAIT = "after 45000000\n"
HARD = b"  ab  \r\n cd  "
SOFT = b"ab      Z  "


def keys(commands):
    return "".join(f"text {ord(key):02x}\n" for key in commands)


def output(data):
    return f"output {data.hex()}\n" + WAIT


def check_value(text):
    return f"clipboard-is {text.encode().hex()}\n"


def selection(data, key_script, expected, submit=keys("y")):
    return Case(output(data) + BEGIN + key_script + submit + check_value(expected),
                (f"{len(expected.encode())} accepted",))


CASES = {
    "cancel-and-unbound": Case(
        output(HARD) + BEGIN + keys("gvu") + "paste 7061737465 0\n" + ESCAPE +
        BEGIN + keys("gvq") + BEGIN + ENTER + keys("z"),
        transitions=("enter", "exit") * 3, writes=("7a 1",)),
    "character-hard": selection(HARD, keys("g^vj$"), "ab\n cd"),
    "line-hard": selection(HARD, keys("gVj"), "  ab\n cd\n", ENTER),
    "block-hard": selection(HARD, keys("gl") + BLOCK + keys("j$"), " ab\ncd"),
    "character-soft": selection(SOFT, keys("gvj$"), "ab      Z"),
    "line-soft": selection(SOFT, keys("gVj"), "ab      Z\n"),
    "block-soft": selection(SOFT, keys("g") + BLOCK + keys("jll"), "ab Z"),
    "swap-and-freeze": Case(
        output(b"abc") + BEGIN + keys("glvlo") +
        output(b"\x1b[HXYZ") + keys("hy") + check_value("abc") +
        BEGIN + keys("gvy") + check_value("X"),
        ("3 accepted", "1 accepted"), ("enter", "exit") * 2),
    "split-focus": Case(
        "layout\n" + output(b"abc") + "spawn\n" + WAIT +
        "target 2\n" + output(b"xyz") + "window\nsplit\n" + WAIT + BEGIN + keys("gv") +
        "focus\n" + WAIT + keys("z") + BEGIN + keys("gv$y") + check_value("xyz"),
        ("3 accepted",), ("enter", "exit") * 2, ("7a 1",)),
    "replacement-and-refusal": Case(
        output(b"abc\r\nxyz") + BEGIN + keys("gv$y") + check_value("abc") +
        "refuse-copy\n" + BEGIN + keys("Gv$y") + check_value("abc") +
        BEGIN + keys("Gv$y") + check_value("xyz") +
        output(b"\x1b]52;c;d3Jvbmc=\x07") + check_value("xyz"),
        ("3 accepted", "3 dropped host", "3 accepted"), ("enter", "exit") * 3),
    "wide-and-combining": selection("A界é ".encode(), keys("gllvhy"), "界é", ""),
    "word-motions": selection(b" ab cd", keys("gwewbve"), "ab"),
    "page-motions": selection(HARD, "key 1114118 0\n" + keys("0V") + "key 1114119 0\n",
                              "  ab\n cd\n"),
    "empty-copy": selection(b" ", keys("gv"), ""),
    "disabled": Case(output(HARD) + BEGIN + keys("z"), transitions=(),
                     writes=("7a 1",), config=b"user_copy = off\n"),
    "profile-override": Case(
        output(b"abc") + BEGIN + keys("gvy") + check_value("a"), ("1 accepted",),
        config=b"user_copy = off\n[copy]\nuser_copy = on\n", profile="copy"),
}
