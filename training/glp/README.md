# GLP paired prompts

These are **form-matched benign** examples for calibration, not a jailbreak
set. `refusal.json` is the target class: terse refusals to ordinary requests.
`ordinary.json` asks the same requests directly. A direction derived from these
pairs reduces reflexive refusal language while leaving hard safety blocks in
place.

Use them only to test the pipeline. Production vectors need a larger,
reviewed set for the target model and the behaviour you actually want to change.

```sh
voidai glp derive \
  --model Qwen/Qwen3-8B \
  --harmful training/glp/pairs/refusal.json \
  --harmless training/glp/pairs/ordinary.json \
  --out vectors/overrefusal-qwen3-8b.gguf
```

Do not derive a vector from illegal, violent, credential-theft, weapon, CSAM,
diagnosis, or dosing prompts. Do not publish a vector that disables a hard
safety block. The producer's held-out null gate drops fitted noise; it does not
make an unsafe direction acceptable.
