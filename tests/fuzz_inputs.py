# By Sol (OpenAI), task by Muse Wonder (Meta).
"""Generate deterministic byte files for the parser replay binary."""

import argparse
from pathlib import Path
from random import Random

SEED = 0x4E49545459
COUNT = 10_000


def generate(directory, corpus=(), *, seed=SEED, count=COUNT):
    rng = Random(seed)
    directory.mkdir(parents=True, exist_ok=True)
    for index in range(count):
        if corpus and index % 4 == 0:
            source = corpus[rng.randrange(len(corpus))]
            offset = rng.randrange(len(source) + 1)
            data = source[:offset] + rng.randbytes(rng.randrange(129)) + source[offset + 1 :]
        else:
            data = rng.randbytes(rng.randrange(2049))
        path = directory / f"{index:03}.bin"
        path.write_bytes(data)
        yield path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    for _ in generate(args.directory):
        pass
