# Compute options

VOIDAI runs on three compute tiers. Most verification does not need a
supercomputer.

For the 0.1B-70B budget ladder, current GPU price ranges, free tiers, grants,
and open corpora, see [COMPUTE_AND_CORPUS.md](COMPUTE_AND_CORPUS.md). For the
free 8B QLoRA route and its real limits, see
[FREE_8B_ROUTE.md](FREE_8B_ROUTE.md). Use
`voidai compute plan|estimate|corpora|grants` and
`scripts/fetch_corpus_sample.py` to size a run and pull a bounded,
provenance-tagged sample.

The chosen full-model path is the self-hosted CUDA runner label `gpu`. The
repository does not provision an external HPC cluster, and no HPC allocation is
configured here.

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
- The fire test uses its built-in default Worker URL when the `base_url` input
  is empty. The workflow must not export an empty `VOIDAI_WORKER_URL`, because
  that overrides the default. It also propagates the Python exit code, so a
  failed live test cannot be hidden by `tee`.

## Self-hosted CUDA runner

`release.yml` already accepts a self-hosted runner label through
`model_runner`, default `gpu`. A full GPT/Astra build is opt-in:

```bash
gh workflow run release.yml \
  -f tag=v1.8.55 \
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
