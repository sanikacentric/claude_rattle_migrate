#!/usr/bin/env bash
# Step 5: introduce one real implementation bug (the contract is untouched) and show Rattle reject it.
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$DEMO"
step "Inject a bug into the verified port"
python3 tools/inject_bug.py | tee "$T/03_inject.log"
step "Rattle verification after the bug"
set +e; bazel build //port:port > "$T/03_verify_after_bug.log" 2>&1; code=$?; set -e
echo "exit code: $code" | tee -a "$T/03_verify_after_bug.log"
[[ $code -ne 0 ]] && echo "OK: Rattle rejected the buggy implementation. Compiler output: transcript/03_verify_after_bug.log"
grep -m 15 -i -E "error|goal|fail" "$T/03_verify_after_bug.log" || true
