-- Coopropiña: row level security, helper functions and the RPCs that move money.
-- Rule of thumb: anything that creates value (certificates, payouts, pledges,
-- cycle verification) goes through a SECURITY DEFINER function that checks the
-- caller's role and recomputes amounts server-side. Clients never write those
-- tables directly.

-- Helpers --------------------------------------------------------------------
create or replace function cp_private.my_role() returns text
language sql stable security definer set search_path = '' as $$
  select role from public.cp_profiles where id = auth.uid()
$$;

create or replace function cp_private.my_company() returns text
language sql stable security definer set search_path = '' as $$
  select company_id from public.cp_profiles where id = auth.uid()
$$;

create or replace function cp_private.is_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((select role = 'admin' from public.cp_profiles where id = auth.uid()), false)
$$;

create or replace function cp_private.staff_of(p_company text) returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((select (role = 'coop' and company_id = p_company) or role = 'admin'
                   from public.cp_profiles where id = auth.uid()), false)
$$;

create or replace function cp_private.audit(p_action text, p_entity text, p_id text, p_data jsonb)
returns void language sql security definer set search_path = '' as $$
  insert into public.cp_audit(actor, action, entity, entity_id, data)
  values (auth.uid(), p_action, p_entity, p_id, p_data)
$$;

revoke all on all functions in schema cp_private from public, anon;
grant execute on all functions in schema cp_private to authenticated;

-- Profiles cannot promote themselves -----------------------------------------
create or replace function cp_private.guard_profile() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if (new.role is distinct from old.role or new.company_id is distinct from old.company_id)
     and not cp_private.is_admin() then
    raise exception 'Solo Administración puede cambiar rol o empresa';
  end if;
  return new;
end $$;
create trigger cp_profiles_guard before update on public.cp_profiles
  for each row execute function cp_private.guard_profile();

-- RLS --------------------------------------------------------------------------
alter table public.cp_companies    enable row level security;
alter table public.cp_products     enable row level security;
alter table public.cp_profiles     enable row level security;
alter table public.cp_farms        enable row level security;
alter table public.cp_cycles       enable row level security;
alter table public.cp_certificates enable row level security;
alter table public.cp_payouts      enable row level security;
alter table public.cp_projects     enable row level security;
alter table public.cp_pledges      enable row level security;
alter table public.cp_permits      enable row level security;
alter table public.cp_audit        enable row level security;

-- Catalogue: everyone signed in reads, Administración writes.
create policy cp_companies_read  on public.cp_companies for select to authenticated using (true);
create policy cp_companies_admin on public.cp_companies for all to authenticated
  using ((select cp_private.is_admin())) with check ((select cp_private.is_admin()));
create policy cp_products_read   on public.cp_products for select to authenticated using (true);
create policy cp_products_admin  on public.cp_products for all to authenticated
  using ((select cp_private.is_admin())) with check ((select cp_private.is_admin()));

-- Profiles.
create policy cp_profiles_read on public.cp_profiles for select to authenticated using (
  id = (select auth.uid()) or (select cp_private.is_admin())
  or (company_id is not null and company_id = (select cp_private.my_company()))
);
create policy cp_profiles_insert on public.cp_profiles for insert to authenticated
  with check (id = (select auth.uid()) and role = 'inv' and company_id is null);
create policy cp_profiles_update on public.cp_profiles for update to authenticated
  using (id = (select auth.uid()) or (select cp_private.is_admin()))
  with check (id = (select auth.uid()) or (select cp_private.is_admin()));

-- Farms: investors screen every farm; staff manage their own company's.
create policy cp_farms_read  on public.cp_farms for select to authenticated using (true);
create policy cp_farms_write on public.cp_farms for all to authenticated
  using (cp_private.staff_of(company_id)) with check (cp_private.staff_of(company_id));

-- Cycles: readable by all (screening), written only through RPCs.
create policy cp_cycles_read on public.cp_cycles for select to authenticated using (true);

