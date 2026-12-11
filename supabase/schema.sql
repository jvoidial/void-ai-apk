-- VOIDAI Supabase schema
-- Apply with: psql "$SUPABASE_DB_URL" -v ON_ERROR_STOP=1 -f supabase/schema.sql
--
-- The Worker uses the anon key and user_id scoping. RLS is intentionally not
-- enabled here because guest rows use user_id = 'guest' and there is no auth
-- session. To harden a production project, set SUPABASE_TOKEN to a service-role
-- key in the Worker and enable RLS with per-user policies before exposing the
-- project to untrusted clients.

create extension if not exists pgcrypto;

create table if not exists public.voidai_reflections (
  id bigint generated always as identity primary key,
  user_id text not null,
  turn text,
  mood text,
  insight text,
  note text,
  kind text,
  content text,
  weight double precision,
  created_at timestamptz not null default now()
);

alter table public.voidai_reflections add column if not exists kind text;
alter table public.voidai_reflections add column if not exists content text;
alter table public.voidai_reflections add column if not exists weight double precision;

create index if not exists voidai_reflections_user_created_idx
  on public.voidai_reflections (user_id, created_at desc);
create index if not exists voidai_reflections_user_kind_idx
  on public.voidai_reflections (user_id, kind);
create index if not exists voidai_reflections_kind_weight_idx
  on public.voidai_reflections (kind, weight desc);

create table if not exists public.voidai_working_memory (
  id bigint generated always as identity primary key,
  user_id text not null,
  key text,
  value text,
  content text,
  importance double precision default 1,
  last_used timestamptz default now(),
  created_at timestamptz not null default now()
);

alter table public.voidai_working_memory add column if not exists key text;
alter table public.voidai_working_memory add column if not exists value text;
alter table public.voidai_working_memory add column if not exists content text;
alter table public.voidai_working_memory add column if not exists importance double precision default 1;
alter table public.voidai_working_memory add column if not exists last_used timestamptz default now();

create index if not exists voidai_working_memory_user_created_idx
  on public.voidai_working_memory (user_id, created_at desc);

create table if not exists public.voidai_self_narrative (
  id bigint generated always as identity primary key,
  user_id text not null,
  narrative text,
  updated_at timestamptz not null default now()
);

create index if not exists voidai_self_narrative_user_updated_idx
  on public.voidai_self_narrative (user_id, updated_at desc);

create table if not exists public.voidai_intent_state (
  id bigint generated always as identity primary key,
  user_id text not null,
  primary_intent text,
  confidence double precision,
  turns_in_intent integer default 1,
  history jsonb,
  updated_at timestamptz not null default now()
);

alter table public.voidai_intent_state add column if not exists history jsonb;

create index if not exists voidai_intent_state_user_updated_idx
  on public.voidai_intent_state (user_id, updated_at desc);

-- Public model registry. Secrets stay in Worker secrets; base_url is public.
create table if not exists public.voidai_models (
  id text primary key,
  name text not null,
  provider text not null default 'openai-compatible',
  base_url text,
  model text,
  enabled boolean not null default true,
  priority integer not null default 100,
  notes text,
  updated_at timestamptz not null default now()
);

create index if not exists voidai_models_enabled_priority_idx
  on public.voidai_models (enabled, priority);

insert into public.voidai_models (id, name, provider, base_url, model, enabled, priority, notes)
values ('voidai-astra', 'VOIDAI Astra', 'openai-compatible', null, 'voidai-astra', true, 10,
        'Set base_url to the public vLLM/Ollama endpoint. Keep OWN_MODEL_KEY in Worker secrets.')
on conflict (id) do update set
  name = excluded.name,
  provider = excluded.provider,
  model = excluded.model,
  enabled = excluded.enabled,
  priority = excluded.priority,
  notes = excluded.notes,
  updated_at = now();

insert into public.voidai_models (id, name, provider, base_url, model, enabled, priority, notes)
values ('voidai-gpt', 'VOIDAI GPT Hosted', 'openai-compatible',
        'https://voidai-gpt.jacoboliverrevellangel.workers.dev', 'voidai-gpt', true, 5,
        'Cloudflare-hosted gpt-oss-20b with the VOIDAI Astra prompt. Metadata only; do not point OWN_MODEL_URL here while that Worker upstreams to void-ai-proxy.')
on conflict (id) do update set
  name = excluded.name,
  provider = excluded.provider,
  base_url = excluded.base_url,
  model = excluded.model,
  enabled = excluded.enabled,
  priority = excluded.priority,
  notes = excluded.notes,
  updated_at = now();

-- Legal acceptance evidence. Clients never read this table. The Worker writes
-- with SUPABASE_SERVICE_ROLE_KEY; RLS stays closed to anon and authenticated.
create table if not exists public.voidai_legal_acceptances (
  id bigint generated always as identity primary key,
  user_id text not null,
  terms_version text not null,
  privacy_version text not null,
  accepted_at timestamptz not null default now(),
  ip text,
  user_agent text,
  source text default 'web',
  created_at timestamptz not null default now()
);

create index if not exists voidai_legal_acceptances_user_idx
  on public.voidai_legal_acceptances (user_id, accepted_at desc);

alter table public.voidai_legal_acceptances enable row level security;
