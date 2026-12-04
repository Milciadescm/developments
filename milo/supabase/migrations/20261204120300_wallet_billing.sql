-- Milo wallet and the daily engine: prepaid balance, products billed by the day,
-- per-lead charges, and an append-only ledger.

create type public.billing_unit as enum ('daily', 'per_lead', 'per_use', 'monthly');
create type public.ledger_type as enum ('topup', 'daily_charge', 'lead_charge', 'usage_charge', 'refund', 'adjustment');
create type public.subscription_status as enum ('active', 'paused', 'cancelled');

create table public.products (
  code        text primary key,
  name        text not null,
  billing     public.billing_unit not null,
  unit_price  numeric(10, 2) not null check (unit_price >= 0),
  currency    char(3) not null default 'USD',
  audience    public.app_role[] not null,       -- roles allowed to buy it
  needs_listing boolean not null default false, -- boosts and data rooms attach to a listing
  needs_zone  boolean not null default false,   -- zone share attaches to a sector
  active      boolean not null default true
);

-- Starting prices from the business plan (planning assumptions, change freely).
insert into public.products (code, name, billing, unit_price, audience, needs_listing, needs_zone) values
  ('agent_pro',        'Agente Pro',                       'daily',    1.50, '{agent,commercial,business}', false, false),
  ('listing_boost',    'Destacado',                        'daily',    1.00, '{agent,commercial,business,buyer,renter}', true, false),
  ('zone_share',       'Zona destacada',                   'daily',    3.00, '{agent,commercial}', false, true),
  ('developer_page',   'Página de proyecto',               'daily',   10.00, '{commercial}', true, false),
  ('data_room',        'Sala de datos',                    'daily',    2.00, '{business}', true, false),
  ('verified_lender',  'Perfil de prestamista verificado', 'daily',    1.00, '{lender}', false, false),
  ('lender_lead',      'Solicitud de préstamo',            'per_lead', 8.00, '{lender}', false, false),
  ('bank_lead',        'Comprador precalificado',          'per_lead',22.00, '{bank}', false, false),
  ('rental_screening', 'Evaluación de inquilino',          'per_use', 10.00, '{renter}', false, false);

-- A wallet belongs to a person or to an organization (banks and lenders pay from the org).
create table public.wallets (
  id            uuid primary key default gen_random_uuid(),
  owner_user_id uuid unique references public.profiles (id) on delete cascade,
  owner_org_id  uuid unique references public.organizations (id) on delete cascade,
  currency      char(3) not null default 'USD',
  balance       numeric(14, 2) not null default 0,
  credit_limit  numeric(14, 2) not null default 0 check (credit_limit >= 0),  -- banks on invoice terms
  created_at    timestamptz not null default now(),
  check ((owner_user_id is null) <> (owner_org_id is null)),
  check (balance >= -credit_limit)
);

create table public.subscriptions (
  id            uuid primary key default gen_random_uuid(),
  wallet_id     uuid not null references public.wallets (id) on delete cascade,
  product_code  text not null references public.products (code),
  listing_id    uuid references public.listings (id) on delete cascade,
  zone          text,
  status        public.subscription_status not null default 'active',
  paused_reason text,
  started_on    date not null default current_date,
  ends_on       date,
  created_by    uuid references public.profiles (id),
  created_at    timestamptz not null default now()
);
create index subscriptions_active on public.subscriptions (status, product_code) where status = 'active';

-- Append-only. Positive amount = money in, negative = charge.
create table public.wallet_ledger (
  id              bigint generated always as identity primary key,
  wallet_id       uuid not null references public.wallets (id) on delete cascade,
  entry_type      public.ledger_type not null,
  amount          numeric(14, 2) not null check (amount <> 0),
  product_code    text references public.products (code),
  subscription_id uuid references public.subscriptions (id) on delete set null,
  billing_date    date,
  reference       text,            -- payment processor id, lead id, booking id…
  balance_after   numeric(14, 2) not null,
  created_at      timestamptz not null default now(),
  check ((entry_type in ('topup', 'refund') and amount > 0)
      or (entry_type in ('daily_charge', 'lead_charge', 'usage_charge') and amount < 0)
      or entry_type = 'adjustment')
);
-- One daily charge per subscription per day, so the billing job can be re-run safely.
create unique index wallet_ledger_daily_once on public.wallet_ledger (subscription_id, billing_date)
  where entry_type = 'daily_charge';
create index wallet_ledger_wallet_time on public.wallet_ledger (wallet_id, created_at desc);

create function public.block_ledger_changes() returns trigger
language plpgsql as $$
begin
  raise exception 'wallet_ledger_is_append_only';
end $$;
create trigger wallet_ledger_no_update before update or delete on public.wallet_ledger
  for each row execute function public.block_ledger_changes();

-- Single place where money moves. Locks the wallet row, checks the limit, writes the ledger.
create function public.post_ledger_entry(
  p_wallet uuid, p_type public.ledger_type, p_amount numeric,
  p_product text default null, p_subscription uuid default null,
  p_billing_date date default null, p_reference text default null
) returns bigint
language plpgsql security definer set search_path = public as $$
declare
  v_wallet public.wallets;
  v_new numeric(14, 2);
  v_id bigint;
