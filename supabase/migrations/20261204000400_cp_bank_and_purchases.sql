-- Payouts go to a bank account (local or international) instead of cheque/Remitly,
-- and buying a certificate becomes a tracked process: the investor requests it,
-- transfers the money, Administración confirms the transfer and the certificate is issued.
-- Balances start at zero: only issued certificates count.

-- Bank accounts: one per person, visible to its owner and Administración only.
create table public.cp_bank_accounts (
  owner           uuid primary key references auth.users(id) on delete cascade,
  kind            text not null check (kind in ('local','intl')),
  holder          text not null,
  bank            text not null,
  country         text not null default 'DO',
  account_type    text check (account_type in ('ahorro','corriente')),
  account_number  text not null,
  swift           text,
  currency        text not null default 'DOP' check (currency in ('DOP','USD','CRC','EUR')),
  updated_at      timestamptz not null default now(),
  check (kind = 'local' or swift is not null)
);
alter table public.cp_bank_accounts enable row level security;
create policy cp_bank_read on public.cp_bank_accounts for select to authenticated
  using (owner = (select auth.uid()) or (select cp_private.is_admin()));
create policy cp_bank_insert on public.cp_bank_accounts for insert to authenticated
  with check (owner = (select auth.uid()));
create policy cp_bank_update on public.cp_bank_accounts for update to authenticated
  using (owner = (select auth.uid())) with check (owner = (select auth.uid()));

-- Payout channel is now the bank account kind.
alter table public.cp_profiles drop column payout_method, drop column beneficiary;
alter table public.cp_payouts drop constraint cp_payouts_method_check;
update public.cp_payouts set method = 'local';
alter table public.cp_payouts alter column method set default 'local',
  add constraint cp_payouts_method_check check (method in ('local','intl'));
alter table public.cp_companies alter column methods set default '{"local":true,"intl":true}';
update public.cp_companies set methods = '{"local":true,"intl":true}';

-- Purchases are requests until the transfer is confirmed.
alter table public.cp_certificates
  add column status     text not null default 'pending_payment'
                        check (status in ('pending_payment','issued','cancelled')),
  add column reference  text,
  add column issued_at  timestamptz;
update public.cp_certificates set status = 'issued', issued_at = created_at;

create or replace function public.cp_buy(p_farm uuid, p_m2 numeric)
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
  -- Pending requests reserve their area so two buyers cannot take the same m².
  select coalesce(sum(m2), 0) into used from public.cp_certificates
   where farm_id = p_farm and status <> 'cancelled';
  if used + p_m2 > f.area_m2 then
    raise exception 'Solo quedan % m² disponibles', f.area_m2 - used;
  end if;
  insert into public.cp_certificates(owner, farm_id, m2, price_m2, status)
  values (auth.uid(), p_farm, p_m2, f.price_m2, 'pending_payment') returning * into r;
  update public.cp_certificates set reference = 'CP-' || upper(substr(replace(r.id::text, '-', ''), 1, 8))
   where id = r.id returning * into r;
  perform cp_private.audit('purchase_request', 'certificate', r.id::text,
    jsonb_build_object('farm', p_farm, 'm2', p_m2, 'usd', p_m2 * f.price_m2));
  return r;
end $$;

-- Administración confirms the transfer: the certificate is issued and earns from next month's cycle.
create or replace function public.cp_confirm_purchase(p_cert uuid)
returns public.cp_certificates
language plpgsql security definer set search_path = '' as $$
declare r public.cp_certificates;
begin
  if not cp_private.is_admin() then raise exception 'Solo Administración confirma transferencias'; end if;
  update public.cp_certificates
     set status = 'issued', issued_at = now(), purchased_month = date_trunc('month', now())::date
   where id = p_cert and status = 'pending_payment'
  returning * into r;
  if r.id is null then raise exception 'La compra no está pendiente'; end if;
  perform cp_private.audit('purchase_confirm', 'certificate', r.id::text, null);
  return r;
end $$;

-- The buyer or Administración can cancel a request that has not been paid.
create or replace function public.cp_cancel_purchase(p_cert uuid)
returns void
language plpgsql security definer set search_path = '' as $$
begin
  update public.cp_certificates set status = 'cancelled'
   where id = p_cert and status = 'pending_payment'
     and (owner = auth.uid() or cp_private.is_admin());
  if not found then raise exception 'No se puede cancelar'; end if;
  perform cp_private.audit('purchase_cancel', 'certificate', p_cert::text, null);
end $$;

create or replace function public.cp_distribute(p_cycle uuid)
returns integer
language plpgsql security definer set search_path = '' as $$
declare cy public.cp_cycles; f public.cp_farms; c public.cp_companies; npm numeric; n integer;
begin
  select * into cy from public.cp_cycles where id = p_cycle for update;
  if not found then raise exception 'Ciclo no encontrado'; end if;
  select * into f from public.cp_farms where id = cy.farm_id;
  if not cp_private.staff_of(f.company_id) then raise exception 'Sin permiso'; end if;
  if cy.status <> 'verified' then raise exception 'Solo se distribuyen ciclos verificados'; end if;
  if cy.distributed then raise exception 'Este ciclo ya fue distribuido'; end if;
  select * into c from public.cp_companies where id = f.company_id;
  npm := greatest(0, (cy.revenue - cy.cost) / f.area_m2);
  insert into public.cp_payouts(certificate_id, cycle_id, owner, amount, pay_month, method)
  select k.id, cy.id, k.owner, round(npm * k.m2 * c.share * (1 - c.wht), 2),
         (cy.month + interval '1 month')::date,
         coalesce(b.kind, 'local')
    from public.cp_certificates k
    left join public.cp_bank_accounts b on b.owner = k.owner
   where k.farm_id = f.id and k.status = 'issued' and k.purchased_month < cy.month;
  get diagnostics n = row_count;
  update public.cp_cycles set distributed = true where id = cy.id;
  perform cp_private.audit('distribute', 'cycle', cy.id::text, jsonb_build_object('payouts', n, 'net_m2', npm));
  return n;
end $$;

create or replace function public.cp_farm_sold()
returns table(farm_id uuid, sold_m2 numeric, holders bigint)
language sql stable security definer set search_path = '' as $$
  select farm_id, sum(m2), count(distinct owner) from public.cp_certificates
   where status <> 'cancelled' group by farm_id
$$;

revoke execute on function public.cp_confirm_purchase(uuid), public.cp_cancel_purchase(uuid) from public, anon;
grant execute on function public.cp_confirm_purchase(uuid), public.cp_cancel_purchase(uuid) to authenticated;
