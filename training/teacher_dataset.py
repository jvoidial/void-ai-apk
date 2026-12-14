#!/usr/bin/env python3
"""Build reviewed SFT data from an open-weight teacher and weightless labels.

The teacher is called through an OpenAI-compatible endpoint. Each accepted
example carries:
- the teacher prompt and reply,
- provenance for the teacher model and licence,
- a weightless replay label (broadcast/focus/boundary), and
- the non-sentience disclosure.

This script never downloads teacher weights. It writes data only after the
caller attests that the teacher weights are open, the output use has been
reviewed, and the prompts are owned or consented.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import weightless  # noqa: E402


def _load_build_dataset():
    spec = importlib.util.spec_from_file_location(
        "voidai_build_dataset", Path(__file__).with_name("build_dataset.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD = _load_build_dataset()


def chat_url(base_url):
    base = str(base_url or "").strip().rstrip("/")
    if not base:
        raise ValueError("base URL is required")
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1"):
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


def load_prompts(path):
    prompts = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError("line %d: %s" % (line_no, exc)) from exc
            if isinstance(row, str):
                text = row
                meta = {}
            elif isinstance(row, dict):
                text = row.get("text") or row.get("prompt") or ""
                meta = row
                if not text:
                    messages = row.get("messages") or []
                    for item in reversed(messages):
                        if isinstance(item, dict) and item.get("role") == "user":
                            text = item.get("content") or ""
                            break
            else:
                continue
            text = BUILD.scrub(text).strip()
            if not text:
                continue
            prompts.append({
                "id": str(meta.get("id") or "prompt-%04d" % len(prompts)),
                "text": text[:8000],
                "mode": str(meta.get("mode") or "fast"),
                "goal": str(meta.get("goal") or "")[:200],
                "facet": str(meta.get("facet") or "")[:80],
            })
    return prompts


def post_chat(url, model, system, prompt, api_key="", max_tokens=2048,
              temperature=0.7, timeout=120):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    if api_key:
        request.add_header("Authorization", "Bearer " + api_key)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError("teacher HTTP %s: %s" % (exc.code, detail)) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("teacher connection failed: %s" % exc.reason) from exc

    choices = data.get("choices") if isinstance(data, dict) else None
    if not choices:
        raise RuntimeError("teacher response has no choices")
    message = choices[0].get("message") if isinstance(choices[0], dict) else None
    content = message.get("content") if isinstance(message, dict) else ""
    if isinstance(content, list):
        content = "".join(
            str(part.get("text") or "") for part in content if isinstance(part, dict)
        )
    if not content:
        raise RuntimeError("teacher response has no message content")
    return str(content).strip()


def weightless_label(prompt, reply):
    snapshot = weightless.replay({
        "id": prompt["id"],
        "text": prompt["text"],
        "mode": prompt["mode"],
        "goal": prompt["goal"],
        "reply": reply,
    })
    broadcast = snapshot.get("broadcast")
    focus_kind = broadcast.get("kind") if isinstance(broadcast, dict) else ""
    meta = snapshot.get("metacognition") if isinstance(snapshot.get("metacognition"), dict) else {}
    return {
        "broadcast": bool(broadcast),
        "focus_kind": focus_kind or "",
        "boundary": "non-sentience",
        "uncertainty": meta.get("uncertainty"),
        "disclosure": weightless.DISCLOSURE,
    }


def generate(
    prompts_path,
    out_dir,
    base_url,
    model,
    api_key="",
    system_prompt_file="astra/system_prompt.txt",
    prompt_source="owned_prompts",
    teacher_license="MIT",
    consent=False,
    attest_open_weight_teacher=False,
    attest_output_review=False,
    max_tokens=2048,
    temperature=0.7,
    timeout=120,
    limit=0,
    val_ratio=0.1,
    test_ratio=0.1,
    seed=7,
):
    if not consent:
        raise ValueError("--consent is required: the prompts must be owned or consented")
    if not attest_open_weight_teacher:
        raise ValueError(
            "--attest-open-weight-teacher is required: confirm the teacher weights are open"
        )
    if not attest_output_review:
        raise ValueError(
            "--attest-output-review is required: confirm the teacher output terms were reviewed"
        )

    prompts_path = Path(prompts_path).expanduser()
    out_dir = Path(out_dir).expanduser()
    system_path = Path(system_prompt_file)
    if not system_path.is_absolute():
        system_path = ROOT / system_path
    if not system_path.is_file():
        raise FileNotFoundError("system prompt does not exist: %s" % system_path)
    system = system_path.read_text(encoding="utf-8").strip()
    prompts = load_prompts(prompts_path)
    if limit:
        prompts = prompts[:limit]
    if not prompts:
        raise ValueError("no usable prompts found")

    url = chat_url(base_url)
    host = urllib.parse.urlparse(url).hostname or ""
    accepted = []
    rejected = []
    seen = set()
    for prompt in prompts:
        try:
            reply = post_chat(
                url, model, system, prompt["text"], api_key=api_key,
                max_tokens=max_tokens, temperature=temperature, timeout=timeout,
            )
        except RuntimeError as exc:
            rejected.append({"id": prompt["id"], "reason": BUILD.scrub(str(exc))})
            continue
        reply = BUILD.scrub(reply).strip()
        if not reply:
            rejected.append({"id": prompt["id"], "reason": "empty reply"})
            continue
        if len(reply) > 12000:
            reply = reply[:12000] + "\n...[trimmed]"
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt["text"]},
            {"role": "assistant", "content": reply},
        ]
        key = BUILD.fingerprint(messages)
        if key in seen:
            rejected.append({"id": prompt["id"], "reason": "duplicate"})
            continue
        seen.add(key)
        provenance = {
            "source": "teacher:%s" % model,
            "license": teacher_license,
            "consent": True,
            "teacher": True,
            "teacher_model": model,
            "teacher_weights_open": True,
            "output_review": True,
            "closed_model_outputs": False,
            "prompt_source": prompt_source,
        }
        example = {
            "messages": messages,
            "provenance": provenance,
            "weightless": weightless_label(prompt, reply),
        }
        if prompt.get("facet"):
            example["facet"] = prompt["facet"]
        accepted.append(example)

    if not accepted:
        raise ValueError("no accepted teacher examples")

    random.Random(seed).shuffle(accepted)
    total = len(accepted)
    test_n = max(1, int(total * test_ratio)) if total >= 10 else 0
    val_n = max(1, int(total * val_ratio)) if total >= 10 else 0
    test = accepted[:test_n]
    val = accepted[test_n:test_n + val_n]
    train = accepted[test_n + val_n:]

    out_dir.mkdir(parents=True, exist_ok=True)
    BUILD.write_jsonl(out_dir / "train.jsonl", train)
    BUILD.write_jsonl(out_dir / "val.jsonl", val)
    BUILD.write_jsonl(out_dir / "test.jsonl", test)

    manifest = {
        "kind": "teacher-dataset",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "teacher": {
            "model": model,
            "host": host,
            "license": teacher_license,
            "weights_open": True,
            "output_review": True,
        },
        "prompts": {
            "path": str(prompts_path),
            "source": prompt_source,
            "count": len(prompts),
        },
        "counts": {
            "accepted": total,
            "rejected": len(rejected),
            "train": len(train),
            "val": len(val),
            "test": len(test),
        },
        "rejected": rejected[:50],
        "weightless": {
            "boundary": "non-sentience",
            "disclosure": weightless.DISCLOSURE,
        },
    }
    manifest_path = out_dir / "teacher-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "out_dir": str(out_dir),
        "manifest": str(manifest_path),
        "counts": manifest["counts"],
        "teacher": manifest["teacher"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompts", help="JSONL prompts with text or messages")
    parser.add_argument("--out-dir", default="training/data/teacher")
    parser.add_argument("--base-url", required=True, help="OpenAI-compatible teacher base URL")
    parser.add_argument("--model", required=True, help="teacher model name")
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY",
                        help="environment variable holding the endpoint key")
    parser.add_argument("--system-prompt-file", default="astra/system_prompt.txt")
    parser.add_argument("--prompt-source", default="owned_prompts")
    parser.add_argument("--teacher-license", default="MIT")
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--val-ratio", type=float, default=0.1)
    parser.add_argument("--test-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--consent", action="store_true",
                        help="required: prompts are owned or consented")
    parser.add_argument("--attest-open-weight-teacher", action="store_true",
                        help="required: teacher weights are open")
    parser.add_argument("--attest-output-review", action="store_true",
                        help="required: teacher output terms were reviewed")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    result = generate(
        args.prompts,
        args.out_dir,
        args.base_url,
        args.model,
        api_key=os.environ.get(args.api_key_env, ""),
        system_prompt_file=args.system_prompt_file,
        prompt_source=args.prompt_source,
        teacher_license=args.teacher_license,
        consent=args.consent,
        attest_open_weight_teacher=args.attest_open_weight_teacher,
        attest_output_review=args.attest_output_review,
        max_tokens=args.max_tokens,
        temperature=args.temperature,
        timeout=args.timeout,
        limit=args.limit,
        val_ratio=args.val_ratio,
        test_ratio=args.test_ratio,
        seed=args.seed,
    )
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(
            "wrote %(train)d train, %(val)d val, %(test)d test to %(out_dir)s"
            % {**result["counts"], "out_dir": result["out_dir"]}
        )
        print("manifest: %s" % result["manifest"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
