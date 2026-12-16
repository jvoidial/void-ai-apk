# Supabase sync

This directory holds the schema the Cloudflare Worker expects and the public
model registry for VOIDAI Astra.

## Apply the schema

Use the Supabase Session Pooler connection string (Project Settings -> Database):

```bash
export SUPABASE_DB_URL='postgresql://postgres.<ref>:<password>@<host>:5432/postgres'
./scripts/sync_supabase.sh
```

The script is idempotent. It creates the conversation archive, PHB memory tables,
`voidai_models`, and the write-only `voidai_legal_acceptances` evidence table.
It also verifies that the legal table exists after applying both SQL files.

## Register the Astra endpoint

The registry stores only public metadata. The bearer token stays in the Worker.

```sql
update public.voidai_models
set base_url = 'https://astra.example.com',
    model = 'voidai-astra',
    enabled = true,
    priority = 10
where id = 'voidai-astra';
```

Then set the Worker secret:

```bash
cd cloudflare-worker
npx wrangler secret put OWN_MODEL_KEY   # only if your endpoint requires a token
npx wrangler secret put OWN_MODEL_PRIMARY  # 1 to try Astra first
npx wrangler deploy
```

The Worker reads `voidai_models` with the Supabase anon key and caches it for 60
seconds. If `OWN_MODEL_URL` is also set, the Worker secret wins.

## Verify

```bash
curl -s https://void-ai-proxy.jacoboliverrevellangel.workers.dev/sync/status | jq
```

Expected shape:

```json
{
  "ok": true,
  "cloudflare": { "worker": true },
  "supabase": { "configured": true, "model_registry": 1, "conversation_sync": true },
  "own_model": { "configured": true, "name": "voidai-astra", "source": "supabase_registry" }
}
```

## Security note

The current Worker uses the Supabase anon key and `user_id` scoping. Do not
enable RLS without either adding per-user policies or setting `SUPABASE_TOKEN` to
a service-role key in the Worker. Never put the service-role key in the app, the
registry, or git.
