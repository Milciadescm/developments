-- Wallet top-ups through three processors:
--   azul        Banco Popular's card processor (Payment Page), cards in DOP or USD
--   cardnet     CardNET (Payment Sessions), cards in DOP or USD
--   binance_pay crypto checkout through the company's Binance merchant account (BTC by default)
-- The wallet is always kept in US dollars. A top-up is credited at the dollar amount the user
-- chose, only after the processor confirms it (webhook or server-side verification).

create type public.payment_provider as enum ('azul', 'cardnet', 'binance_pay');
create type public.payment_status as enum ('created', 'pending', 'paid', 'failed', 'expired', 'refunded');

-- Which processors are switched on, their limits and display names. Finance edits these rows.
create table public.payment_methods (
  provider       public.payment_provider primary key,
  label          text not null,
  enabled        boolean not null default false,
  charge_currency text not null,             -- DOP / USD for cards; BTC or USDT for Binance Pay
  min_usd        numeric(10, 2) not null default 10,
  max_usd        numeric(10, 2) not null default 5000,
  fee_note       text
);
insert into public.payment_methods (provider, label, enabled, charge_currency, min_usd, max_usd, fee_note) values
  ('azul',        'Tarjeta (Azul)',            true, 'DOP', 10, 5000,  'Tarjetas Visa y Mastercard locales e internacionales'),
  ('cardnet',     'Tarjeta (CardNET)',         true, 'DOP', 10, 5000,  'Tarjetas Visa, Mastercard y locales'),
  ('binance_pay', 'Cripto (Binance Pay)',      true, 'BTC', 25, 10000, 'Paga desde tu app de Binance; se acredita el monto en dólares');

create table public.payment_intents (
  id              uuid primary key default gen_random_uuid(),
  wallet_id       uuid not null references public.wallets (id) on delete cascade,
  provider        public.payment_provider not null,
  amount_usd      numeric(12, 2) not null check (amount_usd > 0),  -- what the wallet receives
  charge_currency text not null,
  charge_amount   numeric(20, 8),          -- what the processor charges (DOP, BTC…), set at checkout
  fx_rate         numeric(20, 8),          -- charge currency per US$ 1 used for the quote
  status          public.payment_status not null default 'created',
  provider_ref    text,                    -- Azul OrderNumber / CardNET SESSION / Binance prepayId
  checkout_url    text,
  expires_at      timestamptz not null default now() + interval '30 minutes',
  failure_reason  text,
  last_event      jsonb,                   -- last processor payload, for support
  ledger_entry_id bigint references public.wallet_ledger (id),
  created_by      uuid not null references public.profiles (id),
  created_at      timestamptz not null default now(),
  paid_at         timestamptz,
  unique (provider, provider_ref)
);
create index payment_intents_wallet on public.payment_intents (wallet_id, created_at desc);

-- Step 1 (app): the user picks an amount and a method. Returns the intent id; the
-- payments-checkout edge function then asks the processor for the checkout page.
create function public.create_topup_intent(p_amount_usd numeric, p_provider public.payment_provider,
                                           p_org uuid default null)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_method public.payment_methods;
  v_wallet uuid;
  v_id uuid;
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  select * into v_method from public.payment_methods where provider = p_provider and enabled;
  if not found then raise exception 'payment_method_unavailable'; end if;
  if p_amount_usd is null or p_amount_usd < v_method.min_usd or p_amount_usd > v_method.max_usd then
    raise exception 'amount_out_of_range';
  end if;
  if round(p_amount_usd, 2) <> p_amount_usd then raise exception 'amount_out_of_range'; end if;

  if p_org is null then
    v_wallet := public.ensure_wallet();
  else
    if not exists (select 1 from public.org_members where org_id = p_org and user_id = auth.uid()
                   and role in ('owner', 'admin')) then
      raise exception 'not_org_admin';
    end if;
    select id into v_wallet from public.wallets where owner_org_id = p_org;
    if v_wallet is null then raise exception 'wallet_not_found'; end if;
  end if;

  -- anti-abuse: at most 5 open checkouts per user
  if (select count(*) from public.payment_intents
      where created_by = auth.uid() and status in ('created', 'pending') and expires_at > now()) >= 5 then
    raise exception 'too_many_open_payments';
  end if;

  insert into public.payment_intents (wallet_id, provider, amount_usd, charge_currency, created_by)
  values (v_wallet, p_provider, p_amount_usd, v_method.charge_currency, auth.uid())
  returning id into v_id;
  return v_id;
