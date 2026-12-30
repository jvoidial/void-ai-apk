# Install the phone app and connect it to the cloud

The phone app is already a cloud client. Installing the APK does not require a
local model, a terminal, or a separate server.

## Android

Download the latest release APK and install it:

```text
https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.64/VOID-AI-1.8.64-release.apk
```

Or, with the phone connected over USB and USB debugging enabled:

```bash
adb install -r VOID-AI-1.8.64-release.apk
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

## Terminal editions as APK/IPA

`release.yml` also builds terminal-first editions of both apps. The asset names
changed at 1.8.63, alongside the rename that dropped the Odyssey prefix:

- from 1.8.63: `VOIDASI-TERMINAL.<version>.apk` and `VOIDASI-TERMINAL.<version>.ipa`
- 1.8.62 and earlier: `VOID-AI-Odyssey-<version>-terminal.apk` and
  `VOID-AI-BOT-<version>-terminal.apk`

The Android terminal editions keep the same package ids (`com.voidai.app`,
`com.voidai.bot`) and the same release signing key. The only difference is the
build flag and the `-terminal` version suffix; the app opens directly into the
terminal console. Installing one replaces the normal edition but keeps app data.

`VOIDASI.<version>.apk` is the separate VOIDASI GPT Chat app with package id
`com.voidasi.gpt`. It installs beside VOIDAI and VOIDASI BOT and is built from
`android-app/voidasi-app/`. The terminal CLI, SDK, and LLM CLI are separate
`VOIDAI-Terminal-*` archives.

The iOS editions keep the same bundle ids and are unsigned like the normal IPAs.
Their display names are `VOIDAI TERMINAL` and `VOIDASI LOGIC TERMINAL`. Sideload
them the same way.

The terminal console is still an app console, not an OS shell. It has no root,
no device filesystem, and no shell process.

See [CLOUD_BUILD.md](CLOUD_BUILD.md) for the terminal cloud build console and the GitHub Actions dispatch path.

## Terminal on Android

The release terminal archives are desktop x86_64 builds
(`linux-x86_64`, `macos-x86_64`, `windows-x86_64`). They do not install or run
as an Android app. The phone app is the APK.

If you want the `voidai` command inside Android, use Termux and the pure-Python
wheel:

```bash
pkg update && pkg install python
python -m pip install "voidai @ https://github.com/jvoidial/void-ai-apk/releases/download/v1.8.64/voidai-0.7.16-py3-none-any.whl"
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

## An adapter is not the whole production stack

A LoRA adapter is a small delta file. It does not run by itself. The full stack
is:

| Layer | Artifact | Lives on |
|---|---|---|
| Weights | base model plus adapter, or merged weights | Hugging Face |
| Serving | vLLM, a Hugging Face Space, or a Cloudflare Worker | Cloud GPU or Workers AI |
| Client | APK, IPA, desktop app, terminal, SDK | phone or desktop |
| State | auth sessions and memory rows | Supabase |
| Config | endpoint URL, model id, adapter id, no secrets | app build or a public client JSON |

The 0.6B preview is already a complete bundle: the public
`VOIDASI/voidasi-gpt-0.6b` repository has merged weights, the adapter, the
tokenizer, and the model card. An 8B production bundle needs the same set plus a
trained adapter and a serving endpoint. Uploading only the adapter gives you the
delta, not the full model.

A client adapter is a small, public connection contract. It contains no gate key,
no provider key, and no Supabase service token:

```json
{
  "schema": "voidai.client/1",
  "worker_url": "https://void-ai-proxy.jacoboliverrevellangel.workers.dev",
  "supabase_url": "https://wtyksmoqeehmbcqwedkc.supabase.co",
  "model": "VOIDASI/voidasi-astra-8b",
  "base_model": "Qwen/Qwen3-8B",
  "adapter": "adapter",
  "modes": 11,
  "contains_secrets": false
}
```

The APK and IPA currently embed those endpoint values in their builds. A client
adapter makes the same contract explicit for terminal, SDK, and future app
builds; it does not make the model run by itself.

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
