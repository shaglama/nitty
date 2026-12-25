# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Cycle 3.3 expectations, authored from the configuration format."""

from dataclasses import dataclass

ANSI = (0x000000, 0x800000, 0x008000, 0x808000, 0x000080, 0x800080,
        0x008080, 0xc0c0c0, 0x808080, 0xff0000, 0x00ff00, 0xffff00,
        0x0000ff, 0xff00ff, 0x00ffff, 0xffffff)

FULL = b"""# local defaults
program = /bin/sh
args = -i
cwd = /base=$HOME
columns = 16
rows = 8
foreground = #010203
background = #040506
""" + b"".join(f"color{i} = #{0x100000 + i:06x}\n".encode() for i in range(16)) + b"""
[desk]
args = -c\tprintf '%s' "${1}"\targv zero\tliteral = $HOME
columns = 6
foreground = #0ABCdE
color4 = #123456

[spare]
program = /unused
rows = 3
"""

@dataclass(frozen=True)
class Case:
    config: bytes | None
    profile: str | None = None
    diagnostic: str | None = None
    size: tuple = (8, 2)
    spawn: tuple = ()
    palette: tuple = (*ANSI, 0xc0c0c0, 0)
    missing: bool = False


CASES = {
    "no-config": Case(None),
    "empty-file": Case(b""),
    "minimal": Case(b"\r\n # comment\r\ncolumns = 1", size=(1, 2)),
    "full": Case(FULL, "desk", size=(6, 8),
                 spawn=(b"/bin/sh", b"""-c\tprintf '%s' "${1}"\targv zero\tliteral = $HOME""",
                        b"/base=$HOME"),
                 palette=(*(0x123456 if i == 4 else 0x100000 + i for i in range(16)),
                          0x0abcde, 0x040506)),
    "base-only": Case(b"rows=8\n[extra]\nrows=1", size=(8, 8)),
    "empty-args": Case(b"args=\n", spawn=(None, b"", None)),
    "limits": Case((b"#" + b"x" * 254 + b"\n") * 15 + b"#" + b"x" * 255,
                   diagnostic="line too long at line 16"),
    "four-profiles": Case(b"[a]\n[b]\n[c]\n[d]\nrows=3", "d", size=(8, 3)),
    "eight-args": Case(b"args=a\tb\tc\td\te\tf\tg\th",
                       spawn=(None, b"a\tb\tc\td\te\tf\tg\th", None)),
    "file-limit": Case((b"#" + b"x" * 254 + b"\n") * 16),
    "oversized": Case(b"\n" * 4097, diagnostic="file too large"),
    "syntax": Case(b"[broken\n", diagnostic="malformed syntax at line 1"),
    "no-equals": Case(b"program\n", diagnostic="malformed syntax at line 1"),
    "overlong": Case(b" " * 256, diagnostic="line too long at line 1"),
    "unknown": Case(b"clipboard = true\n", diagnostic="unknown key at line 1"),
    "unknown-color": Case(b"color16=#ffffff", diagnostic="unknown key at line 1"),
    "duplicate": Case(b"rows=1\nrows=2", diagnostic="duplicate key at line 2"),
    "duplicate-profile-key": Case(b"[p]\nrows=1\nrows=2", "p",
                                  diagnostic="duplicate key at line 3"),
    "duplicate-section": Case(b"[p]\n[p]", diagnostic="duplicate profile at line 2"),
    "too-many-profiles": Case(b"[a]\n[b]\n[c]\n[d]\n[e]",
                              diagnostic="too many profiles at line 5"),
    "bad-section-name": Case(b"[space name]", diagnostic="invalid profile name at line 1"),
    "selector-space": Case(b"", "a b", diagnostic="invalid profile name"),
    "late-syntax": Case(b"\n" * 4090 + b"x", diagnostic="malformed syntax at line 4091"),
    "bad-selector": Case(b"", "a" * 33, diagnostic="invalid profile name"),
    "empty-selector": Case(b"", "", diagnostic="invalid profile name"),
    "missing-profile": Case(b"[other]\n", "desk", diagnostic="requested profile was not found"),
    "profile-without-file": Case(None, "desk", diagnostic="requested profile was not found"),
    "missing-file": Case(None, diagnostic="could not read file", missing=True),
    "bad-geometry": Case(b"columns=17", diagnostic="invalid columns at line 1"),
    "bad-rows": Case(b"[unused]\nrows=0", diagnostic="invalid rows at line 2"),
    "bad-user-copy": Case(b"user_copy=true", diagnostic="invalid user_copy at line 1"),
    "duplicate-user-copy": Case(b"user_copy=off\nuser_copy=on", diagnostic="duplicate key at line 2"),
    "bad-color": Case(b"foreground=#G00000", diagnostic="invalid color at line 1"),
    "empty-program": Case(b"program= ", diagnostic="invalid program at line 1"),
    "empty-cwd": Case(b"cwd= ", diagnostic="invalid cwd at line 1"),
    "empty-arg": Case(b"args=a\t\tb", diagnostic="invalid args at line 1"),
    "too-many-args": Case(b"args=" + b"\t".join([b"x"] * 9), diagnostic="invalid args at line 1"),
    "nul": Case(b"# comment\x00\n", diagnostic="invalid byte at line 1"),
}

# A real child checks the selected program's arguments, cwd and initial PTY
# size. It draws reversed defaults in cell 1 and configured ANSI blue in
# cell 2. Cell 3 remains the default background. OSC setter traffic must not
# change the palette. The child keeps the painted window alive for sampling.
NATIVE_COMMAND = (
    r"""test "$1" = 'profile arg' && test "$2" = '$HOME=literal' && """
    r"""test "${PWD##*/}" = 'profile cwd' && test "$TERM" = xterm && """
    r"""test "$(stty size)" = '4 10' && touch profile-ok || exit 9; """
    r"""printf '\033]10;#ff0000\007\033]11;#ff0000\007\033]4;4;#ff0000\007'; """
    r"""printf '\033[?25l\033[7m \033[0;44m \033[0m\033]2;Configured\007'; read -r line"""
)
NATIVE = (
    "program=/bin/false\nrows=4\nforeground=#345678\nbackground=#123456\n"
    "[check]\nprogram=/bin/sh\ncolumns=10\ncolor4=#abcdef\ncwd=profile cwd\n"
    "args=probe.sh\tprofile arg\t$HOME=literal\n"
)