end $$;

-- Step 2 (edge function, service role): record what the processor will charge and where to pay.
create function public.attach_checkout(p_intent uuid, p_provider_ref text, p_checkout_url text,
                                       p_charge_amount numeric, p_fx_rate numeric)
returns void
language plpgsql security definer set search_path = public as $$
begin
  update public.payment_intents
     set provider_ref = p_provider_ref, checkout_url = p_checkout_url, charge_amount = p_charge_amount,
         fx_rate = p_fx_rate, status = 'pending'
   where id = p_intent and status = 'created' and expires_at > now();
  if not found then raise exception 'intent_not_open'; end if;
end $$;

-- Step 3 (webhook / verification, service role). Idempotent: a retried webhook changes nothing.
-- The charged amount must match the quote, otherwise the payment is held for review.
create function public.confirm_payment(p_provider public.payment_provider, p_provider_ref text,
                                       p_paid boolean, p_charged numeric, p_currency text, p_event jsonb)
returns text
language plpgsql security definer set search_path = public as $$
declare
  v_pi public.payment_intents;
  v_entry bigint;
begin
  select * into v_pi from public.payment_intents
   where provider = p_provider and provider_ref = p_provider_ref for update;
  if not found then raise exception 'intent_not_found'; end if;
  if v_pi.status = 'paid' then return 'already_paid'; end if;
  if v_pi.status not in ('created', 'pending', 'expired') then return 'ignored_' || v_pi.status; end if;

  if not p_paid then
    update public.payment_intents set status = 'failed', failure_reason = coalesce(p_event ->> 'reason', 'declined'),
           last_event = p_event where id = v_pi.id;
    return 'failed';
  end if;

  if upper(p_currency) <> upper(v_pi.charge_currency)
     or v_pi.charge_amount is null or abs(p_charged - v_pi.charge_amount) > greatest(v_pi.charge_amount * 0.001, 0.01) then
    update public.payment_intents set status = 'failed', failure_reason = 'amount_mismatch_review', last_event = p_event
     where id = v_pi.id;
    return 'amount_mismatch';
  end if;

  v_entry := public.post_ledger_entry(v_pi.wallet_id, 'topup', v_pi.amount_usd, null, null, null,
                                      p_provider || ':' || p_provider_ref);
  update public.payment_intents set status = 'paid', paid_at = now(), ledger_entry_id = v_entry, last_event = p_event
   where id = v_pi.id;
  perform public.resume_paused_subscriptions(v_pi.wallet_id);
  return 'paid';
end $$;

-- Housekeeping, run by pg_cron every 15 minutes.
create function public.expire_payment_intents() returns int
language plpgsql security definer set search_path = public as $$
declare v int;
begin
  update public.payment_intents set status = 'expired'
   where status in ('created', 'pending') and expires_at < now() - interval '2 hours';
  get diagnostics v = row_count;
  return v;
end $$;

do $$
begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    perform cron.schedule('milo-expire-payments', '*/15 * * * *', $cron$select public.expire_payment_intents()$cron$);
  end if;
end $$;

-- Access
alter table public.payment_methods enable row level security;
alter table public.payment_intents enable row level security;
create policy payment_methods_read on public.payment_methods for select using (enabled or public.is_admin());
create policy payment_intents_read on public.payment_intents for select
  using (created_by = auth.uid()
         or exists (select 1 from public.wallets w where w.id = wallet_id
                    and (w.owner_user_id = auth.uid() or (w.owner_org_id is not null and public.is_org_member(w.owner_org_id))))
         or public.is_admin());

grant select on public.payment_methods, public.payment_intents to anon, authenticated;
revoke insert, update, delete on public.payment_methods, public.payment_intents from anon, authenticated;
grant execute on function public.create_topup_intent(numeric, public.payment_provider, uuid) to authenticated;
revoke execute on function public.attach_checkout(uuid, text, text, numeric, numeric) from public, anon, authenticated;
revoke execute on function public.confirm_payment(public.payment_provider, text, boolean, numeric, text, jsonb) from public, anon, authenticated;
revoke execute on function public.expire_payment_intents() from public, anon, authenticated;
grant execute on function public.attach_checkout(uuid, text, text, numeric, numeric) to service_role;
grant execute on function public.confirm_payment(public.payment_provider, text, boolean, numeric, text, jsonb) to service_role;
grant execute on function public.expire_payment_intents() to service_role;
