-- Producers and banks join the platform; every request (financing, new farm, other) follows
-- a tracked workflow with a timeline: submitted → pre-approved (Administración) → approved
-- (Administración, or the bank for financing) → disbursed (bank). Denied / changes requested
-- are recorded with a note.

-- Roles -----------------------------------------------------------------------
alter table public.cp_profiles drop constraint cp_profiles_role_check;
alter table public.cp_profiles add constraint cp_profiles_role_check
  check (role in ('inv','coop','prod','bank','admin'));
alter table public.cp_profiles drop constraint cp_profiles_check;
alter table public.cp_profiles add constraint cp_profiles_company_check
  check (role not in ('coop','prod') or company_id is not null);
alter table public.cp_profiles
  add column email      text,
  add column phone      text,
  add column kyc_status text not null default 'pending' check (kyc_status in ('pending','verified','rejected'));
update public.cp_profiles p set email = u.email from auth.users u where u.id = p.id;

create or replace function cp_private.is_bank() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((select role in ('bank','admin') from public.cp_profiles where id = auth.uid()), false)
$$;
revoke all on function cp_private.is_bank() from public, anon;
grant execute on function cp_private.is_bank() to authenticated;

-- Profiles: KYC is set by Administración only.
create or replace function cp_private.guard_profile() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if (new.role is distinct from old.role or new.company_id is distinct from old.company_id
      or new.kyc_status is distinct from old.kyc_status)
     and not cp_private.is_admin() then
    raise exception 'Solo Administración puede cambiar rol, empresa o verificación';
  end if;
  return new;
end $$;
drop policy cp_profiles_read on public.cp_profiles;
create policy cp_profiles_read on public.cp_profiles for select to authenticated using (
  id = (select auth.uid()) or (select cp_private.is_bank())
  or (company_id is not null and company_id = (select cp_private.my_company()))
);
drop policy cp_profiles_insert on public.cp_profiles;
create policy cp_profiles_insert on public.cp_profiles for insert to authenticated
  with check (id = (select auth.uid()) and role = 'inv' and company_id is null and kyc_status = 'pending');

-- Farms have a producer.
alter table public.cp_farms
  add column producer_id uuid references auth.users(id),
  add column description text,
  add column certifications text;
create index on public.cp_farms (producer_id);

-- Banks see the money: certificates, payouts, bank accounts, audit.
create policy cp_certs_bank on public.cp_certificates for select to authenticated using ((select cp_private.is_bank()));
create policy cp_payouts_bank on public.cp_payouts for select to authenticated using ((select cp_private.is_bank()));
drop policy cp_bank_read on public.cp_bank_accounts;
create policy cp_bank_read on public.cp_bank_accounts for select to authenticated
  using (owner = (select auth.uid()) or (select cp_private.is_bank()));
drop policy cp_audit_read on public.cp_audit;
create policy cp_audit_read on public.cp_audit for select to authenticated
  using ((select cp_private.is_bank()) or actor = (select auth.uid()));

-- Producers report their own farms' cycles.
create or replace function cp_private.can_report(p_farm uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.cp_farms f where f.id = p_farm
                 and (cp_private.staff_of(f.company_id) or f.producer_id = auth.uid()))
$$;
revoke all on function cp_private.can_report(uuid) from public, anon;
grant execute on function cp_private.can_report(uuid) to authenticated;

create or replace function public.cp_report_cycle(
  p_farm uuid, p_month date, p_units numeric, p_revenue numeric, p_cost numeric, p_note text default null)
returns public.cp_cycles
language plpgsql security definer set search_path = '' as $$
declare r public.cp_cycles; m date := date_trunc('month', p_month)::date;
begin
  if not cp_private.can_report(p_farm) then raise exception 'Sin permiso'; end if;
  if m > date_trunc('month', now())::date then raise exception 'No se reportan meses futuros'; end if;
  insert into public.cp_cycles(farm_id, month, units, revenue, cost, note, reported_by, status)
  values (p_farm, m, p_units, p_revenue, p_cost, p_note, auth.uid(), 'reported')
  on conflict (farm_id, month) do update
    set units = excluded.units, revenue = excluded.revenue, cost = excluded.cost,
        note = excluded.note, reported_by = excluded.reported_by, status = 'reported',
        verified_by = null, verified_at = null
    where public.cp_cycles.status <> 'verified'
  returning * into r;
  if r.id is null then raise exception 'Ese ciclo ya fue verificado'; end if;
  perform cp_private.audit('report', 'cycle', r.id::text, to_jsonb(r));
  return r;
end $$;

