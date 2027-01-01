# Analog optical accelerators

Notes on Microsoft's analog optical computer (AOC) and what it does and does not
change about training the VOIDAI own model.

## The paper

Kalinin, K. P., Gladrow, J., Chu, J., Clegg, J. H. et al. **Analog optical
computer for AI inference and combinatorial optimization.** *Nature* **645**,
354-361 (2025). DOI [10.1038/s41586-025-09430-z](https://doi.org/10.1038/s41586-025-09430-z).
Published under CC BY 4.0.

## What the paper claims

- One platform that combines analog electronics with three-dimensional optics
  and targets both AI inference and combinatorial optimization, rather than one
  or the other.
- A **rapid fixed-point search** that lets signals converge inside the analog
  and optical domain instead of being converted to digital and back at every
  step. That is where the efficiency and the noise tolerance come from.
- With that abstraction the AOC runs compute-bound neural models with recursive
  reasoning potential, and an advanced gradient-descent method for optimization.
- Four case studies: image classification, nonlinear regression, medical image
  reconstruction, and financial transaction settlement.
- It is built from scalable, consumer-grade technologies.

The abstract's own framing is qualitative: "a promising path for faster and
sustainable computing". It does not state a specific speedup multiple against a
GPU.

## What social posts add that the paper does not

The version that circulates on social media usually says "100x faster than GPUs
at a fraction of the energy". Treat that as unverified. The abstract makes no
such claim, and any figure that exists in the full text is tied to a specific
case study and baseline, not to language-model training. Speed and energy
numbers from an analog prototype also do not transfer to a workload with
different precision requirements.

## Why this does not change training today

1. **There is no machine to run on.** The AOC is a research prototype. No SDK,
   no hosted endpoint, and no unit for sale have been published.
2. **The demonstrated AI workload is inference, not fine-tuning.** The paper
   reports inference of compute-bound models and gradient-descent optimization.
   LoRA or QLoRA training of a transformer needs backpropagation through every
   layer plus 16-bit weight updates, and no published interface accepts that.
3. **Precision.** The fixed-point abstraction makes convergence robust to analog
   noise. Robust convergence is not the same as reproducible low-precision
   gradients, and training is sensitive to both.
4. **Weights still live in digital memory.** An optical stage accelerates a
   matrix operation in the loop; the optimizer state, the dataset, and the
   checkpoint are still digital.

So the honest statement, and the one `voidai own-model doctor` prints, is that
training runs on CPU or CUDA only, and an AOC is a research path rather than an
available accelerator.

## What would have to be true to use it

- Vendor access to hardware or an API with a documented interface.
- A published numerical contract: precision, noise floor, and repeatability for
  a weight-update loop, not just for convergence of a fixed-point search.
- A licence that permits training and redistribution of the resulting weights.
- A benchmark on a language-model workload with a stated baseline.

Until all four hold, the correct engineering answer is to keep the pipeline on
digital accelerators and keep the inventory honest.

## What the pipeline does instead

`voidai own-model hardware` reports the reachable accelerators, lists research
backends with their citations and access status, and states which backend each
workload would use here:

```bash
voidai own-model hardware
voidai own-model hardware --json
```

| Workload | CPU only | CUDA present |
| --- | --- | --- |
| train | `scripts/train_cpu_lora.py`, Qwen3-0.6B LoRA preview | `training/train_qlora.py`, QLoRA on Qwen3-8B |
| serve | `scripts/serve_hf_model.py` | `vllm serve` |
| optimize | numpy or scipy on CPU | numpy or scipy on CPU |

The registry lives in `python-src/voidai/hardware.py`. Research backends are
declared there and are never returned by `hardware.plan()`, so a status report
cannot imply hardware that is not present.

## Where the fixed-point idea is still useful

The interesting part for this repository is not the speed claim, it is the
abstraction: a compute-bound model that iterates to a fixed point instead of
emitting one pass. That is the same shape as the recursive-reasoning and
verifier loops the own-model path evaluates, and it is why `voidai own-model
eval` scores multi-step prompts rather than single completions. If AOC-class
hardware ever becomes reachable, inference is the first thing to port, not
training.

## Boundaries

- No AOC hardware, emulator, or API is used anywhere in this repository.
- Nothing here asserts a speedup, an energy figure, or a benchmark result for
  the AOC.
- The citation and the abstract summary above are attributed to the authors
  under CC BY 4.0; no figures or text from the paper are redistributed.

## Acoustic computing, and the claim that sound can create models

The claim arrives as "sound can create models". Three different things hide
under it, and only two are real.

**Sound as data is real and ordinary.** Speech models are trained on audio
(Wisper and its descendants), and codecs such as EnCodec and SoundStream turn
sound into discrete tokens a language model can learn from. That is sound
entering the pipeline as a training set, which is what any modality does.

**Waves as arithmetic is real research.** Optical diffractive networks and
mechanical or acoustic metamaterial networks do the multiply-accumulate in the
physics of the wave rather than in transistors, and they are trained by
backpropagation through a simulated forward pass. Microsoft's analog optical
computer above is the best-documented current example. Acoustic versions exist
in the literature at small scale.

**Sound producing weights without a computer is not real.** No arrangement of
speakers and microphones emits a 0.6B parameter checkpoint. What a wave computer
does is execute the same arithmetic faster or cheaper; it still needs a training
loop, a dataset, and an evaluation.

The test is the same one this repository already applies to FPGA claims:
account for bandwidth, energy per operation, and noise, then compare with the
measured ceiling. `scripts/roofline.py` gives that ceiling for any size and any
memory system, so an acoustic accelerator claim can be checked the same way a
board's claim is.

For the pipeline, nothing changes today. If audio ever enters, it enters as a
new facet in `training/build_dataset.py` with a licence and a consent flag, not
as a way to compile a model out of sound.
