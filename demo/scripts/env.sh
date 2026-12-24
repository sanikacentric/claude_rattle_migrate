# Shared settings for the demo scripts. Source it; don't run it.
# In GitHub Codespaces the large disk is /workspaces, so everything big lives there.
if [[ "${CODESPACES:-}" == "true" ]]; then BIG=/workspaces; else BIG="$HOME"; fi
export RATTLE_ROOT="${RATTLE_ROOT:-$BIG/rattle}"          # the cloned anthropics/rattle repository
export RATTLE_DIR="$RATTLE_ROOT/rattle"                   # the Bazel module inside it (has build/rattle)
export DEMO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export T="$DEMO/transcript"                               # every log the demo shows comes from here
export BAZEL_DISK_CACHE="${BAZEL_DISK_CACHE:-$BIG/.cache/rattle-demo-disk}"
mkdir -p "$T"

step() { printf '\n\033[1m== %s ==\033[0m\n' "$*"; }

# Claude Code reaches the verifier only through this wrapper, which logs every call (the "retry count").
make_bazel_wrapper() {
    local log="$1" real
    real="$(command -v bazel)"
    mkdir -p "$DEMO/.bin"
    printf '#!/usr/bin/env bash\necho "$(date -u +%%FT%%TZ) bazel $*" >> %q\nexec %q "$@"\n' "$log" "$real" \
        > "$DEMO/.bin/bazel"
    chmod +x "$DEMO/.bin/bazel"
}

# run_claude <prompt file> <session log copy> <verifier log>
# Starts an INTERACTIVE Claude Code session on your Claude subscription (not `claude -p`, not an API key).
# The task prompt is sent as the first message; you watch, approve anything not pre-allowed, and type /exit
# when Claude says it is done. The session's own transcript is then copied into transcript/.
run_claude() {
    local prompt out log start since
    prompt="$(sed "s#@RATTLE_DIR@#$RATTLE_DIR#g" "$1")"; out="$2"; log="$3"
    if [[ -n "${ANTHROPIC_API_KEY:-}" ]]; then
        echo "STOP: ANTHROPIC_API_KEY is set, so Claude Code would bill the API instead of your subscription."
        echo "Run: unset ANTHROPIC_API_KEY   (and remove it from any Codespaces secret), then re-run."
        exit 1
    fi
    : > "$log"
    make_bazel_wrapper "$log"
    since="$DEMO/.bin/started"; touch "$since"
    start=$(date +%s)
    echo "Starting Claude Code. When Claude reports it is finished, type /exit to return here."
    (cd "$DEMO" && PATH="$DEMO/.bin:$PATH" claude --permission-mode acceptEdits \
        --allowedTools "Bash(bazel *)" "Bash(bazel:*)" -- "$prompt") || true
    echo "session wall clock: $(( $(date +%s) - start )) s; verifier calls: $(wc -l < "$log")" | tee "$out.timing"
    # Claude Code keeps each session as JSONL under ~/.claude/projects/; keep the newest one from this run.
    local newest
    newest=$(find "$HOME/.claude/projects" -name '*.jsonl' -newer "$since" -printf '%T@ %p\n' 2>/dev/null \
             | sort -n | tail -1 | cut -d' ' -f2-)
    [[ -n "$newest" ]] && cp "$newest" "$out" && echo "session transcript saved: $out"
}
