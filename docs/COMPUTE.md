# Compute options

VOIDAI runs on three compute tiers. Most verification does not need a
supercomputer.

## Local CPU

- Runs the full Python test suite, deterministic math/science checks, local
  knowledge retrieval, symbolic layers, and the small GPT/Astra smoke checks.
- No external credentials and no data leaves the machine.
- This is the default tier for `scripts/upgrade_scan.py`, `pytest`, and
  `scripts/fire_test.py` when a Worker URL is reachable.

## GitHub Actions hosted runner

- Runs CI, packaging, release checks, and the weekly upgrade/fire-test scan.
- The standard `ubuntu-latest` runner has no GPU.
- The `Upgrade and fire test` workflow runs weekly and on manual dispatch. It
  reports dependency updates, audits core requirements, runs the test suite,
  snapshots capabilities, and runs the live Worker fire test.

## Self-hosted CUDA runner

`release.yml` already accepts a self-hosted runner label through
`model_runner`, default `gpu`. A full GPT/Astra build is opt-in:

```bash
gh workflow run release.yml \
  -f tag=v1.8.46 \
  -f build_models=true \
  -f model_runner=gpu \
  -f gpt_mode=base \
  -f gpt_data=... \
  -f astra_data=...
```

The runner must provide:

- an NVIDIA GPU with a working driver and CUDA
- Python 3.10+ and `git`
- enough disk for checkpoints and the training corpus
- the `HF_TOKEN` secret if the build uploads to Hugging Face

No runner is provisioned by this repository. The label must match a runner that
the repository owner registers.

## External HPC or cloud GPU

Services such as NSF ACCESS, EuroHPC, Modal, RunPod, Lambda, or a university
Slurm cluster can run larger simulations or training jobs. They are not
configured here because they require an account, allocation, scheduler access,
and a data-export decision. Do not commit provider tokens. Put them in GitHub
Actions secrets or a local environment.

Use HPC only for problems that exceed the local tier:

- large N-body, CFD, climate, plasma, or lattice calculations
- quantum chemistry and materials workflows
- full GPT/Astra training
- large Monte Carlo ensembles with uncertainty quantification

## Verification rule

A result is not "upgraded knowledge" because a large machine produced it. Record
the source or derivation, method, uncertainty, replication, falsifier, and date
before adding it to the knowledge layer.