-- The bank (or Administración) confirms incoming transfers and executes payouts.
create or replace function public.cp_confirm_purchase(p_cert uuid)
returns public.cp_certificates
language plpgsql security definer set search_path = '' as $$
declare r public.cp_certificates;
begin
  if not cp_private.is_bank() then raise exception 'Solo el banco o Administración confirman transferencias'; end if;
  update public.cp_certificates
     set status = 'issued', issued_at = now(), purchased_month = date_trunc('month', now())::date
   where id = p_cert and status = 'pending_payment'
  returning * into r;
  if r.id is null then raise exception 'La compra no está pendiente'; end if;
  perform cp_private.audit('purchase_confirm', 'certificate', r.id::text, null);
  return r;
end $$;

create or replace function public.cp_cancel_purchase(p_cert uuid)
returns void
language plpgsql security definer set search_path = '' as $$
begin
  update public.cp_certificates set status = 'cancelled'
   where id = p_cert and status = 'pending_payment'
     and (owner = auth.uid() or cp_private.is_bank());
  if not found then raise exception 'No se puede cancelar'; end if;
  perform cp_private.audit('purchase_cancel', 'certificate', p_cert::text, null);
end $$;

create or replace function public.cp_set_payout_status(p_payout uuid, p_status text)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if not cp_private.is_bank() then raise exception 'Solo el banco o Administración'; end if;
  if p_status not in ('pending','sent','cashed') then raise exception 'Estado no válido'; end if;
  update public.cp_payouts
     set status = p_status, paid_at = case when p_status = 'pending' then null else now() end
   where id = p_payout;
  perform cp_private.audit('payout_' || p_status, 'payout', p_payout::text, null);
end $$;

-- Requests ---------------------------------------------------------------------
create table public.cp_requests (
  id           uuid primary key default gen_random_uuid(),
  kind         text not null check (kind in ('financing','farm','other')),
  requester    uuid not null references auth.users(id),
  company_id   text references public.cp_companies(id),
  farm_id      uuid references public.cp_farms(id) on delete set null,
  title        text not null,
  amount       numeric check (amount is null or amount > 0),
  term_months  integer check (term_months is null or term_months > 0),
  purpose      text,
  details      jsonb not null default '{}',
  status       text not null default 'submitted'
               check (status in ('submitted','pre_approved','approved','denied','changes','disbursed','withdrawn')),
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now(),
  check (kind <> 'financing' or (amount is not null and term_months is not null))
);
create index on public.cp_requests (requester);
create index on public.cp_requests (company_id);
create index on public.cp_requests (farm_id);
create index on public.cp_requests (status);

create table public.cp_request_events (
  id          bigint generated always as identity primary key,
  request_id  uuid not null references public.cp_requests(id) on delete cascade,
  actor       uuid references auth.users(id),
  action      text not null,
  note        text,
  at          timestamptz not null default now()
);
create index on public.cp_request_events (request_id);
create index on public.cp_request_events (actor);

create or replace function cp_private.can_see_request(p_req uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.cp_requests r where r.id = p_req and (
    r.requester = auth.uid() or cp_private.is_admin()
    or (r.company_id is not null and cp_private.staff_of(r.company_id))
    or (cp_private.is_bank() and r.kind = 'financing' and r.status <> 'submitted')))
$$;
revoke all on function cp_private.can_see_request(uuid) from public, anon;
grant execute on function cp_private.can_see_request(uuid) to authenticated;

alter table public.cp_requests enable row level security;
alter table public.cp_request_events enable row level security;
create policy cp_requests_read on public.cp_requests for select to authenticated
  using (cp_private.can_see_request(id));
create policy cp_request_events_read on public.cp_request_events for select to authenticated
  using (cp_private.can_see_request(request_id));

create or replace function public.cp_submit_request(
  p_kind text, p_title text, p_farm uuid default null, p_amount numeric default null,
  p_term integer default null, p_purpose text default null, p_details jsonb default '{}')
returns public.cp_requests
language plpgsql security definer set search_path = '' as $$
declare me public.cp_profiles; r public.cp_requests; co text;
begin
  select * into me from public.cp_profiles where id = auth.uid();
  if me.id is null then raise exception 'Inicia sesión'; end if;
  if p_kind in ('financing','farm') and me.role not in ('prod','coop','admin') then
    raise exception 'Solo productores y cooperativas envían esta solicitud';
  end if;
  co := coalesce((select company_id from public.cp_farms where id = p_farm), me.company_id);
  if p_farm is not null and not cp_private.can_report(p_farm) then raise exception 'Finca no permitida'; end if;
  insert into public.cp_requests(kind, requester, company_id, farm_id, title, amount, term_months, purpose, details)
  values (p_kind, auth.uid(), co, p_farm, p_title, p_amount, p_term, p_purpose, coalesce(p_details, '{}'))
  returning * into r;
  insert into public.cp_request_events(request_id, actor, action, note) values (r.id, auth.uid(), 'submitted', p_purpose);
  perform cp_private.audit('request_submit', 'request', r.id::text, jsonb_build_object('kind', p_kind));
  return r;
