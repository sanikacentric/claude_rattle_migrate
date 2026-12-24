#!/usr/bin/env bash
# Step 6: a fresh Claude session reads Rattle's failure and fixes the implementation, with the contract locked.
# Runs as an interactive session on your Claude subscription.
set -euo pipefail
source "$(dirname "$0")/env.sh"
step "Claude analyzes the verification failure and repairs the port"
run_claude "$DEMO/prompts/repair.md" "$T/04_claude_session.jsonl" "$T/04_verifier_calls.log"
