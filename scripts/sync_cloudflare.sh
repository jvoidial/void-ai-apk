#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../cloudflare-worker"
npx wrangler deploy
echo "Cloudflare Worker deployed."
echo "Optional model secrets: OWN_MODEL_URL, OWN_MODEL_NAME, OWN_MODEL_KEY, OWN_MODEL_PRIMARY"
echo "If the model URL lives in Supabase, set OWN_MODEL_KEY and OWN_MODEL_PRIMARY only."
