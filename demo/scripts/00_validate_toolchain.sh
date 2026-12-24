#!/usr/bin/env bash
# Step 0: prove the Rattle toolchain works, using Anthropic's own examples, before touching our code.
#   (a) the README's first program: `echo hello | bazel run //tests/programs/cat` (proves it, runs it)
#   (b) a first program with a verdict: tests/first_programs/bank, output compared with its expected.txt
#   (c) a known-bad edit to cat must FAIL verification (the edit used in a public build report), then is restored
#   (d) Rattle's tests/outside: another Bazel module can use the rules, which is how demo/ is set up
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$RATTLE_DIR"
test -x build/rattle || { echo "build/rattle missing: run vm/setup.sh bootstrap first"; exit 1; }
git -C "$RATTLE_ROOT" log -1 --format='Rattle %H' | tee "$T/00_versions.txt"
build/rattle --version 2>/dev/null | tee -a "$T/00_versions.txt" || true
bazel --version | tee -a "$T/00_versions.txt"

step "(a) cat: prove and run"
echo hello | bazel run //tests/programs/cat 2>"$T/00a_cat.stderr.log" | tee "$T/00a_cat.stdout.txt"
grep -qx hello "$T/00a_cat.stdout.txt" && echo "OK: cat verified and echoed 'hello'"

step "(b) bank: verdict and expected output"
bazel build //tests/first_programs/bank 2>&1 | tee "$T/00b_bank_build.log"
bazel run //tests/first_programs/bank 2>/dev/null > "$T/00b_bank_output.txt"
if diff -u tests/first_programs/bank/expected.txt "$T/00b_bank_output.txt"; then echo "OK: bank output matches expected.txt"
else echo "NOTE: bank output differs from expected.txt (see diff above); investigate before continuing"; exit 1; fi

step "(c) a broken cat must fail verification"
trap 'git -C "$RATTLE_ROOT" checkout -- rattle/tests/programs/cat/src/main.rt' EXIT
sed -i 's/split_at(written)/split_at(bytes.len())/' tests/programs/cat/src/main.rt
if bazel build //tests/programs/cat > "$T/00c_cat_broken.log" 2>&1; then
    echo "UNEXPECTED: the broken cat verified"; exit 1
fi
echo "OK: verification failed as it should. First error lines:"; grep -m 5 -i -E "error|fail" "$T/00c_cat_broken.log" || true

step "(d) tests/outside: rules usable from another module"
(cd tests/outside && bazel build :program) 2>&1 | tee "$T/00d_outside.log"
echo -e "\nToolchain validated. Logs in $T/00*"
