# Install the phone app and connect it to the cloud

The phone app is already a cloud client. Installing the APK does not require a
local model, a terminal, or a separate server.

## Android

Download the latest release APK and install it:

```text
https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.61/VOID-AI-Odyssey-1.8.61-release.apk
```

Or, with the phone connected over USB and USB debugging enabled:

```bash
adb install -r VOID-AI-Odyssey-1.8.61-release.apk
```

The app contains these endpoints at build time:

- Worker: `https://void-ai-proxy.jacoboliverrevellangel.workers.dev`
- Supabase: `https://wtyksmoqeehmbcqwedkc.supabase.co`

Check both from the phone browser:

```text
https://void-ai-proxy.jacoboliverrevellangel.workers.dev/health
```

A healthy Worker returns `{"status":"ok",...}`. Supabase auth health needs the
publishable key and returns a GoTrue health document.

## iOS

The IPA is unsigned. Install it with AltStore, Sideloadly, or Xcode; iOS does
not install an unsigned IPA by tapping it. The iOS target uses the same Worker
and Supabase project, so there is no second backend to configure.

## Terminal on Android

The release terminal archives are desktop x86_64 builds
(`linux-x86_64`, `macos-x86_64`, `windows-x86_64`). They do not install or run
as an Android app. The phone app is the APK.

If you want the `voidai` command inside Android, use Termux and the pure-Python
wheel:

```bash
pkg update && pkg install python
python -m pip install "voidai @ https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.61/voidai-0.7.15-py3-none-any.whl"
voidai auth login --worker-url https://void-ai-proxy.jacoboliverrevellangel.workers.dev
voidai "hello"
```

That is the terminal client on the phone. It still uses the cloud Worker for
answers; it does not train a model on the phone.

The iOS app cannot run a terminal binary. Use the unsigned IPA, sideloaded.

## What Cloudflare and Supabase actually do

- **Cloudflare Worker** routes chat, vision, image generation, memory, and the
  provider fallback chain. It is the inference gateway.
- **Supabase** stores auth sessions and memory rows. It is not a model host and
  does not run inference.
- **Hugging Face** stores model and dataset artifacts. It is not a free training
  GPU.

None of the three trains an 8B model. They serve and store what was trained
elsewhere.

## Fine-tuned inference on Cloudflare

Workers AI has a beta LoRA feature. It accepts an adapter for a supported base
model and runs fine-tuned inference. It does not train the adapter.

Current limits:

- Supported families: Mistral, Gemma, and Llama.
- Adapter files must be `adapter_config.json` and `adapter_model.safetensors`.
- The adapter must be under 300 MB.
- Rank is limited; the tutorial uses rank 8.
- The base model must not be quantized.
- `adapter_config.json` needs `"model_type"` set to `mistral`, `gemma`, or
  `llama`.

Cloudflare's own tutorial trains the adapter with Hugging Face AutoTrain on an
A100, then uploads it. That training step is not free cloud inference; it is a
GPU session. The Cloudflare beta free period covers hosted LoRA inference, not
training.

## Terminal is optional

The terminal archives remain in the release. They are the control surface for a
laptop or Termux, not a requirement for the phone app. If the terminal builds
should be removed from future releases, that is a release-workflow and manifest
change, not an app setting.
