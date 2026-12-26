#!/usr/bin/env bash
# RattleMigrate — Rattle toolchain setup. Works in GitHub Codespaces (recommended, free quota) or any Ubuntu x86-64 + AVX2 box.
#
#   ./vm/setup.sh check       machine check only (CPU, AVX2, RAM, disk) - safe to run first
#   ./vm/setup.sh deps        packages, rustup, bazelisk, Claude Code (no API key is ever configured)
#   ./vm/setup.sh rattle      clone anthropics/rattle at the pinned commit
#   ./vm/setup.sh bootstrap   build the compiler (hours); prints a heartbeat so Codespaces sees activity
#   ./vm/setup.sh pack        save build/rattle as rattle-build.tar.zst in this repo folder (git-ignored)
#   ./vm/setup.sh publish     upload that archive as a GitHub Release asset of this repo (needs `gh`)
#   ./vm/setup.sh fetch       download it back from the release and restore build/ (no rebuild needed)
#
# STATUS: written from the Rattle README at the pinned commit and public build reports; NOT YET RUN by us.
set -euo pipefail
RATTLE_COMMIT=3237c1496bb7566637d2bacf51c67d8c984d4e56
RELEASE_TAG=rattle-toolchain-3237c14
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ "${CODESPACES:-}" == "true" ]]; then BIG=/workspaces; else BIG="$HOME"; fi
RATTLE_ROOT="${RATTLE_ROOT:-$BIG/rattle}"
ARCHIVE="$REPO_DIR/rattle-build.tar.zst"
LOGS="$BIG/vm-logs"; mkdir -p "$LOGS"

check() {
    local cores mem disk
    cores=$(nproc); mem=$(( $(awk '/MemTotal/ {print $2}' /proc/meminfo) / 1048576 ))
    disk=$(df -BG --output=avail "$BIG" | tail -1 | tr -dc 0-9)
    echo "machine: $(uname -m), $cores cores, ${mem} GiB RAM, ${disk} GB free on $BIG"
    grep -m1 'model name' /proc/cpuinfo
    [[ $(uname -m) == x86_64 ]] || { echo "STOP: Rattle supports x86-64 Linux only"; exit 1; }
    grep -qw avx2 /proc/cpuinfo || { echo "STOP: this CPU lacks AVX2, which Rattle requires"; exit 1; }
    echo "OK: x86-64 with AVX2"
    (( mem >= 30 )) || echo "WARNING: under 32 GiB; the bootstrap will run fewer jobs at once and take longer"
    (( disk >= 40 )) || echo "WARNING: under 40 GB free; builds used 13-30 GB including Bazel's cache"
    [[ -z "${ANTHROPIC_API_KEY:-}" ]] || echo "WARNING: ANTHROPIC_API_KEY is set; unset it so Claude Code uses your subscription"
}

deps() {
    check
    sudo apt-get update
    sudo apt-get install -y build-essential git curl tmux time pkg-config python3 zstd
    command -v rustup >/dev/null || curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
    if ! command -v bazel >/dev/null || ! bazel --version 2>/dev/null | grep -q bazel; then
        sudo curl -fsSL -o /usr/local/bin/bazel https://github.com/bazelbuild/bazelisk/releases/latest/download/bazelisk-linux-amd64
        sudo chmod +x /usr/local/bin/bazel        # bazelisk fetches the Bazel in rattle/.bazelversion (9.3.1)
    fi
    # Keep Bazel's working files on the large disk (in Codespaces the home disk is small).
    mkdir -p "$BIG/.bazel-root"
    grep -q output_user_root "$HOME/.bazelrc" 2>/dev/null || echo "startup --output_user_root=$BIG/.bazel-root" >> "$HOME/.bazelrc"
    command -v claude >/dev/null || sudo npm install -g @anthropic-ai/claude-code
    claude --version
    echo "Claude Code installed. Sign in later with your Claude subscription (no API key)."
}

