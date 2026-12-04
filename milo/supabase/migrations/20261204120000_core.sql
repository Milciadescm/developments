-- Milo core: identities, roles, organizations, verification.
-- Runs on Supabase (auth schema, auth.uid(), anon/authenticated/service_role provided by the platform).

create extension if not exists pgcrypto;

create type public.app_role as enum (
  'agent',          -- agente inmobiliario
  'commercial',     -- inmuebles comerciales
  'business',       -- negocios en venta (seller or broker)
  'bank',
  'lender',         -- prestamista privado verificado
  'buyer',
  'renter',
  'admin'
);

create type public.verification_status as enum ('pending', 'verified', 'rejected', 'expired');
create type public.org_kind as enum ('agency', 'company', 'bank', 'lender', 'developer');
create type public.member_role as enum ('owner', 'admin', 'member');

-- Public profile: safe to show to other users. Contact details live in profile_contacts.
create table public.profiles (
  id          uuid primary key references auth.users (id) on delete cascade,
  full_name   text not null check (length(trim(full_name)) between 2 and 120),
  avatar_url  text,
  country     char(2) not null default 'DO',
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);

-- Private contact details: only the owner (and admins) can read. Other users reach
-- each other through Milo conversations, which keeps every introduction on record.
create table public.profile_contacts (
  user_id     uuid primary key references public.profiles (id) on delete cascade,
  email       text,
  phone       text,
  whatsapp    text,
  national_id text,           -- cédula or passport number
  updated_at  timestamptz not null default now()
);

create table public.organizations (
  id                  uuid primary key default gen_random_uuid(),
  name                text not null,
  kind                public.org_kind not null,
  rnc                 text unique,     -- Registro Nacional de Contribuyentes
  verification_status public.verification_status not null default 'pending',
  created_by          uuid not null references public.profiles (id),
  created_at          timestamptz not null default now()
);

create table public.org_members (
  org_id   uuid not null references public.organizations (id) on delete cascade,
  user_id  uuid not null references public.profiles (id) on delete cascade,
  role     public.member_role not null default 'member',
  added_at timestamptz not null default now(),
  primary key (org_id, user_id)
);

-- A user can hold several roles (an agent can also be a buyer).
create table public.user_roles (
  user_id             uuid not null references public.profiles (id) on delete cascade,
  role                public.app_role not null,
  org_id              uuid references public.organizations (id) on delete set null,
  verification_status public.verification_status not null default 'pending',
  -- role-specific sign-up answers (zones, budget, agency, sector…)
  details             jsonb not null default '{}'::jsonb,
  created_at          timestamptz not null default now(),
  primary key (user_id, role)
);

create table public.verification_documents (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references public.profiles (id) on delete cascade,
  org_id       uuid references public.organizations (id) on delete cascade,
  doc_type     text not null,      -- cedula, selfie, registro_mercantil, origen_fondos…
  storage_path text not null,      -- path in the private 'verification' storage bucket
  status       public.verification_status not null default 'pending',
  reviewed_by  uuid references public.profiles (id),
  reviewed_at  timestamptz,
  notes        text,
  created_at   timestamptz not null default now()
);

create table public.audit_log (
  id        bigint generated always as identity primary key,
  actor_id  uuid,
  action    text not null,
  entity    text not null,
  entity_id text,
  data      jsonb not null default '{}'::jsonb,
  at        timestamptz not null default now()
);

-- Helpers used by row-level security. SECURITY DEFINER so policies can call them
-- without recursive RLS checks; search_path pinned for safety.
create function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.user_roles where user_id = auth.uid() and role = 'admin');
$$;

create function public.has_role(p_role public.app_role) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.user_roles where user_id = auth.uid() and role = p_role);
$$;

create function public.is_org_member(p_org uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.org_members where org_id = p_org and user_id = auth.uid());
$$;

create function public.touch_updated_at() returns trigger
language plpgsql as $$
begin
  new.updated_at := now();
  return new;
end $$;

create trigger profiles_touch before update on public.profiles
  for each row execute function public.touch_updated_at();

-- Sign-up: called by the app after auth sign-up with the chosen role and the
-- answers from that role's registration form.
create function public.register_role(
  p_full_name text,
  p_role public.app_role,
  p_details jsonb default '{}'::jsonb,
  p_email text default null,
  p_phone text default null
) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then
    raise exception 'not_authenticated';
  end if;
  if p_role = 'admin' then
    raise exception 'role_not_self_assignable';
  end if;

  insert into public.profiles (id, full_name)
  values (auth.uid(), p_full_name)
  on conflict (id) do update set full_name = excluded.full_name;

  insert into public.profile_contacts (user_id, email, phone, whatsapp)
  values (auth.uid(), p_email, p_phone, p_phone)
  on conflict (user_id) do update
    set email = coalesce(excluded.email, profile_contacts.email),
        phone = coalesce(excluded.phone, profile_contacts.phone),
        whatsapp = coalesce(excluded.whatsapp, profile_contacts.whatsapp),
        updated_at = now();

  insert into public.user_roles (user_id, role, details)
  values (auth.uid(), p_role, coalesce(p_details, '{}'::jsonb))
  on conflict (user_id, role) do update set details = excluded.details;

  insert into public.audit_log (actor_id, action, entity, entity_id, data)
  values (auth.uid(), 'register_role', 'user_roles', auth.uid()::text, jsonb_build_object('role', p_role));
end $$;