-- Certificates, payouts, pledges: owner, the issuing company's staff, admin.
create policy cp_certs_read on public.cp_certificates for select to authenticated using (
  owner = (select auth.uid())
  or exists (select 1 from public.cp_farms f where f.id = farm_id and cp_private.staff_of(f.company_id))
);
create policy cp_payouts_read on public.cp_payouts for select to authenticated using (
  owner = (select auth.uid())
  or exists (select 1 from public.cp_cycles c join public.cp_farms f on f.id = c.farm_id
             where c.id = cycle_id and cp_private.staff_of(f.company_id))
);
create policy cp_pledges_read on public.cp_pledges for select to authenticated using (
  owner = (select auth.uid())
  or exists (select 1 from public.cp_projects p where p.id = project_id and cp_private.staff_of(p.company_id))
);

-- Projects: public to members; companies submit and resubmit; status moves by RPC.
create policy cp_projects_read   on public.cp_projects for select to authenticated using (true);
create policy cp_projects_insert on public.cp_projects for insert to authenticated
  with check (cp_private.staff_of(company_id) and status = 'submitted'
              and submitted_by = (select auth.uid()));
create policy cp_projects_update on public.cp_projects for update to authenticated
  using (cp_private.staff_of(company_id) and status in ('submitted','changes'))
  with check (cp_private.staff_of(company_id) and status = 'submitted');

-- Permits: company staff and admin.
create policy cp_permits_all on public.cp_permits for all to authenticated
  using (cp_private.staff_of(company_id)) with check (cp_private.staff_of(company_id));

-- Audit: admin reads; rows come from cp_private.audit().
create policy cp_audit_read on public.cp_audit for select to authenticated
  using ((select cp_private.is_admin()));

-- RPCs -------------------------------------------------------------------------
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
  select coalesce(sum(m2), 0) into used from public.cp_certificates where farm_id = p_farm;
  if used + p_m2 > f.area_m2 then
    raise exception 'Solo quedan % m² disponibles', f.area_m2 - used;
  end if;
  insert into public.cp_certificates(owner, farm_id, m2, price_m2)
  values (auth.uid(), p_farm, p_m2, f.price_m2) returning * into r;
  perform cp_private.audit('buy', 'certificate', r.id::text,
    jsonb_build_object('farm', p_farm, 'm2', p_m2, 'usd', p_m2 * f.price_m2));
  return r;
end $$;

create or replace function public.cp_report_cycle(
  p_farm uuid, p_month date, p_units numeric, p_revenue numeric, p_cost numeric, p_note text default null)
returns public.cp_cycles
language plpgsql security definer set search_path = '' as $$
declare f public.cp_farms; r public.cp_cycles; m date := date_trunc('month', p_month)::date;
begin
  select * into f from public.cp_farms where id = p_farm;
  if not found or not cp_private.staff_of(f.company_id) then raise exception 'Sin permiso'; end if;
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

create or replace function public.cp_review_cycle(p_cycle uuid, p_ok boolean, p_note text default null)
returns public.cp_cycles
language plpgsql security definer set search_path = '' as $$
declare r public.cp_cycles;
begin
  if not cp_private.is_admin() then raise exception 'Solo Administración verifica ciclos'; end if;
  update public.cp_cycles
     set status = case when p_ok then 'verified' else 'returned' end,
         verified_by = auth.uid(), verified_at = now(),
         note = coalesce(p_note, note)
   where id = p_cycle and status = 'reported'
  returning * into r;
  if r.id is null then raise exception 'El ciclo no está pendiente'; end if;
  perform cp_private.audit(case when p_ok then 'verify' else 'return' end, 'cycle', r.id::text, null);
  return r;
end $$;

