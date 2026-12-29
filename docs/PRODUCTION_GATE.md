# Production gate

`scripts/production_check.py` is the one command that answers "is it all still
working together". Every other script builds, publishes, or serves; this one
compares what was built against what was published and what is actually running.

## Run it

    python3 scripts/production_check.py --url http://127.0.0.1:7860
    python3 scripts/production_check.py --url http://127.0.0.1:7860 --full --json

`--full` downloads the release assets and hashes them instead of trusting the
sizes the APIs report.

## What it checks

| Check | Question | Evidence |
| --- | --- | --- |
| `manifest` | does the artifact directory match its own manifest? | file sizes and SHA-256 |
| `mirror` | is the Hugging Face copy the same bytes? | LFS hashes from `?blobs=true` |
| `release` | is the GitHub copy the same bytes? | asset sizes, plus hashes with `--full` |
| `serve` | does the endpoint answer, and with a coherent reply? | `/health` and one real prompt |
| `roofline` | is the measured speed under the bandwidth ceiling? | decode ceiling from `roofline.py` |
| `console` | can the Space console plan the bundle? | `hf_space.py plan` |
| `tests` | do the suites for all of the above pass? | unittest |

`serve` fails on an empty answer and on raw `<|im_start|>` or `[INST]` tokens,
because that is the failure that made the first Space look broken while it was
technically running.

## The last full run

```
manifest  PASS  2 artifacts match the manifest
mirror    PASS  2 artifacts identical on the Hugging Face mirror
release   PASS  2 artifacts match on gguf-0.6b-v1, downloaded and hashed
serve     PASS  health loaded=True, answer 'Hi there! How are you today?', 50.55 tok/s
roofline  PASS  ceiling 192.43 tok/s on laptop-ddr5, 0.39 GB of weights
console   PASS  docker bundle ready for VOIDASI/voidasi-gguf, 10360 bytes
tests     PASS  OK

7 of 7 checks passed          (26.5 s wall clock, 1 GB downloaded)
```

## In CI

The workflow **VOIDASI Production Gate** runs weekly and on demand. It builds
the serving image, starts it, waits for health, runs the gate against it, and
writes the table into the job summary. It fails the job on any failed check, and
dumps the container logs when it does.

## What the gate does not claim

- It does not retrain anything. "Trained" here means the published checkpoint is
  the one the artifacts were built from, proven by revision and hash.
- It does not judge answer quality beyond "not empty, not template echo". Task
  accuracy needs the fixed prompt suite, which is a separate gate.
- It does not test a hosted Space, because hosting needs PRO. The same bundle is
  verified in a container, which is the same image a Space would run.
