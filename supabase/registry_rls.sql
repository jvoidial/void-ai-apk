-- Read-only access for the Worker's anon key.
-- Apply after supabase/schema.sql when voidai_models has RLS enabled.
-- Writes stay with the service role, dashboard, or SQL editor.

grant usage on schema public to anon, authenticated;
grant select on public.voidai_models to anon, authenticated;

alter table public.voidai_models enable row level security;

drop policy if exists voidai_models_read_enabled on public.voidai_models;

create policy voidai_models_read_enabled
  on public.voidai_models
  for select
  to anon, authenticated
  using (enabled = true);

notify pgrst, 'reload schema';
