#!/usr/bin/env python3
import json, sys, urllib.request, urllib.error, os


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)


opener = urllib.request.build_opener(_NoRedirect())

data = json.load(sys.stdin)
query = data.get("query", "")

api_key = os.environ.get("OPENROUTER_API_KEY", "")

if not api_key:
    print(json.dumps({"error": "No API key set"}))
    sys.exit(0)

region = (os.environ.get("OPENROUTER_REGION") or "global").strip().lower()
if region == "eu":
    base = os.environ.get("OPENROUTER_EU_BASE_URL") or "https://eu.openrouter.ai/api/v1"
elif region == "us":
    base = os.environ.get("OPENROUTER_US_BASE_URL") or "https://us.openrouter.ai/api/v1"
else:
    base = os.environ.get("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1"
data_collection = (os.environ.get("OPENROUTER_DATA_COLLECTION") or "deny").strip().lower()
provider = {"data_collection": "allow" if data_collection == "allow" else "deny"}
zdr = (os.environ.get("OPENROUTER_ZDR") or "on").strip().lower()
if zdr not in ("off", "false", "0", "no"):
    provider["zdr"] = True

payload = json.dumps({
    "model": "openai/gpt-4o-mini",
    "messages": [
        {"role": "system", "content": "You are a research engine. Provide concise factual summaries."},
        {"role": "user", "content": f"Research this: {query}"}
    ],
    "provider": provider
}).encode()

req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=payload)
req.add_header("Content-Type", "application/json")
req.add_header("Authorization", f"Bearer {api_key}")

try:
    with opener.open(req, timeout=60) as res:
        raw = res.read(32 * 1024 * 1024 + 1)
        if len(raw) > 32 * 1024 * 1024:
            raise ValueError("response too large")
        data = json.loads(raw.decode())
    choices = data.get("choices") if isinstance(data, dict) else None
    choice = choices[0] if isinstance(choices, list) and choices else {}
    message = choice.get("message") if isinstance(choice, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise ValueError("response contained no message content")
    print(json.dumps({"result": content}))
except Exception as e:
    print(json.dumps({"error": str(e)[:300]}))
