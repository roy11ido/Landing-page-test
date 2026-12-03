-- Waitlist table for site/index.html. Run once in the Supabase SQL editor.
-- Anonymous visitors can INSERT only; nobody can read rows with the anon key.

create table if not exists public.waitlist (
  id           bigint generated always as identity primary key,
  email        text not null unique check (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$' and length(email) <= 254),
  current_tool text check (length(current_tool) <= 60),
  variant      text check (variant in ('a', 'b')),
  referrer     text check (length(referrer) <= 500),
  utm_source   text check (length(utm_source) <= 100),
  created_at   timestamptz not null default now()
);

alter table public.waitlist enable row level security;

drop policy if exists "anon can join waitlist" on public.waitlist;
create policy "anon can join waitlist"
  on public.waitlist for insert
  to anon
  with check (true);

-- Experiment #2 readout: signups per pricing variant.
-- select variant, count(*) from public.waitlist group by variant;
