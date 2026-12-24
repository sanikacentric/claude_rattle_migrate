# RattleMigrate: getting a Rattle compiler at zero cost

## No shortcut exists (checked 20 Dec 2026)

anthropics/rattle has no Releases, Packages, container image, Dockerfile, devcontainer or CI artifact. The only
supported path is `./bootstrap.sh`. We would not use an unofficial prebuilt compiler anyway: the demo's point is
a proof checked by a compiler built from Anthropic's source.

## Chosen route: GitHub Codespaces on the free personal quota

| Need (Rattle README + public build reports) | 8-core codespace |
|---|---|
| x86-64 Linux with AVX2 | Linux x86-64 (`./vm/setup.sh check` confirms AVX2 before anything else) |
| 32 GiB RAM for the bootstrap | 32 GB |
| 13–30 GB of disk | 64 GB |
| 2.5–5+ hours | Max lifetime 12 h; idle timeout up to 240 min, reset by terminal output (the bootstrap prints a heartbeat) |
| Compute | ≈ 40 of the 120 free core-hours for the build (8 per hour), ≈ 60 for everything |
| Storage | Default image is not counted; only our files (≈ 25–30 GB while building). Deleting the codespace soon keeps it well under 15 GB-month |

Zero-cost safeguards: no payment method on the GitHub account (GitHub then blocks usage at the quota instead of
billing), a $0 Codespaces budget if a payment method exists, a short retention period, and the codespace deleted
after the toolchain is saved.

## Saving the toolchain (never rebuild)

`./vm/setup.sh pack` then `./vm/setup.sh publish` stores the compiler `build/rattle` as a GitHub Release asset of this
repository. Any later codespace runs `./vm/setup.sh deps && ./vm/setup.sh fetch` instead of the bootstrap.

## Claude without API billing

The demo's two Claude steps run as interactive Claude Code sessions signed in with your Claude subscription.
`ANTHROPIC_API_KEY` must not be set; the scripts stop if it is.