rattle() {
    [[ -d "$RATTLE_ROOT/.git" ]] || git clone https://github.com/anthropics/rattle.git "$RATTLE_ROOT"
    git -C "$RATTLE_ROOT" checkout --detach "$RATTLE_COMMIT"
    git -C "$RATTLE_ROOT" log -1 --format='Rattle at %H (%cd)'
}

bootstrap() {
    [[ -f "$HOME/.cargo/env" ]] && source "$HOME/.cargo/env"
    (cd "$RATTLE_ROOT/antt" && rustup show active-toolchain >/dev/null 2>&1 || rustup install)   # pinned nightly
    (cd "$RATTLE_ROOT/antt" && rustup target add x86_64-unknown-linux-musl)
    cd "$RATTLE_ROOT/rattle"
    # Stage 1 runs one job per 4.3 GB available (Rattle's steps.sh), unless JOBS is set.
    echo "Bootstrapping (resumable; re-run to continue). JOBS=${JOBS:-auto}. Heartbeat every 5 minutes."
    ( peak=0 n=0; while sleep 30; do
        used=$(awk '/MemTotal/ {t = $2} /MemAvailable/ {a = $2} END {print int((t - a) / 1024)}' /proc/meminfo)
        (( used > peak )) && peak=$used
        (( ++n % 10 )) || printf '[heartbeat %s] load %s, mem used %s MiB (peak %s MiB), disk free %s\n' "$(date +%T)" \
            "$(cut -d' ' -f1 /proc/loadavg)" "$used" "$peak" "$(df -h --output=avail "$BIG" | tail -1 | tr -d ' ')"
      done ) &
    local hb=$!
    trap 'kill ${hb:-} 2>/dev/null' EXIT
    /usr/bin/time -v bash "$REPO_DIR/vm/bootstrap_resumable.sh" 2>&1 | tee -a "$LOGS/bootstrap.log"
    kill $hb 2>/dev/null || true
    grep -q "Stages 4 and 5 are equal" "$LOGS/bootstrap.log" && echo "OK: self-check passed"
    ls -la build/rattle && sha256sum build/rattle | tee "$LOGS/rattle.sha256"
}

pack() {
    # Rattle's BUILD.bazel reads only build/rattle (and build/checked/*.tar if present); the stage dirs are not needed.
    local files=(build/rattle) size
    [[ -d "$RATTLE_ROOT/rattle/build/checked" ]] && files+=(build/checked)
    tar -C "$RATTLE_ROOT/rattle" -cf - "${files[@]}" | zstd -T0 -10 -f -o "$ARCHIVE"
    sha256sum "$ARCHIVE" | tee "$ARCHIVE.sha256"; ls -lh "$ARCHIVE"
    size=$(stat -c %s "$ARCHIVE")
    (( size < 2147483648 )) || { echo "STOP: archive is $size bytes; GitHub release assets must be under 2 GiB"; exit 1; }
}

publish() {
    gh release view "$RELEASE_TAG" >/dev/null 2>&1 || \
        gh release create "$RELEASE_TAG" --title "Rattle toolchain build (commit 3237c14)" \
            --notes "build/ from ./bootstrap.sh at anthropics/rattle 3237c1496bb7. Restore with: ./vm/setup.sh fetch"
    gh release upload "$RELEASE_TAG" "$ARCHIVE" "$ARCHIVE.sha256" "$LOGS/rattle.sha256" --clobber
    echo "Saved as a release asset of this repository: $RELEASE_TAG"
}

fetch() {
    rattle
    gh release download "$RELEASE_TAG" --pattern 'rattle-build.tar.zst*' --dir "$REPO_DIR" --clobber
    (cd "$REPO_DIR" && sha256sum -c rattle-build.tar.zst.sha256)
    zstd -dc "$ARCHIVE" | tar -C "$RATTLE_ROOT/rattle" -xf -
    ls -la "$RATTLE_ROOT/rattle/build/rattle"
}

case "${1:-}" in
    check) check ;; deps) deps ;; rattle) rattle ;; bootstrap) bootstrap ;;
    pack) pack ;; publish) publish ;; fetch) fetch ;;
    *) sed -n '2,13p' "$0"; exit 1 ;;
esac
