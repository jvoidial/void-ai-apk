# Free hosting, no subscription

Four things have to exist for VOIDASI to be reachable: the weights, a page to
talk to, an endpoint that speaks the OpenAI schema, and somewhere that runs the
model. The first three are free. The fourth is where the money is, and this page
says exactly where the line falls.

## What is free, and verified

**The weights live in a GitHub Release.**

<https://github.com/jvoidial/void-ai-apk/releases/tag/gguf-0.6b-v1>

| Asset | Bytes | Host limit |
| --- | ---: | --- |
| `voidasi-gpt-0.6b-Q4_K_M.gguf` | 396,706,304 | 2 GB per asset, free |
| `Q8_0` when attached | 639,448,544 | same |
| `MANIFEST.json`, `SHA256SUMS`, `README.md` | small | same |

A release asset downloads through GitHub's CDN without a token, which is why
the check below returns `206` for a ranged request from an unauthenticated
client:

    curl -s -o /dev/null -w "%{http_code}\n" -L -r 0-99 \
      https://github.com/jvoidial/void-ai-apk/releases/download/gguf-0.6b-v1/voidasi-gpt-0.6b-Q4_K_M.gguf
    206

Publish or update it from a terminal:

    python3 scripts/publish_release.py --dir gguf --tag gguf-0.6b-v1            # plan
    python3 scripts/publish_release.py --dir gguf --tag gguf-0.6b-v1 --execute  # upload

The script refuses a quant the manifest marks rejected, refuses anything over
2 GB, deletes a same-named asset before replacing it, and verifies the size
GitHub reports against the local file.

**The page and the router live in Cloudflare.** `cloudflare-worker/worker.js`
already serves the site and exposes `/v1/chat/completions`. Workers and Pages
have free tiers; the Worker routes to `OWN_MODEL_URL` when it is configured and
to provider keys otherwise.

**The build lives in GitHub Actions.** The **VOIDASI Terminal Notebook** workflow
converts, quantizes, publishes, and uploads the artifact on a free runner.

## What is not free: a server that holds the model

Nothing free will keep 373 MiB of weights in memory and answer in under a
second. The options, honestly ranked:

| Path | Cost | Latency | Runs our weights |
| --- | --- | --- | --- |
| Your own machine or a spare box, `llama-server` | free if you own it | 36-50 tok/s measured on 4 vCPU | yes |
| Hugging Face Docker Space | PRO | fast | yes |
| Cloudflare Workers AI | free daily neurons | fast | no, their models |
| GitHub Actions, `workflow_dispatch` per request | free minutes | minutes, not seconds | yes, in batch |
| Browser WASM, weights from the Release | free | 1-5 tok/s, device dependent | yes, on the visitor's CPU |

So the free stack is: weights on the Release, page and API on Cloudflare, and
either your own `llama-server` behind `OWN_MODEL_URL` or the provider keys the
Worker already supports. The model is genuinely free to download and run; it is
not free to have someone else hold in RAM for you.

## Wiring the Worker to a machine you control

    llama-server -m voidasi-gpt-0.6b-Q4_K_M.gguf -c 8192 --host 0.0.0.0 --port 8080
    npx wrangler secret put OWN_MODEL_URL     # https://your-host:8080 or a tunnel
    npx wrangler secret put OWN_MODEL_NAME    # voidasi-gpt-0.6b

Verify it before pointing traffic at it:

    python3 scripts/hf_space.py verify --url http://127.0.0.1:8080

    /health -> 200 {"ok":true,"loaded":true}
    answer: Say hello! How are you?
    wall clock: 0.31s | 11 tokens | 36.1 tok/s on the server

## Prove it still works

    python3 scripts/production_check.py --url http://127.0.0.1:8080 --full

Seven checks: the artifact against its manifest, the Hugging Face mirror, the
GitHub release, a real prompt against the running server, the roofline, the
Space console, and the test suites. `docs/PRODUCTION_GATE.md` has the table and
the last full run.

## The same checks on the release

    curl -L -O https://github.com/jvoidial/void-ai-apk/releases/download/gguf-0.6b-v1/voidasi-gpt-0.6b-Q4_K_M.gguf
    curl -L -O https://github.com/jvoidial/void-ai-apk/releases/download/gguf-0.6b-v1/SHA256SUMS
    sha256sum -c SHA256SUMS

`SHA256SUMS` is the same hash the Hugging Face repository serves, so either
mirror can be checked against the other.
