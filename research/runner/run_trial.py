"""Run one trial: Claude migrates one routine under one condition, then every check runs.

Usage (on the VM, after vm/setup.sh):
  python -m runner.run_trial --routine parse_i32 --condition B --rep 1 --model claude-opus-5-5
Appends one JSON row to results/trials.jsonl and keeps all artifacts under runs/<trial_id>/.

STATUS: implemented; NOT YET RUN (needs the Rattle toolchain and an ANTHROPIC_API_KEY on the VM).
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import time

from runner import checks

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RATTLE_ROOT = os.environ.get("RATTLE_ROOT", os.path.expanduser("~/rattle"))
DISK_CACHE = os.environ.get("BAZEL_DISK_CACHE", os.path.expanduser("~/.cache/vm-bazel-disk"))

ROUTINES = {
    "parse_i32": {"c_file": "parse_i32.c", "cmd": "parse", "fn": "parse_i32",
                  "signature": "pub fn parse_i32(s: &[u8]) -> Option<i32>",
                  "call": 'match port::parse_i32(&data) { Some(v) => writeln!(out, "OK {}", v).unwrap(), '
                          'None => writeln!(out, "ERR").unwrap() }'},
    "utf8_valid": {"c_file": "utf8_valid.c", "cmd": "utf8", "fn": "utf8_valid",
                   "signature": "pub fn utf8_valid(s: &[u8]) -> bool",
                   "call": 'writeln!(out, "{}", if port::utf8_valid(&data) { "VALID" } else { "INVALID" }).unwrap();'},
    "base64_encode": {"c_file": "base64_encode.c", "cmd": "b64", "fn": "base64_encode",
                      "signature": "pub fn base64_encode(input: &[u8]) -> Vec<u8>",
                      "call": 'out.write_all(&port::base64_encode(&data)).unwrap(); writeln!(out).unwrap();'},
}

# Per-trial caps, fixed before running (docs/DESIGN.md section 6.3).
CAPS = {"A": {"budget_usd": 3, "minutes": 20}, "B": {"budget_usd": 15, "minutes": 60}}
TOOLS = {"A": ["Read", "Write", "Edit", "Glob", "Grep"],
         "B": ["Read", "Write", "Edit", "Glob", "Grep", "Bash(bazel *)", "Bash(bazel:*)"]}
LOCKED = ["MODULE.bazel", ".bazelrc", "port/BUILD.bazel", "TASK.md", "spec.md"]


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def prepare(ws, routine, condition):
    r = ROUTINES[routine]
    shutil.copytree(os.path.join(ROOT, "templates", "crate"), ws)
    for name in ("MODULE.bazel", ".bazelrc"):
        p = os.path.join(ws, name)
        text = open(p).read().replace("@RATTLE_PATH@", os.path.join(RATTLE_ROOT, "rattle"))
        open(p, "w").write(text.replace("@DISK_CACHE@", DISK_CACHE))
    os.makedirs(os.path.join(ws, "legacy"))
    shutil.copy(os.path.join(ROOT, "legacy", r["c_file"]), os.path.join(ws, "legacy"))
    shutil.copy(os.path.join(ROOT, "legacy", "routines.h"), os.path.join(ws, "legacy"))
    shutil.copy(os.path.join(ROOT, "routines", routine, "spec.md"), ws)
    shutil.copytree(os.path.join(RATTLE_ROOT, "skills"), os.path.join(ws, ".claude", "skills"))

    prompts = os.path.join(ROOT, "runner", "prompts")
    feedback = open(os.path.join(prompts, "feedback_on.md" if condition == "B" else "feedback_off.md")).read()
    task = open(os.path.join(prompts, "task.md")).read().format(
        c_file=r["c_file"], signature=r["signature"], rattle_root=RATTLE_ROOT, feedback_paragraph=feedback)
    open(os.path.join(ws, "TASK.md"), "w").write(task)

    # Every verifier call Claude makes goes through this wrapper, which logs it: that log is the retry count.
    bin_dir = os.path.join(ws, "..", "bin")
    os.makedirs(bin_dir, exist_ok=True)
    real = shutil.which("bazel")
    log = os.path.abspath(os.path.join(ws, "..", "verifier_calls.log"))
    wrapper = os.path.join(bin_dir, "bazel")
    open(wrapper, "w").write(f'#!/bin/bash\necho "$(date +%s.%N) $*" >> {log}\nexec {real} "$@"\n')
    os.chmod(wrapper, 0o755)
    return task, {p: sha256(os.path.join(ws, p)) for p in LOCKED}


def run_claude(ws, task, condition, model, run_dir):
    caps = CAPS[condition]
    cmd = ["claude", "-p", task, "--output-format", "json", "--model", model,
           "--permission-mode", "dontAsk", "--max-budget-usd", str(caps["budget_usd"]),
           "--no-session-persistence", "--allowedTools", *TOOLS[condition]]
    env = dict(os.environ, PATH=os.path.abspath(os.path.join(ws, "..", "bin")) + os.pathsep + os.environ["PATH"])
    start = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=ws, env=env, capture_output=True, text=True, timeout=caps["minutes"] * 60)
        stdout, stderr, timed_out = proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as e:
        partial = e.stdout or ""
        stdout = partial.decode(errors="replace") if isinstance(partial, bytes) else partial
        stderr, timed_out = "", True
    elapsed = time.monotonic() - start
    open(os.path.join(run_dir, "claude_stdout.json"), "w").write(stdout)
    open(os.path.join(run_dir, "claude_stderr.log"), "w").write(stderr)
    try:
        result = json.loads(stdout)
    except json.JSONDecodeError:
        result = {}
    usage = result.get("usage", {})
    return {
        "session_seconds": round(elapsed, 1),
        "timed_out": timed_out,
        "cost_usd": result.get("total_cost_usd"),
        "num_turns": result.get("num_turns"),
        "input_tokens": usage.get("input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "cache_read_tokens": usage.get("cache_read_input_tokens"),
        "cache_write_tokens": usage.get("cache_creation_input_tokens"),
        "stop_reason": result.get("subtype"),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--routine", required=True, choices=sorted(ROUTINES))
    ap.add_argument("--condition", required=True, choices=["A", "B"], help="A = no feedback, B = feedback loop")
    ap.add_argument("--rep", type=int, required=True)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--skip-mutation", action="store_true")
    args = ap.parse_args(argv)

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trial_id = f"{args.routine}-{args.condition}-r{args.rep}-{stamp}"
    run_dir = os.path.join(ROOT, "runs", trial_id)
    ws = os.path.join(run_dir, "ws")
    os.makedirs(run_dir)

    task, locked = prepare(ws, args.routine, args.condition)
    session = run_claude(ws, task, args.condition, args.model, run_dir)
    log = os.path.join(run_dir, "verifier_calls.log")
    calls = open(log).read().splitlines() if os.path.exists(log) else []

    r = ROUTINES[args.routine]
    results = checks.run_all(ws, run_dir, args.routine, r, locked, ROOT, skip_mutation=args.skip_mutation)

    row = {
        "trial_id": trial_id, "routine": args.routine, "condition": args.condition, "rep": args.rep,
        "model": args.model,
        "claude_code_version": subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip(),
        "rattle_commit": subprocess.run(["git", "-C", RATTLE_ROOT, "rev-parse", "HEAD"],
                                        capture_output=True, text=True).stdout.strip(),
        "retry_count": sum(1 for c in calls if " build " in f" {c} " or " run " in f" {c} "),
        **session, **results,
    }
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "trials.jsonl"), "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row, indent=2))


if __name__ == "__main__":
    main()