-- payout = max(0, net/m²) × m² held × share × (1 − withholding),
-- for certificates bought before the cycle's month. Paid the following month.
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
         coalesce(p.payout_method, 'cheque')
    from public.cp_certificates k
    left join public.cp_profiles p on p.id = k.owner
   where k.farm_id = f.id and k.purchased_month < cy.month;
  get diagnostics n = row_count;
  update public.cp_cycles set distributed = true where id = cy.id;
  perform cp_private.audit('distribute', 'cycle', cy.id::text, jsonb_build_object('payouts', n, 'net_m2', npm));
  return n;
end $$;

create or replace function public.cp_set_payout_status(p_payout uuid, p_status text)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if not cp_private.is_admin() then raise exception 'Solo Administración'; end if;
  update public.cp_payouts
     set status = p_status, paid_at = case when p_status = 'pending' then null else now() end
   where id = p_payout;
  perform cp_private.audit('payout_' || p_status, 'payout', p_payout::text, null);
end $$;

create or replace function public.cp_review_project(p_project uuid, p_status text)
returns public.cp_projects
language plpgsql security definer set search_path = '' as $$
declare r public.cp_projects;
begin
  if not cp_private.is_admin() then raise exception 'Solo Administración'; end if;
  if p_status not in ('review','changes','open') then raise exception 'Estado no válido'; end if;
  select * into r from public.cp_projects where id = p_project for update;
  if p_status = 'open' and exists (select 1 from jsonb_each_text(r.permits) where value <> 'true') then
    raise exception 'Faltan permisos para abrir el proyecto';
  end if;
  update public.cp_projects set status = p_status where id = p_project returning * into r;
  perform cp_private.audit('project_' || p_status, 'project', p_project::text, null);
  return r;
end $$;

create or replace function public.cp_pledge(p_project uuid, p_amount numeric)
returns public.cp_pledges
language plpgsql security definer set search_path = '' as $$
declare pr public.cp_projects; r public.cp_pledges; total numeric;
begin
  if auth.uid() is null then raise exception 'Inicia sesión'; end if;
  select * into pr from public.cp_projects where id = p_project for update;
  if not found or pr.status <> 'open' then raise exception 'El proyecto no recibe apoyos'; end if;
  if p_amount <= 0 then raise exception 'Monto no válido'; end if;
  insert into public.cp_pledges(project_id, owner, amount) values (p_project, auth.uid(), p_amount)
  returning * into r;
  select sum(amount) into total from public.cp_pledges where project_id = p_project;
  if total >= pr.goal then update public.cp_projects set status = 'funded' where id = p_project; end if;
  perform cp_private.audit('pledge', 'project', p_project::text, jsonb_build_object('usd', p_amount));
  return r;
end $$;

-- Aggregate the projects' raised amounts without exposing other investors' pledges.
create or replace function public.cp_project_raised()
returns table(project_id uuid, raised numeric, backers bigint)
language sql stable security definer set search_path = '' as $$
  select project_id, sum(amount), count(distinct owner) from public.cp_pledges group by project_id
$$;

-- Sold area per farm, same reason.
create or replace function public.cp_farm_sold()
returns table(farm_id uuid, sold_m2 numeric, holders bigint)
language sql stable security definer set search_path = '' as $$
  select farm_id, sum(m2), count(distinct owner) from public.cp_certificates group by farm_id
$$;

revoke execute on function
  public.cp_buy(uuid, numeric), public.cp_report_cycle(uuid, date, numeric, numeric, numeric, text),
  public.cp_review_cycle(uuid, boolean, text), public.cp_distribute(uuid),
  public.cp_set_payout_status(uuid, text), public.cp_review_project(uuid, text),
  public.cp_pledge(uuid, numeric), public.cp_project_raised(), public.cp_farm_sold()
  from public, anon;
grant execute on function
  public.cp_buy(uuid, numeric), public.cp_report_cycle(uuid, date, numeric, numeric, numeric, text),
  public.cp_review_cycle(uuid, boolean, text), public.cp_distribute(uuid),
  public.cp_set_payout_status(uuid, text), public.cp_review_project(uuid, text),
  public.cp_pledge(uuid, numeric), public.cp_project_raised(), public.cp_farm_sold()
  to authenticated;
