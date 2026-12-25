# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Additional expectations for the exact terminfo claims."""

from session_cases import DONE, LEFT, key_case, output, Scenario


def ansi_pairs():
    # The core stores default as zero and the eight ANSI indices as 1..8.
    stream = bytearray()
    styles = []
    for fg in range(8):
        for bg in range(8):
            stream.extend(f"\x1b[{30 + fg}m\x1b[{40 + bg}mX".encode("ascii"))
            styles.append([fg, bg, 0, fg + 1, bg + 1])
        stream.extend(b"\x1b[39;49mD\r\n" if fg < 7 else b"\x1b[39;49mD")
    return {
        "name": "all eight ANSI foregrounds and backgrounds and pair reset",
        "size": [10, 8, 0],
        "hex": stream.hex(),
        "rows": ["XXXXXXXXD·"] * 8,
        "history": [],
        "styles": styles,
        "cursor": [7, 9, False],
        "replies": [],
    }


GOLDENS = [
    {
        "name": "LF at the right margin advances exactly one row",
        "size": [3, 3, 0],
        "input": "abc\nZ",
        "rows": ["abc", "··Z", "···"],
        "history": [],
        "cursor": [1, 2, True],
        "replies": [],
    },
    {
        "name": "home and clear",
        "size": [4, 2, 0],
        "input": "abcd\r\nWXYZ\x1b[H\x1b[2J",
        "rows": ["····", "····"],
        "history": [],
        "cursor": [0, 0, False],
        "replies": [],
    },
    ansi_pairs(),
]

# Xterm modifier parameters 2..8, in Shift/Alt/Control order.
MODIFIERS = {2: 1, 3: 4, 4: 5, 5: 2, 6: 3, 7: 6, 8: 7}
NAVIGATION = ("D", "C", "A", "B", "H", "F", 5, 6, 2, 3)
FUNCTIONS = ("P", "Q", "R", "S", 15, 17, 18, 19, 20, 21, 23, 24)


def modified_key_case(keys, first_key, counts):
    steps = []
    for parameter, count in counts:
        for offset, key in enumerate(keys[:count]):
            if keys == NAVIGATION and key == 2 and parameter == 2:
                # The X11 host handles Shift+Insert as a paste binding.
                continue
            sequence = (f"\x1b[1;{parameter}{key}" if isinstance(key, str)
                        else f"\x1b[{key};{parameter}~")
            steps.append(((first_key + offset, MODIFIERS[parameter]), sequence.encode("ascii")))
    return key_case(*steps)


KEYS = {
    "terminfo-backspace": key_case((4, b"\x7f")),
    "terminfo-modified-navigation": modified_key_case(
        NAVIGATION, LEFT, [(parameter, len(NAVIGATION)) for parameter in MODIFIERS]),
    "terminfo-modified-functions": modified_key_case(
        FUNCTIONS, LEFT + 10, [(2, 12), (5, 12), (6, 12), (3, 12), (4, 3)]),
    "terminfo-paste-disable": Scenario(
        output(b"\x1b[?2004h") + "paste 61 3\n" +
        output(b"\x1b[?2004l") + "paste 62 3\n" + DONE,
        writes=((b"\x1b[200~a\x1b[201~", 13), (b"b", 1))),
}
