-- Coopropiña schema. Lives beside other apps in a shared project, so every
-- object is prefixed cp_ (tables) or kept in the cp_private schema (helpers).
-- Money is stored in USD; the app converts to RD$ / ₡ for display.

create schema if not exists cp_private;
revoke all on schema cp_private from public, anon;
grant usage on schema cp_private to authenticated;

-- Companies (cooperatives) and their configuration ---------------------------
create table public.cp_companies (
  id          text primary key,
  name        text not null,
  share       numeric(5,4) not null default 0.60 check (share between 0 and 1),
  wht         numeric(5,4) not null default 0.08 check (wht between 0 and 1),
  min_m2      integer not null default 100 check (min_m2 > 0),
  mods        jsonb not null default '{"invest":true,"cycles":true,"projects":true,"permits":true,"members":true}',
  methods     jsonb not null default '{"remitly":true,"cheque":true,"transfer":false}',
  prods       text[] not null default '{pina}',
  created_at  timestamptz not null default now()
);

create table public.cp_products (
  key   text primary key,
  name  text not null,
  unit  text not null,
  emoji text not null default '🌱'
);

-- Users --------------------------------------------------------------------
create table public.cp_profiles (
  id             uuid primary key references auth.users(id) on delete cascade,
  full_name      text,
  role           text not null default 'inv' check (role in ('inv','coop','admin')),
  company_id     text references public.cp_companies(id),
  payout_method  text check (payout_method in ('remitly','cheque','transfer')),
  beneficiary    text,
  currency       text not null default 'DOP' check (currency in ('DOP','USD','CRC')),
  onboarded      boolean not null default false,
  created_at     timestamptz not null default now(),
  check (role <> 'coop' or company_id is not null)
);

-- Production -----------------------------------------------------------------
create table public.cp_farms (
  id          uuid primary key default gen_random_uuid(),
  company_id  text not null references public.cp_companies(id),
  name        text not null,
  location    text,
  product     text not null references public.cp_products(key),
  area_m2     numeric not null check (area_m2 > 0),
  price_m2    numeric not null check (price_m2 > 0),
  yield_m2    numeric not null default 0,
  unit_price  numeric not null default 0,
  unit_cost   numeric not null default 0,
  created_at  timestamptz not null default now()
);
create index on public.cp_farms (company_id);
create index on public.cp_farms (product);

create table public.cp_cycles (
  id           uuid primary key default gen_random_uuid(),
  farm_id      uuid not null references public.cp_farms(id) on delete cascade,
  month        date not null check (extract(day from month) = 1),
  units        numeric not null default 0,
  revenue      numeric not null default 0,
  cost         numeric not null default 0,
  status       text not null default 'reported' check (status in ('reported','verified','returned')),
  note         text,
  reported_by  uuid references auth.users(id),
  verified_by  uuid references auth.users(id),
  verified_at  timestamptz,
  distributed  boolean not null default false,
  created_at   timestamptz not null default now(),
  unique (farm_id, month)
);
create index on public.cp_cycles (status);
create index on public.cp_cycles (reported_by);
create index on public.cp_cycles (verified_by);

-- Investment -----------------------------------------------------------------
create table public.cp_certificates (
  id               uuid primary key default gen_random_uuid(),
  owner            uuid not null references auth.users(id),
  farm_id          uuid not null references public.cp_farms(id),
  m2               numeric not null check (m2 > 0),
  price_m2         numeric not null,
  purchased_month  date not null default date_trunc('month', now())::date,
  created_at       timestamptz not null default now()
);
create index on public.cp_certificates (owner);
create index on public.cp_certificates (farm_id);

create table public.cp_payouts (
  id              uuid primary key default gen_random_uuid(),
  certificate_id  uuid not null references public.cp_certificates(id) on delete cascade,
  cycle_id        uuid not null references public.cp_cycles(id) on delete cascade,
  owner           uuid not null references auth.users(id),
  amount          numeric not null,
  pay_month       date not null,
  method          text not null default 'cheque' check (method in ('remitly','cheque','transfer')),
  status          text not null default 'pending' check (status in ('pending','sent','cashed')),
  paid_at         timestamptz,
  created_at      timestamptz not null default now(),
  unique (certificate_id, cycle_id)
);
create index on public.cp_payouts (owner);
create index on public.cp_payouts (cycle_id);

-- Projects and permits -------------------------------------------------------
create table public.cp_projects (
  id           uuid primary key default gen_random_uuid(),
  company_id   text not null references public.cp_companies(id),
  title        text not null,
  product      text not null references public.cp_products(key),
  area_m2      numeric not null check (area_m2 > 0),
  goal         numeric not null check (goal > 0),
  status       text not null default 'submitted'
               check (status in ('submitted','review','changes','open','funded')),
  permits      jsonb not null default '{"ambiental":false,"suelo":false,"agua":false}',
  summary      text,
  submitted_by uuid references auth.users(id),
  created_at   timestamptz not null default now()
);
create index on public.cp_projects (company_id);
create index on public.cp_projects (product);
create index on public.cp_projects (submitted_by);

create table public.cp_pledges (
  id          uuid primary key default gen_random_uuid(),
  project_id  uuid not null references public.cp_projects(id) on delete cascade,
  owner       uuid not null references auth.users(id),
  amount      numeric not null check (amount > 0),
  created_at  timestamptz not null default now()
);
create index on public.cp_pledges (project_id);
create index on public.cp_pledges (owner);

create table public.cp_permits (
  id          uuid primary key default gen_random_uuid(),
  company_id  text not null references public.cp_companies(id),
  farm_id     uuid references public.cp_farms(id) on delete set null,
  kind        text not null,
  number      text,
  issuer      text,
  expires_on  date,
  created_at  timestamptz not null default now()
);
create index on public.cp_permits (company_id);
create index on public.cp_permits (farm_id);

create table public.cp_audit (
  id         bigint generated always as identity primary key,
  actor      uuid,
  action     text not null,
  entity     text not null,
  entity_id  text,
  data       jsonb,
  at         timestamptz not null default now()
);

create index on public.cp_profiles (company_id);
