#!/bin/bash
# usage: harness.sh <candidate owner_interface.py> <label>
# Copies the last built Registry tree, swaps in the candidate, runs the owner-interface
# semantic tests plus the form probe; prints "<label> PASSED|FAILED <test id>" per test.
set -u
S=/tmp/claude-1000/-home-smirnov-jestor-VBC-exp-vbc-demo-code-factory/79c48db3-a21b-49be-a42a-6abbfc845c89/scratchpad
REG=/home/smirnov/jestor_VBC/exp_vbc/demo/code_factory_worktrees/registry-line/projects/registry
CAND="$1"
LABEL="$2"
LOG="$S/micro/last_${LABEL}.log"
T=$(mktemp -d -p "$S/micro")
mkdir -p "$T/registry/app"
cp -r "$REG/tests" "$T/registry/tests"
find "$T/registry/tests" -name __pycache__ -type d -prune -exec rm -rf {} +
cp "$REG"/build/*.py "$T/registry/app/"
cp "$CAND" "$T/registry/app/owner_interface.py"
cp "$S/micro/test_probe_forms.py" "$T/registry/tests/semantic/test_probe_forms.py"
(
  cd "$T/registry" && PYTHONPATH="$T/registry" timeout 900 /home/smirnov/jestor_VBC/venv/bin/python -m pytest -q \
    -p no:cacheprovider -rA \
    tests/semantic/test_probe_forms.py tests/semantic/test_a13_owner_session.py \
    tests/semantic/test_a16_import.py tests/semantic/test_a19_data_not_code.py
) > "$LOG" 2>&1
grep -E "^(PASSED|FAILED|ERROR) " "$LOG" | sed "s#^#${LABEL} #"
rm -rf "$T"
