#!/usr/bin/env bash
# All 18 trials (3 routines x 2 conditions x 3 repetitions) in a seeded random order, which is logged.
# STATUS: implemented; NOT YET RUN (pending VM).
set -euo pipefail
cd "$(dirname "$0")/.."
MODEL="${MODEL:-claude-opus-5-5}"
mkdir -p results
python3 - <<'EOF' > results/trial_order.txt
import itertools, random
trials = list(itertools.product(["parse_i32", "utf8_valid", "base64_encode"], ["A", "B"], [1, 2, 3]))
random.Random(2026).shuffle(trials)
for routine, condition, rep in trials:
    print(routine, condition, rep)
EOF
while read -r routine condition rep; do
    echo "=== $routine $condition rep $rep ==="
    python3 -m runner.run_trial --routine "$routine" --condition "$condition" --rep "$rep" --model "$MODEL" \
        || echo "trial failed to complete: $routine $condition $rep" >> results/incomplete.txt
done < results/trial_order.txt
python3 -m runner.report > results/REPORT.md