begin
  select * into v_wallet from public.wallets where id = p_wallet for update;
  if not found then raise exception 'wallet_not_found'; end if;
  v_new := v_wallet.balance + p_amount;
  if v_new < -v_wallet.credit_limit then raise exception 'insufficient_funds'; end if;

  update public.wallets set balance = v_new where id = p_wallet;
  insert into public.wallet_ledger (wallet_id, entry_type, amount, product_code, subscription_id,
                                    billing_date, reference, balance_after)
  values (p_wallet, p_type, round(p_amount, 2), p_product, p_subscription, p_billing_date, p_reference, v_new)
  returning id into v_id;
  return v_id;
end $$;
revoke all on function public.post_ledger_entry(uuid, public.ledger_type, numeric, text, uuid, date, text) from public;

create function public.ensure_wallet() returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_id uuid;
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  insert into public.wallets (owner_user_id) values (auth.uid())
  on conflict (owner_user_id) do nothing;
  select id into v_id from public.wallets where owner_user_id = auth.uid();
  return v_id;
end $$;

-- Called only by the payment webhook (service role) once the processor confirms the money.
create function public.record_topup(p_wallet uuid, p_amount numeric, p_reference text) returns bigint
language plpgsql security definer set search_path = public as $$
begin
  if p_amount <= 0 then raise exception 'invalid_amount'; end if;
  if exists (select 1 from public.wallet_ledger where reference = p_reference and entry_type = 'topup') then
    return null;  -- webhook retried: already credited
  end if;
  return public.post_ledger_entry(p_wallet, 'topup', p_amount, null, null, null, p_reference);
end $$;
revoke all on function public.record_topup(uuid, numeric, text) from public;

-- Turn on a daily product (Agente Pro, a boost, a zone…). Charges today right away.
create function public.subscribe(p_product text, p_listing uuid default null, p_zone text default null)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_product public.products;
  v_wallet uuid;
  v_sub uuid;
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  select * into v_product from public.products where code = p_product and active;
  if not found or v_product.billing <> 'daily' then raise exception 'product_not_available'; end if;
  if not exists (select 1 from public.user_roles where user_id = auth.uid() and role = any (v_product.audience)) then
    raise exception 'product_not_for_role';
  end if;
  if v_product.needs_listing and (p_listing is null or not public.can_manage_listing(p_listing)) then
    raise exception 'listing_required';
  end if;
  if v_product.needs_zone and coalesce(trim(p_zone), '') = '' then raise exception 'zone_required'; end if;

  v_wallet := public.ensure_wallet();
  insert into public.subscriptions (wallet_id, product_code, listing_id, zone, created_by)
  values (v_wallet, p_product, p_listing, p_zone, auth.uid())
  returning id into v_sub;

  perform public.post_ledger_entry(v_wallet, 'daily_charge', -v_product.unit_price, p_product, v_sub, current_date, null);
  return v_sub;
end $$;

create function public.cancel_subscription(p_subscription uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  update public.subscriptions s set status = 'cancelled', ends_on = current_date
  from public.wallets w
  where s.id = p_subscription and w.id = s.wallet_id and w.owner_user_id = auth.uid();
  if not found then raise exception 'subscription_not_found'; end if;
end $$;

-- The daily run. Charges every active daily subscription once for p_date; pauses the
-- ones whose wallet cannot pay. Safe to run more than once for the same date.
create function public.run_daily_billing(p_date date default current_date)
returns table (charged int, paused int, skipped int)
language plpgsql security definer set search_path = public as $$
declare
  r record;
  v_charged int := 0;
  v_paused int := 0;
  v_skipped int := 0;
begin
  for r in
    select s.id, s.wallet_id, s.product_code, p.unit_price
    from public.subscriptions s
    join public.products p on p.code = s.product_code and p.billing = 'daily'
    where s.status = 'active'
      and s.started_on <= p_date
      and (s.ends_on is null or s.ends_on >= p_date)
    order by s.created_at
  loop
    if exists (select 1 from public.wallet_ledger
               where subscription_id = r.id and billing_date = p_date and entry_type = 'daily_charge') then
      v_skipped := v_skipped + 1;
      continue;
    end if;
    begin
      perform public.post_ledger_entry(r.wallet_id, 'daily_charge', -r.unit_price, r.product_code, r.id, p_date, null);
      v_charged := v_charged + 1;
    exception when others then
      if sqlerrm = 'insufficient_funds' then
        update public.subscriptions set status = 'paused', paused_reason = 'insufficient_funds' where id = r.id;
        v_paused := v_paused + 1;
      else
        raise;
      end if;
    end;
  end loop;
  return query select v_charged, v_paused, v_skipped;
end $$;
revoke all on function public.run_daily_billing(date) from public;

-- After a top-up, resume what was paused for lack of funds.
create function public.resume_paused_subscriptions(p_wallet uuid) returns int
language plpgsql security definer set search_path = public as $$
declare
  v_count int;
begin
  update public.subscriptions set status = 'active', paused_reason = null
  where wallet_id = p_wallet and status = 'paused' and paused_reason = 'insufficient_funds';
  get diagnostics v_count = row_count;
  return v_count;
end $$;
revoke all on function public.resume_paused_subscriptions(uuid) from public;

-- Schedule the run at 00:05 Dominican time (04:05 UTC) when pg_cron is enabled.
do $$
begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    perform cron.schedule('milo-daily-billing', '5 4 * * *', $cron$select public.run_daily_billing(current_date)$cron$);
  end if;
end $$;
