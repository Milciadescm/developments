-- Everyone starts as a customer (buyer and renter). From the customer app a person can apply
-- to become an agent ("Hazte agente") or a lender ("Hazte prestamista"). Partners accept a fee
-- plan when they apply: Milo takes a percentage of each deal or of the closing fees.

-- ---------- The base login: customer ----------

create function public.register_customer(p_full_name text, p_email text default null, p_phone text default null,
                                         p_details jsonb default '{}'::jsonb)
returns void
language plpgsql security definer set search_path = public as $$
begin
  perform public.register_role(p_full_name, 'buyer', p_details, p_email, p_phone);
  insert into public.user_roles (user_id, role, details)
  values (auth.uid(), 'renter', coalesce(p_details, '{}'::jsonb))
  on conflict (user_id, role) do nothing;
end $$;

create function public.is_customer() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.user_roles where user_id = auth.uid() and role in ('buyer', 'renter'));
$$;

-- Agents and lenders are no longer self-assigned at sign-up: they apply from the customer app.
create or replace function public.register_role(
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
  if p_role in ('agent', 'lender') then
    raise exception 'apply_as_partner';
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

-- ---------- Fee plans ----------

create type public.partner_kind as enum ('agent', 'lender');
-- deal_split:          Milo's share of the 5% on each sale (commission_rules, by scenario)
-- loan_amount:         % of every loan the lender disburses through Milo
-- lender_closing_fees: % of the closing fees the lender charges the borrower
create type public.partner_fee_basis as enum ('deal_split', 'loan_amount', 'lender_closing_fees');

create table public.partner_fee_plans (
  code        text primary key,
  kind        public.partner_kind not null,
  name        text not null,
  basis       public.partner_fee_basis not null,
  pct         numeric(6, 3) check (pct > 0 and pct <= 100),
  min_fee_usd numeric(10, 2) not null default 0 check (min_fee_usd >= 0),
  summary     text not null,
  active      boolean not null default true,
  check ((basis = 'deal_split') = (pct is null)),
  check (kind = 'agent' or basis <> 'deal_split')
);

-- Finance sets the real numbers; these are starting values.
insert into public.partner_fee_plans (code, kind, name, basis, pct, min_fee_usd, summary) values
  ('agent_standard', 'agent', 'Agente Milo', 'deal_split', null, 0,
   'Milo retiene 1.5% del precio de venta en cada cierre (2% cuando Milo te refiere el comprador), tomado del 5% de comisión.'),
  ('lender_amount', 'lender', 'Por monto desembolsado', 'loan_amount', 1.000, 150,
   'Milo cobra 1% de cada préstamo desembolsado a un cliente de Milo (mínimo US$150).'),
  ('lender_closing_fees', 'lender', 'Por gastos de cierre', 'lender_closing_fees', 25.000, 150,
   'Milo cobra 25% de los gastos de cierre que cobras al cliente (mínimo US$150).');

alter table public.organizations add column fee_plan text references public.partner_fee_plans (code);
update public.organizations set fee_plan = 'lender_amount' where kind = 'lender' and fee_plan is null;
-- A verified lender always has a fee plan, so every disbursement is invoiced.
alter table public.organizations add constraint lender_has_fee_plan
  check (kind <> 'lender' or verification_status <> 'verified' or fee_plan is not null);

-- Lender organizations are created only by approving a "Hazte prestamista" application.
drop policy orgs_create on public.organizations;
create policy orgs_create on public.organizations for insert to authenticated
  with check (created_by = auth.uid() and verification_status = 'pending' and kind <> 'lender');

-- ---------- Applications ----------

create type public.application_status as enum ('submitted', 'in_review', 'approved', 'rejected', 'withdrawn');

create table public.partner_applications (
  id                    uuid primary key default gen_random_uuid(),
  user_id               uuid not null references public.profiles (id) on delete cascade,
  kind                  public.partner_kind not null,
  status                public.application_status not null default 'submitted',
  fee_plan              text not null references public.partner_fee_plans (code),
  fee_terms_accepted_at timestamptz not null,
  -- agent: zones, agency, license_no, years_experience
  -- lender: legal_name, rnc, lender_type (persona / empresa), max_amount, products
  details               jsonb not null default '{}'::jsonb,
  org_id                uuid references public.organizations (id),
  reviewed_by           uuid references public.profiles (id),
  reviewed_at           timestamptz,
  review_notes          text,
  created_at            timestamptz not null default now()
);
create unique index partner_applications_open on public.partner_applications (user_id, kind)
  where status in ('submitted', 'in_review', 'approved');

create function public.apply_as_partner(p_kind public.partner_kind, p_fee_plan text, p_details jsonb,
                                        p_accept_fee_terms boolean)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_plan public.partner_fee_plans;
  v_id uuid;
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  if not public.is_customer() then raise exception 'customer_account_required'; end if;
  if p_accept_fee_terms is not true then raise exception 'fee_terms_required'; end if;
  select * into v_plan from public.partner_fee_plans where code = p_fee_plan and kind = p_kind and active;
  if not found then raise exception 'fee_plan_not_available'; end if;

  if p_kind = 'agent' and jsonb_array_length(coalesce(p_details -> 'zones', '[]'::jsonb)) = 0 then
    raise exception 'zones_required';
  end if;
  if p_kind = 'lender' and (coalesce(trim(p_details ->> 'legal_name'), '') = ''
                            or coalesce((p_details ->> 'max_amount')::numeric, 0) <= 0) then
    raise exception 'lender_details_required';
  end if;
  if exists (select 1 from public.user_roles where user_id = auth.uid() and role::text = p_kind::text
             and verification_status = 'verified') then
    raise exception 'already_partner';
  end if;

  begin
    insert into public.partner_applications (user_id, kind, fee_plan, fee_terms_accepted_at, details)
    values (auth.uid(), p_kind, p_fee_plan, now(), coalesce(p_details, '{}'::jsonb))
    returning id into v_id;
  exception when unique_violation then
    raise exception 'application_already_open';
  end;

  insert into public.audit_log (actor_id, action, entity, entity_id, data)
  values (auth.uid(), 'apply_as_partner', 'partner_applications', v_id::text,
          jsonb_build_object('kind', p_kind, 'fee_plan', p_fee_plan));
  return v_id;
end $$;

create function public.withdraw_partner_application(p_application uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  update public.partner_applications set status = 'withdrawn'
   where id = p_application and user_id = auth.uid() and status in ('submitted', 'in_review');
  if not found then raise exception 'application_not_open'; end if;
end $$;

-- Milo's partner desk reviews identity, license and (for lenders) source of funds, then decides.
-- Approving a lender creates its organization and wallet, on the fee plan it accepted.
create function public.review_partner_application(p_application uuid, p_approve boolean, p_notes text default null)
returns void
language plpgsql security definer set search_path = public as $$
declare
  v_app public.partner_applications;
  v_org uuid;
begin
  if not public.is_admin() then raise exception 'partner_desk_only'; end if;
  select * into v_app from public.partner_applications where id = p_application for update;
  if not found or v_app.status not in ('submitted', 'in_review') then raise exception 'application_not_open'; end if;

  if not p_approve then
    update public.partner_applications set status = 'rejected', reviewed_by = auth.uid(), reviewed_at = now(),
           review_notes = p_notes where id = p_application;
    return;
  end if;

  if v_app.kind = 'lender' then
    insert into public.organizations (name, kind, rnc, verification_status, created_by, fee_plan)
    values (v_app.details ->> 'legal_name', 'lender', nullif(v_app.details ->> 'rnc', ''), 'verified', v_app.user_id, v_app.fee_plan)
    returning id into v_org;  -- add_org_creator makes the applicant owner and opens the org wallet
  end if;

  insert into public.user_roles (user_id, role, org_id, verification_status, details)
  values (v_app.user_id, v_app.kind::text::public.app_role, v_org, 'verified',
          v_app.details || jsonb_build_object('fee_plan', v_app.fee_plan))
  on conflict (user_id, role) do update
    set org_id = excluded.org_id, verification_status = 'verified', details = excluded.details;

  update public.partner_applications set status = 'approved', org_id = v_org, reviewed_by = auth.uid(),
         reviewed_at = now(), review_notes = p_notes where id = p_application;
  insert into public.audit_log (actor_id, action, entity, entity_id, data)
  values (auth.uid(), 'approve_partner', 'partner_applications', p_application::text,
          jsonb_build_object('kind', v_app.kind, 'user', v_app.user_id));
end $$;

-- What the customer app shows on "Hazte agente" / "Hazte prestamista".
create function public.my_partner_status()
returns table (kind public.partner_kind, status text, fee_plan text, applied_at timestamptz, review_notes text)
language sql stable security definer set search_path = public as $$
  select k.kind,
         coalesce(case when r.verification_status = 'verified' then 'active' end, a.status::text, 'available'),
         a.fee_plan, a.created_at, a.review_notes
  from unnest(enum_range(null::public.partner_kind)) k(kind)
  left join public.user_roles r on r.user_id = auth.uid() and r.role::text = k.kind::text
  left join lateral (select * from public.partner_applications p where p.user_id = auth.uid() and p.kind = k.kind
                     order by p.created_at desc limit 1) a on true
  where auth.uid() is not null;
$$;

-- ---------- Lender fee when a loan is disbursed ----------

alter table public.loan_applications
  add column disbursed_amount   numeric(14, 2) check (disbursed_amount > 0),
  add column lender_closing_fees numeric(14, 2) check (lender_closing_fees >= 0),
  add column disbursed_at       timestamptz;

alter table public.commission_invoices
  alter column deal_id drop not null,
  add column loan_application_id uuid unique references public.loan_applications (id) on delete restrict,
  add column basis text,
  add constraint commission_invoices_one_source check (num_nonnulls(deal_id, loan_application_id) = 1);

-- Lenders may move an application through review, but disbursing goes through
-- report_loan_disbursed so Milo's fee is always invoiced.
create function public.guard_loan_status() returns trigger
language plpgsql set search_path = public as $$
begin
  if old.status = 'disbursed' then raise exception 'loan_already_disbursed'; end if;
  if new.status = 'disbursed' and coalesce(current_setting('milo.loan_disbursing', true), '') <> 'on' then
    raise exception 'use_report_loan_disbursed';
  end if;
  return new;
end $$;
create trigger loan_applications_guard before update of status on public.loan_applications
  for each row when (old.status is distinct from new.status) execute function public.guard_loan_status();

revoke update on public.loan_applications from authenticated;
grant update (status) on public.loan_applications to authenticated;

create function public.lender_fee(p_plan text, p_amount numeric, p_closing_fees numeric) returns numeric
language sql stable set search_path = public as $$
  select greatest(round(case p.basis when 'loan_amount' then p_amount * p.pct / 100
                                     when 'lender_closing_fees' then coalesce(p_closing_fees, 0) * p.pct / 100 end, 2),
                  p.min_fee_usd)
  from public.partner_fee_plans p where p.code = p_plan;
$$;

create function public.report_loan_disbursed(p_application uuid, p_amount numeric, p_closing_fees numeric)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_app public.loan_applications;
  v_org public.organizations;
  v_fee numeric;
  v_inv uuid;
begin
  select * into v_app from public.loan_applications where id = p_application for update;
  if not found then raise exception 'loan_not_found'; end if;
  if not exists (select 1 from public.org_members where org_id = v_app.org_id and user_id = auth.uid()
                 and role in ('owner', 'admin')) then
    raise exception 'not_org_admin';
  end if;
  if v_app.status not in ('reviewing', 'documents', 'approved') then raise exception 'loan_not_approvable'; end if;
  if p_amount is null or p_amount <= 0 or p_amount > v_app.amount * 1.1 then raise exception 'invalid_disbursed_amount'; end if;
  if p_closing_fees is null or p_closing_fees < 0 then raise exception 'closing_fees_required'; end if;

  perform set_config('milo.loan_disbursing', 'on', true);
  update public.loan_applications set status = 'disbursed', disbursed_amount = p_amount,
         lender_closing_fees = p_closing_fees, disbursed_at = now()
   where id = p_application;
  perform set_config('milo.loan_disbursing', '', true);

  select * into v_org from public.organizations where id = v_app.org_id;
  if v_org.fee_plan is not null then
    v_fee := public.lender_fee(v_org.fee_plan, p_amount, p_closing_fees);
    insert into public.commission_invoices (loan_application_id, payer_id, amount, currency, due_on, basis)
    values (p_application, auth.uid(), v_fee, 'USD', current_date + 15, v_org.fee_plan)
    returning id into v_inv;
  end if;

  if v_app.conversation_id is not null then
    insert into public.messages (conversation_id, sender_id, body)
    values (v_app.conversation_id, auth.uid(), 'Préstamo desembolsado: US$' || to_char(p_amount, 'FM999,999,990') || '.');
  end if;
  return v_inv;
end $$;

-- ---------- Access ----------

alter table public.partner_fee_plans enable row level security;
alter table public.partner_applications enable row level security;
create policy fee_plans_read on public.partner_fee_plans for select using (active or public.is_admin());
create policy partner_applications_read on public.partner_applications for select
  using (user_id = auth.uid() or public.is_admin());

drop policy invoices_read on public.commission_invoices;
create policy invoices_read on public.commission_invoices for select
  using (payer_id = auth.uid() or public.is_admin()
         or (loan_application_id is not null and exists (
               select 1 from public.loan_applications a where a.id = loan_application_id and public.is_org_member(a.org_id))));

grant select on public.partner_fee_plans to anon, authenticated;
grant select on public.partner_applications to authenticated;
revoke all on public.partner_applications from anon;
revoke insert, update, delete on public.partner_fee_plans, public.partner_applications from anon, authenticated;

revoke execute on function public.register_customer(text, text, text, jsonb), public.is_customer(),
  public.apply_as_partner(public.partner_kind, text, jsonb, boolean), public.withdraw_partner_application(uuid),
  public.review_partner_application(uuid, boolean, text), public.my_partner_status(),
  public.guard_loan_status(), public.lender_fee(text, numeric, numeric),
  public.report_loan_disbursed(uuid, numeric, numeric) from public, anon;
grant execute on function public.register_customer(text, text, text, jsonb), public.is_customer(),
  public.apply_as_partner(public.partner_kind, text, jsonb, boolean), public.withdraw_partner_application(uuid),
  public.review_partner_application(uuid, boolean, text), public.my_partner_status(),
  public.report_loan_disbursed(uuid, numeric, numeric) to authenticated;
grant execute on function public.lender_fee(text, numeric, numeric) to anon, authenticated;
revoke execute on function public.guard_loan_status() from authenticated;
