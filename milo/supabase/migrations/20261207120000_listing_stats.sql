-- Listing stats, Zillow-style: views, saves, shares and contacts per listing.
-- Anyone browsing records events through track_listing_event (no direct table access);
-- the totals are public, as on Zillow ("312 vistas · 14 guardados"), and the owner sees the daily series.
-- listing_ref is text so it covers listings in the database (uuid) and Milo's showcase listings (slugs).
-- The visitor id is a random per-browser token, not a person: no name, email or IP is stored (Ley 172-13).

create table public.listing_events (
  id          bigint generated always as identity primary key,
  listing_ref text not null check (length(listing_ref) between 1 and 80),
  kind        text not null check (kind in ('view', 'save', 'unsave', 'share', 'contact')),
  visitor     text not null check (visitor ~ '^[A-Za-z0-9_-]{8,64}$'),
  day         date not null default ((now() at time zone 'America/Santo_Domingo')::date),
  created_at  timestamptz not null default now()
);
-- One view, share or contact per visitor per day counts; saves keep every toggle so the latest one wins.
create unique index listing_events_once on public.listing_events (listing_ref, kind, visitor, day)
  where kind in ('view', 'share', 'contact');
create index listing_events_ref_day on public.listing_events (listing_ref, day);
create index listing_events_visitor_day on public.listing_events (visitor, day);
alter table public.listing_events enable row level security;  -- no policies: functions only
revoke all on public.listing_events from anon, authenticated;

create function public.track_listing_event(p_ref text, p_kind text, p_visitor text) returns void
language plpgsql security definer set search_path = public as $$
declare
  v_today date := (now() at time zone 'America/Santo_Domingo')::date;
begin
  if p_kind not in ('view', 'save', 'unsave', 'share', 'contact') then raise exception 'unknown_event'; end if;
  -- a light brake on scripted noise: 500 events per visitor per day is far beyond real browsing
  if (select count(*) from public.listing_events where visitor = p_visitor and day = v_today) >= 500 then return; end if;
  insert into public.listing_events (listing_ref, kind, visitor, day) values (p_ref, p_kind, p_visitor, v_today)
  on conflict do nothing;
end $$;

-- Totals plus the last 14 days of views. Saves = visitors whose latest save toggle is "save".
create function public.listing_stats(p_ref text) returns jsonb
language sql stable security definer set search_path = public as $$
  with e as (select * from public.listing_events where listing_ref = p_ref),
  last_save as (
    select distinct on (visitor) visitor, kind from e where kind in ('save', 'unsave') order by visitor, created_at desc, id desc
  ),
  today as (select (now() at time zone 'America/Santo_Domingo')::date as d),
  days as (select generate_series((select d from today) - 13, (select d from today), interval '1 day')::date as d)
  select jsonb_build_object(
    'views',    (select count(*) from e where kind = 'view'),
    'visitors', (select count(distinct visitor) from e where kind = 'view'),
    'saves',    (select count(*) from last_save where kind = 'save'),
    'shares',   (select count(*) from e where kind = 'share'),
    'contacts', (select count(*) from e where kind = 'contact'),
    'views_7d', (select count(*) from e where kind = 'view' and day > (select d from today) - 7),
    'days',     (select jsonb_agg(jsonb_build_object('day', days.d, 'views',
                   (select count(*) from e where kind = 'view' and e.day = days.d)) order by days.d) from days)
  );
$$;

grant execute on function public.track_listing_event(text, text, text) to anon, authenticated;
grant execute on function public.listing_stats(text) to anon, authenticated;
