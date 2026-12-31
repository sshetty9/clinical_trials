-- Run this once in the Supabase dashboard → SQL Editor, after schema.sql.
-- Restricts the trials table to signed-in users: the public anon key alone can no longer read it.

drop policy if exists "read trials" on public.trials;
drop policy if exists "read trials (signed-in users)" on public.trials;
create policy "read trials (signed-in users)" on public.trials
  for select to authenticated using (true);
