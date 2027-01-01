# Terminal notebook

`notebooks/voidasi_production.py` is the Colab notebook turned into a program.
One file, eight cells, no browser, no Google account, no GPU. It runs on a
laptop over SSH, in a container, on a Hugging Face job, or on a GitHub runner.

## Why a program instead of an `.ipynb`

A notebook file needs Jupyter to read it, a kernel to run it, and a person to
click. This one needs `python3`. The cells are functions, the results live in a
state file, and the CLI runs one cell or all of them:

    python3 notebooks/voidasi_production.py --list

    1. env       What this machine is, before installing anything.
    2. deps      Install the Python packages the conversion needs.
    3. engine    Find llama.cpp, or build it once into the state directory.
    4. convert   Merged checkpoint to GGUF, through the repository script.
    5. evaluate  Perplexity of the quant against the BF16 file, when the tools exist.
    6. publish   Push the artifacts and a model card, then verify the remote hashes.
    7. serve     The command that turns the artifact into an OpenAI-compatible endpoint.
    8. report    Write the run summary and print it.

## The three ways to run it

**Terminal, over SSH or on the machine in front of you**

    python3 notebooks/voidasi_production.py --all --bench \
      --model VOIDASI/voidasi-gpt-0.6b --quant Q4_K_M \
      --state .notebook --out gguf

    python3 notebooks/voidasi_production.py --cell serve --start-server

**GitHub Actions, no local machine at all**

The workflow **VOIDASI Terminal Notebook** takes `model`, `quant`, `publish` and
`repo_id`. It first runs the dry run and the notebook's own tests, then builds on
a fresh runner, publishes when asked, and uploads the artifact. Add `HF_TOKEN`
as a repository secret to enable publishing.

**Hugging Face**

A Docker or Gradio Space on free `cpu-basic` now returns `402 Payment Required`
unless the account has PRO; static Spaces stay free. Two options:

- with PRO, `scripts/deploy_hf_space.py` ships `deploy/hf-space-gguf`, which
  serves the published GGUF with llama.cpp on CPU;
- without PRO, run the same bundle anywhere Docker runs:

      docker build -t voidasi-gguf deploy/hf-space-gguf
      docker run -p 7860:7860 voidasi-gguf

  The image serves the chat page at `/` and `POST /v1/chat/completions` on the
  same port, so the Worker can point at it.

## Dry runs

`--dry-run` prints every command and changes nothing, which is what CI uses to
check the plan before spending a runner. It still writes the state file and, in
the publish cell, the model card and checksums, so you can read what would go
out.

## State and resumption

Each cell writes `.notebook/state.json` after it finishes. A later invocation
picks the state up, so a dropped SSH session costs one cell, not the whole run.
`--from` and `--to` bound the range:

    python3 notebooks/voidasi_production.py --from convert --to report

## Guards

- The publish cell refuses a quant that the manifest lists under `rejected`.
  Q2_K on the 0.6B checkpoint measured 1219 perplexity against 93.7 for
  Q4_K_M; it is not shippable and the notebook will not ship it.
- The publish cell verifies every uploaded file by comparing the local SHA-256
  with the LFS hash the Hub reports.
- The card it writes contains only measured numbers: file sizes, hashes,
  perplexity, tokens per second, and the reasons a quant was rejected.

## The Space console

`scripts/hf_space.py` is the same idea for Hugging Face Spaces. One command per
job, no browser, and the SDK comes from the bundle's card so it works for
`docker`, `gradio`, and `static` bundles:

    python3 scripts/hf_space.py plan    --bundle deploy/hf-space-gguf
    python3 scripts/hf_space.py deploy  --bundle deploy/hf-space-gguf \
        --repo-id VOIDASI/voidasi-gguf --wait 900
    python3 scripts/hf_space.py status  --repo-id VOIDASI/voidasi-gguf
    python3 scripts/hf_space.py verify  --repo-id VOIDASI/voidasi-gguf
    python3 scripts/hf_space.py all     --bundle deploy/hf-space-gguf \
        --repo-id VOIDASI/voidasi-gguf --wait 900

`all` builds the artifact with the notebook, deploys, waits for `RUNNING`, then
sends a real prompt and prints the tokens per second. `verify` also accepts
`--url`, which is how you check a container:

    docker run -d -p 7860:7860 voidasi-gguf
    python3 scripts/hf_space.py verify --url http://127.0.0.1:7860

    /health -> 200 {"ok":true,"loaded":true}
    answer: Say hello! How are you?
    wall clock: 0.31s | 11 tokens | 36.1 tok/s on the server

`vars`, `secrets`, `pause`, `restart` and `delete` (which needs `--yes`) cover
the rest of the lifecycle. When Hugging Face answers 402, the console prints the
PRO explanation and the Docker alternative and exits with code 3, so a script
can branch on it instead of parsing a traceback.

## Any size, up to the datacenter

The notebook and the console take `--model`, so they are not tied to the 0.6B
preview. `scripts/roofline.py` answers the other half of the question, whether a
given size can run on given hardware:

    python3 scripts/roofline.py --params 1000 --bits 2 --hardware h100-sxm
    custom-1000B on h100-sxm at 2.00 bits per weight
      weights      250.00 GB
      per token    250.00 GB
      ceiling       11.26 tok/s
      verdict      does not fit in 80.0 GB of memory

    python3 scripts/roofline.py --params 1000 --active 40 --bits 4 \
        --bandwidth 8000 --capacity 1024
    custom-1000B on measured at 4.00 bits per weight
      weights      500.00 GB
      per token     20.00 GB
      ceiling      336.00 tok/s

A trillion dense parameters is 250 GB at two bits and reads all of it for every
token, so it needs a multi-GPU box and still lands near 11 tok/s at H100
bandwidth. A trillion-parameter mixture of experts with 40B active reads 20 GB
per token and is fast, but it still needs 500 GB of memory at four bits. The
pipeline is the same; the hardware is the constraint, and the script states it
in numbers before anything is downloaded.

## Shipping the weights without a subscription

After the convert cell, the artifact directory holds the GGUF, the manifest, the
card and the checksums. GitHub will host them for free as release assets:

    python3 scripts/publish_release.py --dir gguf --tag gguf-0.6b-v1
    python3 scripts/publish_release.py --dir gguf --tag gguf-0.6b-v1 --execute

That is the path when a Hugging Face Space would need PRO. `docs/FREE_HOSTING.md`
has the whole free stack and what it cannot do.

## Tests

`tests/test_voidasi_notebook.py` covers the cell registry and order, the
`--list` output, the dry-run guarantees, the rejected-quant guard, the card
renderer, state round-tripping, and the CLI error paths. Thirteen tests, no
network.
