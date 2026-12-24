#!/usr/bin/env bash
# Point the demo module at your Rattle checkout, give Claude Rattle's own Agent Skills, build the legacy C.
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$DEMO"
sed "s#@RATTLE_DIR@#$RATTLE_DIR#g" MODULE.bazel.in > MODULE.bazel
sed -e "s#@RATTLE_DIR@#$RATTLE_DIR#g" -e "s#@DISK_CACHE@#$BAZEL_DISK_CACHE#g" bazelrc.in > .bazelrc
cp "$RATTLE_DIR/.bazelversion" .bazelversion
rm -rf .claude/skills && mkdir -p .claude/skills
cp -r "$RATTLE_ROOT/skills/rattle" "$RATTLE_ROOT/skills/antt" .claude/skills/   # unmodified
make -C legacy card_check
python3 tools/compare.py --legacy legacy/card_check --oracle > "$T/legacy_vs_oracle.json" \
    && echo "OK: legacy C matches the independent oracle (transcript/legacy_vs_oracle.json)"
echo "Configured: MODULE.bazel -> $RATTLE_DIR, skills from $RATTLE_ROOT/skills"
