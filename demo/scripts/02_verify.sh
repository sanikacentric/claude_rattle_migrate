#!/usr/bin/env bash
# Re-run Rattle's verification ourselves (we don't take Claude's word for it), lock the contract,
# and compare the port's behavior with the legacy C binary.
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$DEMO"
step "Rattle verification of Claude's port"
set +e; bazel build //port:port 2>&1 | tee "$T/02_verify.log"; code=${PIPESTATUS[0]}; set -e
echo "exit code: $code" | tee -a "$T/02_verify.log"
[[ $code -eq 0 ]] || { echo "Not verified. Nothing is claimed. See transcript/02_verify.log"; exit 1; }

step "Lock the contract"
python3 tools/contract_lock.py lock | tee "$T/02_contract.txt"

step "Behavior vs legacy C"
bazel build //probe:probe 2>&1 | tail -3
probe="$DEMO/$(bazel cquery //probe:probe --output=files 2>/dev/null | tail -1)"
python3 tools/compare.py --legacy legacy/card_check --port "$probe" | tee "$T/02_behavior.json"

rm -rf "$T/port_verified" && mkdir -p "$T/port_verified" && cp -r port/src port/specs port/proofs port/NOTES.md "$T/port_verified/" 2>/dev/null || true
