#!/usr/bin/env bash
# Steps 1-4: Claude reads the legacy C, writes the Rattle port, its contract and proofs, and runs Rattle's
# verifier until it passes. Claude does all of it; nothing in port/ is written by hand.
# Runs as an interactive session on your Claude subscription.
set -euo pipefail
source "$(dirname "$0")/env.sh"
step "Claude migrates legacy/luhn.c to Rattle"
run_claude "$DEMO/prompts/migrate.md" "$T/01_claude_session.jsonl" "$T/01_verifier_calls.log"
