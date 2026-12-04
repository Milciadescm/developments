-- What the property page needs beyond the listing itself: price history, visit requests
-- ("Agendar visita"), similar and nearby listings, and the monthly cost breakdown.

-- Price history: written automatically whenever a listing is published, changes price or status.
create type public.price_event as enum ('listed', 'price_change', 'under_offer', 'closed', 'withdrawn', 'relisted');

create table public.listing_price_events (
  id          bigint generated always as identity primary key,
  listing_id  uuid not null references public.listings (id) on delete cascade,
  event       public.price_event not null,
  price       numeric(14, 2) not null,
  currency    char(3) not null,
  occurred_at timestamptz not null default now()
);
create index listing_price_events_listing on public.listing_price_events (listing_id, occurred_at desc);

create function public.log_price_event() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  v_event public.price_event;
begin
  if tg_op = 'INSERT' then
    if new.status = 'active' then v_event := 'listed'; end if;
  elsif new.status is distinct from old.status then
    v_event := case new.status
      when 'active'      then case when old.status = 'draft' then 'listed' else 'relisted' end
      when 'under_offer' then 'under_offer'
      when 'closed'      then 'closed'      -- sold or rented
      when 'paused'      then 'withdrawn'
      when 'archived'    then 'withdrawn'
    end::public.price_event;
  elsif new.price is distinct from old.price and new.status in ('active', 'under_offer') then
    v_event := 'price_change';
  end if;
  if v_event is not null then
    insert into public.listing_price_events (listing_id, event, price, currency)
    values (new.id, v_event, new.price, new.currency);
  end if;
  return new;
end $$;
create trigger listings_price_history after insert or update of status, price on public.listings
  for each row execute function public.log_price_event();

-- Visit requests. The buyer proposes up to three slots; the agent (or owner) confirms one.
-- Goes through the same chat and 12-month protection as an inquiry.
create type public.tour_status as enum ('requested', 'confirmed', 'declined', 'cancelled', 'done');

create table public.tour_requests (
  id            uuid primary key default gen_random_uuid(),
  listing_id    uuid not null references public.listings (id) on delete cascade,
  requester_id  uuid not null references public.profiles (id),
  inquiry_id    uuid not null references public.inquiries (id) on delete cascade,
  slots         timestamptz[] not null check (cardinality(slots) between 1 and 3),
  confirmed_at  timestamptz,
  virtual       boolean not null default false,  -- video call for buyers abroad
  status        public.tour_status not null default 'requested',
  created_at    timestamptz not null default now(),
  check (status <> 'confirmed' or confirmed_at is not null)
);
create index tour_requests_listing on public.tour_requests (listing_id, status);

create function public.request_tour(p_listing uuid, p_slots timestamptz[], p_virtual boolean default false,
                                    p_note text default null)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_inquiry uuid;
  v_tour uuid;
  v_lines text;
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  if p_slots is null or cardinality(p_slots) not between 1 and 3 then raise exception 'one_to_three_slots'; end if;
  if exists (select 1 from unnest(p_slots) s where s < now() + interval '1 hour') then
    raise exception 'slot_too_soon';
  end if;

  select string_agg(to_char(s at time zone 'America/Santo_Domingo', 'DD/MM HH24:MI'), ', ' order by s)
    into v_lines from unnest(p_slots) s;

  -- create_inquiry checks the listing is live and the buyer accepted the agreement, and opens the chat
  v_inquiry := public.create_inquiry(p_listing,
    case when p_virtual then 'Visita virtual' else 'Visita' end,
    'Solicitud de visita' || case when p_virtual then ' virtual' else '' end || ': ' || v_lines
      || coalesce(E'\n' || nullif(trim(p_note), ''), ''));

  insert into public.tour_requests (listing_id, requester_id, inquiry_id, slots, virtual)
  values (p_listing, auth.uid(), v_inquiry, p_slots, coalesce(p_virtual, false))
  returning id into v_tour;
  return v_tour;
end $$;

-- The agent, owner or organization member confirms one of the proposed slots (or declines).
create function public.answer_tour(p_tour uuid, p_slot timestamptz default null) returns void
language plpgsql security definer set search_path = public as $$
declare
  v_tour public.tour_requests;
  v_conv uuid;
begin
  select * into v_tour from public.tour_requests where id = p_tour for update;
  if not found or not public.can_manage_listing(v_tour.listing_id) then raise exception 'tour_not_found'; end if;
  if v_tour.status <> 'requested' then raise exception 'tour_already_answered'; end if;
  if p_slot is not null and not (p_slot = any (v_tour.slots)) then raise exception 'slot_not_offered'; end if;

  update public.tour_requests
     set status = case when p_slot is null then 'declined' else 'confirmed' end::public.tour_status,
         confirmed_at = p_slot
   where id = p_tour;

  select conversation_id into v_conv from public.inquiries where id = v_tour.inquiry_id;
  insert into public.messages (conversation_id, sender_id, body)
  values (v_conv, auth.uid(), case when p_slot is null then 'Ninguno de esos horarios está disponible. ¿Proponemos otros?'
                                   else 'Visita confirmada: ' || to_char(p_slot at time zone 'America/Santo_Domingo', 'DD/MM HH24:MI') end);
