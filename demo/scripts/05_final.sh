#!/usr/bin/env bash
# Step 7: the contract is unchanged, Rattle verifies the repaired port, and behavior still matches legacy C.
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$DEMO"
step "Contract unchanged?"
python3 tools/contract_lock.py check | tee "$T/05_contract_check.txt"
step "Rattle verification of the repaired port"
set +e; bazel build //port:port 2>&1 | tee "$T/05_verify.log"; code=${PIPESTATUS[0]}; set -e
echo "exit code: $code" | tee -a "$T/05_verify.log"
[[ $code -eq 0 ]] || { echo "Repaired port does not verify. Nothing is claimed."; exit 1; }
step "Behavior vs legacy C"
bazel build //probe:probe 2>&1 | tail -3
probe="$DEMO/$(bazel cquery //probe:probe --output=files 2>/dev/null | tail -1)"
python3 tools/compare.py --legacy legacy/card_check --port "$probe" | tee "$T/05_behavior.json"
rm -rf "$T/port_repaired" && mkdir -p "$T/port_repaired" && cp -r port/src port/specs port/proofs port/NOTES.md "$T/port_repaired/" 2>/dev/null || true
diff -ru "$T/port_verified/src" "$T/port_repaired/src" > "$T/05_repair.diff" || true
echo -e "\nDone. Everything shown in the demo is in $T/"