end $$;

-- Actions: pre_approve / approve / deny / changes (Administración); approve / deny / disburse on
-- financing after pre-approval (bank); resubmit / withdraw (requester).
create or replace function public.cp_decide_request(p_req uuid, p_action text, p_note text default null)
returns public.cp_requests
language plpgsql security definer set search_path = '' as $$
declare r public.cp_requests; nxt text; admin boolean := cp_private.is_admin();
        bank boolean := (select role = 'bank' from public.cp_profiles where id = auth.uid());
begin
  select * into r from public.cp_requests where id = p_req for update;
  if not found then raise exception 'Solicitud no encontrada'; end if;
  nxt := case
    when p_action = 'withdraw' and r.requester = auth.uid() and r.status in ('submitted','changes','pre_approved') then 'withdrawn'
    when p_action = 'resubmit' and r.requester = auth.uid() and r.status = 'changes' then 'submitted'
    when p_action = 'pre_approve' and admin and r.status = 'submitted' then 'pre_approved'
    when p_action = 'changes' and admin and r.status in ('submitted','pre_approved') then 'changes'
    when p_action = 'deny' and admin and r.status in ('submitted','pre_approved') then 'denied'
    when p_action = 'deny' and bank and r.kind = 'financing' and r.status = 'pre_approved' then 'denied'
    when p_action = 'approve' and r.status = 'pre_approved' and
         ((r.kind = 'financing' and (bank or admin)) or (r.kind <> 'financing' and admin)) then 'approved'
    when p_action = 'disburse' and (bank or admin) and r.kind = 'financing' and r.status = 'approved' then 'disbursed'
    else null end;
  if nxt is null then raise exception 'Acción no permitida en este estado'; end if;
  if p_action in ('deny','changes') and coalesce(trim(p_note), '') = '' then
    raise exception 'Escriba el motivo';
  end if;
  update public.cp_requests set status = nxt, updated_at = now() where id = p_req returning * into r;
  insert into public.cp_request_events(request_id, actor, action, note) values (p_req, auth.uid(), p_action, p_note);
  -- An approved farm registration creates the farm for the producer.
  if nxt = 'approved' and r.kind = 'farm' then
    insert into public.cp_farms(company_id, name, location, product, area_m2, price_m2, yield_m2, unit_price, unit_cost, producer_id, description)
    values (r.company_id, r.title, r.details->>'location', r.details->>'product', (r.details->>'area_m2')::numeric,
            coalesce((r.details->>'price_m2')::numeric, 1), coalesce((r.details->>'yield_m2')::numeric, 0),
            coalesce((r.details->>'unit_price')::numeric, 0), coalesce((r.details->>'unit_cost')::numeric, 0),
            r.requester, r.purpose);
  end if;
  perform cp_private.audit('request_' || p_action, 'request', p_req::text, jsonb_build_object('note', p_note));
  return r;
end $$;

revoke execute on function public.cp_submit_request(text, text, uuid, numeric, integer, text, jsonb),
  public.cp_decide_request(uuid, text, text) from public, anon;
grant execute on function public.cp_submit_request(text, text, uuid, numeric, integer, text, jsonb),
  public.cp_decide_request(uuid, text, text) to authenticated;

-- Crypto rails and demo payments --------------------------------------------------
-- Payout accounts can be a crypto wallet; purchases record the rail used to pay
-- (bank or crypto). The investor marks "ya pagué" with a transaction reference and
-- the bank/Administración confirms. In demo mode no real money moves.
alter table public.cp_bank_accounts drop constraint cp_bank_accounts_kind_check;
alter table public.cp_bank_accounts add constraint cp_bank_accounts_kind_check
  check (kind in ('local','intl','crypto'));
alter table public.cp_bank_accounts drop constraint cp_bank_accounts_check;
alter table public.cp_bank_accounts add column network text
  check (network in ('btc','lightning','usdt_trc20','usdc_polygon','usdc_solana'));
alter table public.cp_bank_accounts add constraint cp_bank_accounts_rail_check
  check ((kind = 'intl' and swift is not null) or kind = 'local' or (kind = 'crypto' and network is not null));
alter table public.cp_bank_accounts drop constraint cp_bank_accounts_currency_check;
alter table public.cp_bank_accounts add constraint cp_bank_accounts_currency_check
  check (currency in ('DOP','USD','CRC','EUR','BTC','USDT','USDC'));

