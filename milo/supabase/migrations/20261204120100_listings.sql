-- Milo listings: one table for all seven marketplaces, vertical-specific fields in attributes.

create type public.listing_kind as enum (
  'sale',              -- viviendas en venta
  'long_term_rent',
  'short_term_rent',
  'commercial_sale',
  'commercial_rent',
  'business_sale',     -- negocios en venta (data room behind NDA)
  'project'            -- proyectos en plano (developers)
);

create type public.listing_status as enum ('draft', 'active', 'paused', 'under_offer', 'closed', 'archived');
create type public.price_period as enum ('total', 'month', 'night', 'm2_month');

create table public.listings (
  id               uuid primary key default gen_random_uuid(),
  kind             public.listing_kind not null,
  status           public.listing_status not null default 'draft',
  owner_id         uuid references public.profiles (id),          -- property / business owner
  listing_agent_id uuid references public.profiles (id),          -- realtor who listed it, if any
  org_id           uuid references public.organizations (id),     -- agency, company or developer
  created_by       uuid not null references public.profiles (id),
  title            text not null check (length(trim(title)) between 5 and 140),
  description      text not null default '',
  price            numeric(14, 2) not null check (price > 0),
  currency         char(3) not null default 'USD' check (currency in ('USD', 'DOP')),
  price_period     public.price_period not null default 'total',
  bedrooms         smallint check (bedrooms >= 0),
  bathrooms        numeric(3, 1) check (bathrooms >= 0),
  area_m2          numeric(10, 2) check (area_m2 > 0),
  parking          smallint check (parking >= 0),
  sector           text,          -- Piantini, Naco, Bávaro…
  city             text,
  province         text,
  lat              double precision check (lat between -90 and 90),
  lng              double precision check (lng between -180 and 180),
  -- verticals: land_use (commercial), max_guests (short stay), business_sector,
  -- annual_revenue, nda_required (business), delivery_date (project)…
  attributes       jsonb not null default '{}'::jsonb,
  title_verified_at timestamptz,  -- set by Milo after the Registro de Títulos check
  published_at     timestamptz,
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),
  search           tsvector generated always as (
    to_tsvector('spanish'::regconfig,
      coalesce(title, '') || ' ' || coalesce(sector, '') || ' ' || coalesce(city, '') || ' ' || coalesce(description, ''))
  ) stored,
  constraint listing_has_party check (owner_id is not null or listing_agent_id is not null or org_id is not null),
  constraint rent_period check (
    (kind in ('long_term_rent', 'commercial_rent') and price_period in ('month', 'm2_month'))
    or (kind = 'short_term_rent' and price_period = 'night')
    or (kind in ('sale', 'commercial_sale', 'business_sale', 'project') and price_period = 'total')
  )
);

create index listings_active_kind on public.listings (kind, status) where status = 'active';
create index listings_geo on public.listings (lat, lng) where status = 'active';
create index listings_sector on public.listings (lower(sector));
create index listings_search on public.listings using gin (search);

create trigger listings_touch before update on public.listings
  for each row execute function public.touch_updated_at();

create table public.listing_media (
  id           uuid primary key default gen_random_uuid(),
  listing_id   uuid not null references public.listings (id) on delete cascade,
  kind         text not null default 'photo' check (kind in ('photo', 'video', 'plan', 'tour')),
  storage_path text not null,
  position     smallint not null default 0,
  created_at   timestamptz not null default now()
);

-- Business-for-sale data room: documents only visible after the buyer signs the NDA.
create table public.data_room_documents (
  id           uuid primary key default gen_random_uuid(),
  listing_id   uuid not null references public.listings (id) on delete cascade,
  name         text not null,
  section      text not null default 'general',   -- legal, finanzas, operaciones…
  storage_path text not null,
  created_at   timestamptz not null default now()
);

create table public.nda_signatures (
  listing_id uuid not null references public.listings (id) on delete cascade,
  user_id    uuid not null references public.profiles (id) on delete cascade,
  signed_at  timestamptz not null default now(),
  primary key (listing_id, user_id)
);

create table public.favorites (
  user_id    uuid not null references public.profiles (id) on delete cascade,
  listing_id uuid not null references public.listings (id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (user_id, listing_id)
);

create table public.saved_searches (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references public.profiles (id) on delete cascade,
  name          text not null,
  filters       jsonb not null,
  alert_channel text not null default 'whatsapp' check (alert_channel in ('whatsapp', 'email', 'push', 'none')),
  created_at    timestamptz not null default now()
);

-- "Valor Estimado Milo": written by the valuation job, one current row per listing.
create table public.valuations (
  listing_id    uuid primary key references public.listings (id) on delete cascade,
  estimate      numeric(14, 2) not null,
  low           numeric(14, 2) not null,
  high          numeric(14, 2) not null,
  currency      char(3) not null default 'USD',
  model_version text not null,
  computed_at   timestamptz not null default now(),
  check (low <= estimate and estimate <= high)
);

-- Can the current user manage this listing?
create function public.can_manage_listing(p_listing uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from public.listings l
    where l.id = p_listing
      and (l.owner_id = auth.uid() or l.listing_agent_id = auth.uid() or l.created_by = auth.uid()
           or (l.org_id is not null and public.is_org_member(l.org_id)))
  ) or public.is_admin();
$$;

create function public.sign_nda(p_listing uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  if not exists (select 1 from public.listings where id = p_listing and kind = 'business_sale' and status = 'active') then
    raise exception 'listing_not_available';
  end if;
  insert into public.nda_signatures (listing_id, user_id) values (p_listing, auth.uid())
  on conflict do nothing;
end $$;
