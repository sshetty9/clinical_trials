-- Run this once in the Supabase dashboard → SQL Editor.
-- Stores your internal metadata per trial; the app reads it by NCT ID.

create table if not exists public.trials (
  nct_id text primary key check (nct_id ~ '^NCT[0-9]{8}$'),
  therapeutic_area text,
  indication text,
  created_at timestamptz not null default now()
);

-- Row Level Security: only signed-in users (Supabase Auth) can read; nobody can write via the API.
-- No insert/update/delete policies → add data from the Supabase dashboard.
alter table public.trials enable row level security;

drop policy if exists "read trials" on public.trials;
drop policy if exists "read trials (signed-in users)" on public.trials;
create policy "read trials (signed-in users)" on public.trials
  for select to authenticated using (true);

-- Sample row for testing (safe to re-run).
insert into public.trials (nct_id, therapeutic_area, indication)
values ('NCT04368728', 'Infectious Disease', 'COVID-19')
on conflict (nct_id) do nothing;