alter table public.cp_payouts drop constraint cp_payouts_method_check;
alter table public.cp_payouts add constraint cp_payouts_method_check check (method in ('local','intl','crypto'));
update public.cp_companies set methods = methods || '{"crypto":true}';
alter table public.cp_companies alter column methods set default '{"local":true,"intl":true,"crypto":true}';

alter table public.cp_certificates drop constraint cp_certificates_status_check;
alter table public.cp_certificates add constraint cp_certificates_status_check
  check (status in ('pending_payment','payment_sent','issued','cancelled'));
alter table public.cp_certificates
  add column pay_rail text not null default 'bank_local'
    check (pay_rail in ('bank_local','bank_intl','btc','lightning','usdt_trc20','usdc_polygon','usdc_solana')),
  add column tx_ref text,
  add column paid_at timestamptz;

drop function public.cp_buy(uuid, numeric);
create function public.cp_buy(p_farm uuid, p_m2 numeric, p_rail text default 'bank_local')
returns public.cp_certificates
language plpgsql security definer set search_path = '' as $$
declare f public.cp_farms; c public.cp_companies; used numeric; r public.cp_certificates;
begin
  if auth.uid() is null then raise exception 'Inicia sesión'; end if;
  select * into f from public.cp_farms where id = p_farm for update;
  if not found then raise exception 'Finca no encontrada'; end if;
  select * into c from public.cp_companies where id = f.company_id;
  if not coalesce((c.mods->>'invest')::boolean, true) then
    raise exception '% no vende certificados en este momento', c.name;
  end if;
  if p_m2 < c.min_m2 then raise exception 'Mínimo % m² por certificado', c.min_m2; end if;
  select coalesce(sum(m2), 0) into used from public.cp_certificates
   where farm_id = p_farm and status <> 'cancelled';
  if used + p_m2 > f.area_m2 then
    raise exception 'Solo quedan % m² disponibles', f.area_m2 - used;
  end if;
  insert into public.cp_certificates(owner, farm_id, m2, price_m2, status, pay_rail)
  values (auth.uid(), p_farm, p_m2, f.price_m2, 'pending_payment', p_rail) returning * into r;
  update public.cp_certificates set reference = 'CP-' || upper(substr(replace(r.id::text, '-', ''), 1, 8))
   where id = r.id returning * into r;
  perform cp_private.audit('purchase_request', 'certificate', r.id::text,
    jsonb_build_object('farm', p_farm, 'm2', p_m2, 'usd', p_m2 * f.price_m2, 'rail', p_rail));
  return r;
end $$;

-- Investor reports the payment (bank reference or transaction hash).
create or replace function public.cp_mark_paid(p_cert uuid, p_tx text)
returns public.cp_certificates
language plpgsql security definer set search_path = '' as $$
declare r public.cp_certificates;
begin
  update public.cp_certificates set status = 'payment_sent', tx_ref = nullif(trim(p_tx), ''), paid_at = now()
   where id = p_cert and owner = auth.uid() and status = 'pending_payment'
  returning * into r;
  if r.id is null then raise exception 'La compra no está esperando pago'; end if;
  perform cp_private.audit('purchase_paid', 'certificate', r.id::text, jsonb_build_object('tx', p_tx));
  return r;
end $$;

create or replace function public.cp_confirm_purchase(p_cert uuid)
returns public.cp_certificates
language plpgsql security definer set search_path = '' as $$
declare r public.cp_certificates;
begin
  if not cp_private.is_bank() then raise exception 'Solo el banco o Administración confirman pagos'; end if;
  update public.cp_certificates
     set status = 'issued', issued_at = now(), purchased_month = date_trunc('month', now())::date
   where id = p_cert and status in ('pending_payment','payment_sent')
  returning * into r;
  if r.id is null then raise exception 'La compra no está pendiente'; end if;
  perform cp_private.audit('purchase_confirm', 'certificate', r.id::text, null);
  return r;
end $$;

create or replace function public.cp_cancel_purchase(p_cert uuid)
returns void
language plpgsql security definer set search_path = '' as $$
begin
  update public.cp_certificates set status = 'cancelled'
   where id = p_cert and status in ('pending_payment','payment_sent')
     and ((owner = auth.uid() and status = 'pending_payment') or cp_private.is_bank());
  if not found then raise exception 'No se puede cancelar'; end if;
  perform cp_private.audit('purchase_cancel', 'certificate', p_cert::text, null);
end $$;

revoke execute on function public.cp_buy(uuid, numeric, text), public.cp_mark_paid(uuid, text) from public, anon;
grant execute on function public.cp_buy(uuid, numeric, text), public.cp_mark_paid(uuid, text) to authenticated;