end $$;

create function public.cancel_tour(p_tour uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  update public.tour_requests set status = 'cancelled'
   where id = p_tour and requester_id = auth.uid() and status in ('requested', 'confirmed');
  if not found then raise exception 'tour_not_found'; end if;
end $$;

-- Similar homes: same kind, nearby (about 5 km), price within 25%, bedrooms within one.
-- Nearby homes: same kind, closest first.
create function public.similar_listings(p_listing uuid, p_limit int default 6)
returns setof public.listings
language sql stable set search_path = public as $$
  select l.* from public.listings l, public.listings b
  where b.id = p_listing and l.id <> b.id and l.kind = b.kind
    and l.status in ('active', 'under_offer')
    and l.price between b.price * 0.75 and b.price * 1.25
    and (b.bedrooms is null or l.bedrooms between b.bedrooms - 1 and b.bedrooms + 1)
    and (b.lat is null or (abs(l.lat - b.lat) < 0.05 and abs(l.lng - b.lng) < 0.05)
         or lower(l.sector) = lower(b.sector))
  order by abs(l.price - b.price)
  limit least(greatest(p_limit, 1), 20);
$$;

create function public.nearby_listings(p_listing uuid, p_limit int default 6)
returns setof public.listings
language sql stable set search_path = public as $$
  select l.* from public.listings l, public.listings b
  where b.id = p_listing and l.id <> b.id and l.kind = b.kind
    and l.status in ('active', 'under_offer') and b.lat is not null and l.lat is not null
  order by (l.lat - b.lat) ^ 2 + ((l.lng - b.lng) * cos(radians(b.lat))) ^ 2
  limit least(greatest(p_limit, 1), 20);
$$;

-- Monthly cost on the page: loan payment, IPI (property tax), maintenance and insurance.
-- IPI is 1% a year on the value above the yearly exemption the DGII publishes; the exemption
-- is a setting so finance can update it each year (the default here is a placeholder).
insert into public.app_settings (key, value) values
  ('ipi_exemption_dop', '9000000'::jsonb),
  ('usd_dop_rate', '63'::jsonb),
  ('insurance_rate_yearly', '0.0015'::jsonb)
on conflict (key) do nothing;

create function public.monthly_cost(p_listing uuid, p_down_pct numeric default 20,
                                    p_annual_rate numeric default 10.5, p_years int default 20)
returns table (principal_interest numeric, ipi numeric, maintenance numeric, insurance numeric, total numeric)
language plpgsql stable set search_path = public as $$
declare
  v_l public.listings;
  v_fx numeric := (select (value #>> '{}')::numeric from public.app_settings where key = 'usd_dop_rate');
  v_exempt numeric := (select (value #>> '{}')::numeric from public.app_settings where key = 'ipi_exemption_dop');
  v_ins numeric := (select (value #>> '{}')::numeric from public.app_settings where key = 'insurance_rate_yearly');
  v_value_dop numeric;
begin
  select * into v_l from public.listings where id = p_listing and price_period = 'total';
  if not found then raise exception 'listing_not_for_sale'; end if;
  if p_down_pct < 0 or p_down_pct >= 100 then raise exception 'invalid_down_payment'; end if;

  v_value_dop := case when v_l.currency = 'USD' then v_l.price * v_fx else v_l.price end;
  principal_interest := public.loan_payment(v_l.price * (1 - p_down_pct / 100), p_annual_rate, p_years * 12);
  ipi := round(greatest(v_value_dop - v_exempt, 0) * 0.01 / 12 / case when v_l.currency = 'USD' then v_fx else 1 end, 2);
  maintenance := coalesce((v_l.attributes ->> 'maintenance_monthly')::numeric, 0);
  insurance := round(v_l.price * v_ins / 12, 2);
  total := principal_interest + ipi + maintenance + insurance;
  return next;
end $$;

-- Access
alter table public.listing_price_events enable row level security;
alter table public.tour_requests enable row level security;

create policy price_events_read on public.listing_price_events for select
  using (exists (select 1 from public.listings l where l.id = listing_id));  -- same visibility as the listing
create policy tours_read on public.tour_requests for select
  using (requester_id = auth.uid() or public.can_manage_listing(listing_id) or public.is_admin());

grant select on public.listing_price_events, public.tour_requests to anon, authenticated;
revoke insert, update, delete on public.listing_price_events, public.tour_requests from anon, authenticated;
grant execute on function public.request_tour(uuid, timestamptz[], boolean, text) to authenticated;
grant execute on function public.answer_tour(uuid, timestamptz) to authenticated;
grant execute on function public.cancel_tour(uuid) to authenticated;
grant execute on function public.similar_listings(uuid, int) to anon, authenticated;
grant execute on function public.nearby_listings(uuid, int) to anon, authenticated;
grant execute on function public.monthly_cost(uuid, numeric, numeric, int) to anon, authenticated;
