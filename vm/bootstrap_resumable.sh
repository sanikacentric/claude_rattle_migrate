#!/bin/bash
# Resumable driver for rattle/bootstrap.sh at anthropics/rattle 3237c14, for machines that stop before it ends
# (a 4-core codespace stops after 12 hours; its disk is kept). Run it from rattle/rattle.
#
# It runs the same commands as bootstrap.sh, in the same order, from Rattle's own bootstrap/steps.sh.
# Nothing in Rattle is changed. The only differences:
#   - build/stage1 is not wiped at the start, so Stage 1 goes on from its WORK folder. Rattle supports this:
#     reference/stage0/stage0.sh says "A run goes on from where the last one with the same WORK stopped",
#     and each of its steps writes a temporary file and renames it only when the step succeeds.
#   - When a stage ends successfully, build/resume/stageN records the sha256 of every file it produced.
#     A later run skips that stage only if every hash still matches. Otherwise stages 2-5 are rebuilt
#     from an empty folder, and every stage after it is wiped too.
# The final byte-for-byte comparison of stages 4 and 5 is unchanged.
set -euo pipefail
cd "${RATTLE_DIR:-.}"
source bootstrap/steps.sh

marks=build/resume
mkdir -p $marks build/stage{1..5}
rm -f build/rattle
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache   # as in bootstrap.sh

stamp() { echo "$1 ($(date -u +%FT%TZ))"; }
finished() { [ -s $marks/stage$1 ] && sha256sum --check --status $marks/stage$1; }
record() { local n=$1; shift; sha256sum "$@" > $marks/stage$n.new && mv $marks/stage$n.new $marks/stage$n; }
# wipe_from N: empties stages N..5 and forgets that they finished.
wipe_from() { local s; for ((s = $1; s <= 5; s++)); do rm -rf build/stage$s $marks/stage$s; mkdir -p build/stage$s; done; }
files_of() { find "$1" -type f | sort; }

# Stage 0 always runs: Cargo and the generators skip work that is already up to date.
stamp "Stage 0"
build_antt
generate_sources
bootstrap/mounts/generate.sh

if finished 1; then stamp "Stage 1 already finished (hash checked)"; else
  stamp "Stage 1"
  wipe_from 2
  compile_with_antt build/stage1/bootstrap
  record 1 build/stage1/bootstrap          # the only file of stage 1 that later stages use
fi

if finished 2; then stamp "Stage 2 already finished (hashes checked)"; else
  stamp "Stage 2"
  wipe_from 2
  compile_with_prover build/stage1/bootstrap build/stage2
  build_image
  link build/stage1/bootstrap build/stage2 rattle --image $image
  record 2 $(files_of build/stage2) $image
fi

if finished 3; then stamp "Stage 3 already finished (hashes checked)"; else
  stamp "Stage 3"
  wipe_from 3
  optimize build/stage2/rattle build/stage3
  link build/stage2/rattle build/stage3 rattle --image $image
  record 3 $(files_of build/stage3)
fi

for stage in 4 5; do
  if finished $stage; then stamp "Stage $stage already finished (hashes checked)"; continue; fi
  stamp "Stage $stage"
  wipe_from $stage
  optimize build/stage$((stage - 1))/rattle build/stage$stage -O3 --profile compiler/cli/rattle/profile.txt
  link build/stage$((stage - 1))/rattle build/stage$stage rattle --image $image
  record $stage $(files_of build/stage$stage)
done

diff --recursive --brief build/stage4 build/stage5
install build/stage5/rattle build/rattle
echo "Stages 4 and 5 are equal. The compiler is build/rattle, and no theorem covers it."
sha256sum build/rattle
