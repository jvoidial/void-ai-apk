-- Legal acceptance evidence for the hosted VOIDAI service.
-- Apply with: psql "$SUPABASE_DB_URL" -v ON_ERROR_STOP=1 -f supabase/legal_acceptances.sql
-- The Worker writes with SUPABASE_SERVICE_ROLE_KEY. No public read or write policy
-- is created, so anon and authenticated clients cannot read the evidence table.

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

notify pgrst, 'reload schema';
