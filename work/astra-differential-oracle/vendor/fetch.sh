#!/bin/sh
# Fetch the reference package the differential oracle compares against:
# @xterm/headless 5.5.0 (MIT licence, see LICENSE in this folder) from the npm registry.
# oracle.py reads vendor/headless-5.5.0.tgz and checks the same SHA-256 itself.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
URL=https://registry.npmjs.org/@xterm/headless/-/headless-5.5.0.tgz
SHA256=b4f1f94f36255d9bf8ed3e04f7453385b0a23b21b0fa5978deda19dacb56c7f2
OUT="$HERE/headless-5.5.0.tgz"
curl -fsSL -o "$OUT.part" "$URL"
echo "$SHA256  $OUT.part" | sha256sum -c -
mv "$OUT.part" "$OUT"
echo "fetched $OUT"
