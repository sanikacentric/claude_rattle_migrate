# Cloud VM: requirements, choice and cost

## What Rattle needs (from its README at commit 3237c149)

| Requirement | Source in the Rattle repo |
|---|---|
| x86-64 Linux | top-level README: "only x86-64 Linux with no glibc" (target programs) |
| Bootstrap: 4–6 hours on 12 cores with 32 GiB | `rattle/README.md`, "Building from source" |
| rustup, network, Bash ≥ 4.4, GNU coreutils ≥ 8.31, the `x86-model/` folder | same section |
| Bazel 9.3.1 | `rattle/.bazelversion` (bazelisk fetches it) |
| Proving uses at least 12 threads | `rattle/bazel/rules.bzl`, `threads` attribute doc |
| Full test suite: 32 GiB and 100 GB of disk | `rattle/README.md`, "Testing" (we do not run the full suite) |
| No prebuilt compiler | GitHub releases page is empty; `build/rattle` comes from `./bootstrap.sh` |

## Recommendation

**AWS `m7i.8xlarge`** (32 vCPU / 128 GiB, Intel Sapphire Rapids), Ubuntu 24.04, **200 GB gp3**, in us-east-1 or
us-east-2, **on-demand** (a spot interruption during the multi-hour bootstrap would waste it).

Why not the 16-vCPU `m7i.4xlarge`: 16 vCPUs are 8 physical cores with hyper-threading, below the README's
"12 cores", and proving wants at least 12 threads. It would likely work, more slowly. It is the budget option.

## Estimated cost (on-demand list prices, us-east-1, checked 20 Dec 2026)

| Item | Rate | Estimate |
|---|---|---|
| `m7i.8xlarge` bootstrap | $1.6128 / h | 5–7 h → **≈ $8–11** |
| `m7i.8xlarge` experiment (18 trials + checks + mutation builds) | $1.6128 / h | 12–20 h → **≈ $19–32** |
| 200 GB gp3 | $0.08 / GB-month | ≈ $16 / month while the volume exists; prorated |
| **VM total for the project** | | **≈ $30–50**, if the instance is stopped when idle |
| Budget option `m7i.4xlarge` | $0.8064 / h | slower bootstrap (est. 7–10 h); total similar |

Claude API cost is separate and capped per trial (docs/DESIGN.md §6.3): at most 9 × $15 + 9 × $3 = **$162**
worst case. Expected spend is lower; it is measured, not guessed, and reported per trial.

Hour estimates for the experiment are ours, not measured; replace them with the logged times after the first run.

## Steps

```bash
# 1. Launch: Ubuntu 24.04 x86-64, m7i.8xlarge, 200 GB gp3 root volume, SSH key, your own (personal) account.
# 2. On the VM:
git clone <this repo> rattle-migrate && cd rattle-migrate
./vm/setup.sh deps && ./vm/setup.sh rattle
tmux new -s boot './vm/setup.sh bootstrap'      # detach with Ctrl-b d; takes hours
./vm/setup.sh smoke
# 3. Snapshot the volume once bootstrap succeeds, so you never pay for it twice.
# 4. Stop (not terminate) the instance whenever you are not running trials.
```
