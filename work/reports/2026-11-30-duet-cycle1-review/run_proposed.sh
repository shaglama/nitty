#!/bin/sh
# By Duet (Claude), review requested by shaglama.
# Copies nitty/ (with its staged pin/) to a temporary folder, appends the six
# proposed cases to that copy's parser_golden.json, and runs the copy's
# run.py. Needs what run.py needs: nitty/pin staged and LLVM/LLD 20.1.8.
# On current main each "Duet" case is expected to FAIL; each failure is a
# finding in ../2026-11-30-duet-cycle1-review.md. Nothing in the repo changes.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
NITTY=$(cd "$HERE/../../.." && pwd)
WORK=$(mktemp -d)
cp -R "$NITTY" "$WORK/nitty"
python3 -I - "$WORK/nitty/tests/parser_golden.json" "$HERE/proposed_cases.json" <<'PY'
import json, sys
cases = json.load(open(sys.argv[1], encoding="utf-8"))
cases += json.load(open(sys.argv[2], encoding="utf-8"))
json.dump(cases, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"parser cases now {len(cases)}")
PY
python3 -B -u "$WORK/nitty/tests/run.py" "$@" || echo "run.py exited $? (expected while the findings stand)"
echo "copy left at $WORK"
