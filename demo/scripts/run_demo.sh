#!/usr/bin/env bash
# The whole MVP, in order. Stops at the first step that fails; nothing after a failure is claimed.
set -euo pipefail
d="$(dirname "$0")"
"$d/00_validate_toolchain.sh"
"$d/configure.sh"
"$d/01_migrate.sh"
"$d/02_verify.sh"
"$d/03_inject_bug.sh"
"$d/04_repair.sh"
"$d/05_final.sh"
