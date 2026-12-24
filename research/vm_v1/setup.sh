#!/usr/bin/env bash
# Reproducible VM setup for the rattle-migrate experiment.
# Target: Ubuntu 24.04 LTS, x86-64, >= 12 cores, >= 32 GiB RAM, >= 150 GB free disk (see vm/README.md).
#
#   ./vm/setup.sh deps        # packages, rustup, bazelisk, Node + Claude Code     (~10 min)
#   ./vm/setup.sh rattle      # clone Rattle at the pinned commit
#   ./vm/setup.sh bootstrap   # build the Rattle compiler (README: 4-6 h on 12 cores / 32 GiB); run inside tmux
#   ./vm/setup.sh smoke       # Anthropic's own out-of-tree check (tests/outside) + our legacy checks
#   ./vm/setup.sh all         # all of the above, in order
#
# STATUS: written from the Rattle README and repo at the pinned commit; NOT YET RUN on a VM.
set -euo pipefail

RATTLE_COMMIT=3237c1496bb7566637d2bacf51c67d8c984d4e56
RATTLE_ROOT="${RATTLE_ROOT:-$HOME/rattle}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOGS="$HOME/vm-logs"; mkdir -p "$LOGS"

check_machine() {
    local cores mem_gb disk_gb
    cores=$(nproc); mem_gb=$(( $(awk '/MemTotal/ {print $2}' /proc/meminfo) / 1024 / 1024 ))
    disk_gb=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
    echo "machine: $(uname -m), $cores cores, ${mem_gb} GiB RAM, ${disk_gb} GB free"
    [[ $(uname -m) == x86_64 ]] || { echo "Rattle supports x86-64 Linux only"; exit 1; }
    (( cores >= 12 ))   || echo "WARNING: README assumes 12 cores; proving uses at least 12 threads"
    (( mem_gb >= 30 ))  || echo "WARNING: README asks for 32 GiB of memory"
    (( disk_gb >= 120 )) || echo "WARNING: README's test suite asks for 100 GB of disk; leave headroom"
}

deps() {
    check_machine
    sudo apt-get update
    sudo apt-get install -y build-essential git curl python3 python3-venv unzip zip tmux pkg-config
    bash --version | head -1   # README needs Bash >= 4.4
    ls --version | head -1     # README needs GNU coreutils >= 8.31
    if ! command -v rustup >/dev/null; then
        curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
    fi
    # shellcheck disable=SC1091
    source "$HOME/.cargo/env"
    if ! command -v bazel >/dev/null; then
        sudo curl -fsSL -o /usr/local/bin/bazel \
            https://github.com/bazelbuild/bazelisk/releases/latest/download/bazelisk-linux-amd64
        sudo chmod +x /usr/local/bin/bazel   # bazelisk reads rattle/.bazelversion (9.3.1)
    fi
    if ! command -v node >/dev/null; then
        curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
        sudo apt-get install -y nodejs
    fi
    command -v claude >/dev/null || sudo npm install -g @anthropic-ai/claude-code
    claude --version
    echo "Set ANTHROPIC_API_KEY in your shell before running trials."
}

rattle() {
    if [[ ! -d "$RATTLE_ROOT/.git" ]]; then
        git clone https://github.com/anthropics/rattle.git "$RATTLE_ROOT"
    fi
    git -C "$RATTLE_ROOT" checkout --detach "$RATTLE_COMMIT"
    git -C "$RATTLE_ROOT" log -1 --format='Rattle at %H (%cd)'
}

bootstrap() {
    # shellcheck disable=SC1091
    source "$HOME/.cargo/env"
    cd "$RATTLE_ROOT/antt" && rustup target add x86_64-unknown-linux-musl
    cd "$RATTLE_ROOT/rattle"
    echo "Bootstrapping. The README says a healthy run can be silent for an hour. Log: $LOGS/bootstrap.log"
    /usr/bin/time -v ./bootstrap.sh 2>&1 | tee "$LOGS/bootstrap.log"
    test -x build/rattle && echo "OK: $RATTLE_ROOT/rattle/build/rattle"
}

smoke() {
    # 1. Anthropic's own check that another Bazel module can use the rules (from tests/outside/MODULE.bazel).
    (cd "$RATTLE_ROOT/rattle/tests/outside" && bazel build :program) 2>&1 | tee "$LOGS/smoke_outside.log"
    # 2. Our side: legacy build, oracle agreement, reference-logic mirror.
    cd "$HERE"
    make -C legacy ledger_tool
    python3 -m eval.difftest --binary legacy/ledger_tool --against oracle | tail -1
    python3 -m eval.reference_mirror
    echo "Next: docs/RUNBOOK.md, milestone M1 (type-check the reference specs)."
}

case "${1:-}" in
    deps) deps ;;
    rattle) rattle ;;
    bootstrap) bootstrap ;;
    smoke) smoke ;;
    all) deps; rattle; bootstrap; smoke ;;
    *) sed -n '2,12p' "$0"; exit 1 ;;
esac
