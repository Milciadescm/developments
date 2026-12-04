-- Businesses for sale, BizBuySell-style. Each business (or income-producing commercial property)
-- carries a yearly P&L. The teaser (asking price, revenue, cash flow and multiples) is public, so
-- buyers can compare; the line items are visible only to the seller side, Milo and buyers who
-- signed the NDA. Numbers freeze once Milo approves the listing: buyers rely on them.

create type public.financials_source as enum ('owner_declared', 'tax_return', 'reviewed', 'audited');

create table public.business_financials (
  listing_id   uuid not null references public.listings (id) on delete cascade,
  fiscal_year  smallint not null check (fiscal_year between 2000 and 2100),
  months       smallint not null default 12 check (months between 1 and 12),   -- 12, or year to date
  source       public.financials_source not null default 'owner_declared',
  currency     char(3) not null default 'USD' check (currency in ('USD', 'DOP')),
  revenue      numeric(14, 2) not null check (revenue >= 0),
  cogs         numeric(14, 2) not null default 0 check (cogs >= 0),           -- costo de ventas
  payroll      numeric(14, 2) not null default 0 check (payroll >= 0),        -- nómina (sin el dueño)
  rent         numeric(14, 2) not null default 0 check (rent >= 0),
  utilities    numeric(14, 2) not null default 0 check (utilities >= 0),
  marketing    numeric(14, 2) not null default 0 check (marketing >= 0),
  other_opex   numeric(14, 2) not null default 0 check (other_opex >= 0),
  owner_comp   numeric(14, 2) not null default 0 check (owner_comp >= 0),     -- salario y beneficios del dueño
  addbacks     numeric(14, 2) not null default 0 check (addbacks >= 0),       -- gastos no recurrentes ya incluidos arriba
  depreciation numeric(14, 2) not null default 0 check (depreciation >= 0),
  interest     numeric(14, 2) not null default 0 check (interest >= 0),
  income_tax   numeric(14, 2) not null default 0 check (income_tax >= 0),
  gross_profit numeric(14, 2) generated always as (revenue - cogs) stored,
  operating_expenses numeric(14, 2) generated always as (payroll + rent + utilities + marketing + other_opex + owner_comp) stored,
  ebitda       numeric(14, 2) generated always as (revenue - cogs - payroll - rent - utilities - marketing - other_opex - owner_comp) stored,
  -- Seller's discretionary earnings ("cash flow"): EBITDA + owner's pay + one-off add-backs.
  sde          numeric(14, 2) generated always as (revenue - cogs - payroll - rent - utilities - marketing - other_opex + addbacks) stored,
  net_income   numeric(14, 2) generated always as (revenue - cogs - payroll - rent - utilities - marketing - other_opex - owner_comp
                                                   - depreciation - interest - income_tax) stored,
  updated_at   timestamptz not null default now(),
  primary key (listing_id, fiscal_year),
  check (addbacks <= other_opex + marketing + utilities + rent + payroll)
);

create function public.guard_business_financials() returns trigger
language plpgsql set search_path = public as $$
begin
  if not exists (select 1 from public.listings where id = new.listing_id and kind in ('business_sale', 'commercial_sale')) then
    raise exception 'financials_for_business_or_commercial_only';
  end if;
  new.updated_at := now();
  return new;
end $$;
create trigger business_financials_guard before insert or update on public.business_financials
  for each row execute function public.guard_business_financials();

-- The seller side edits numbers only while the listing is a draft or has changes requested.
create function public.financials_editable(p_listing uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select public.is_admin() or (public.can_manage_listing(p_listing) and exists (
    select 1 from public.listings where id = p_listing and review_status in ('draft', 'changes_requested')));
$$;

alter table public.business_financials enable row level security;
create policy financials_read on public.business_financials for select to authenticated
  using (public.can_manage_listing(listing_id)
         or exists (select 1 from public.nda_signatures n where n.listing_id = business_financials.listing_id and n.user_id = auth.uid()));
create policy financials_insert on public.business_financials for insert to authenticated
  with check (public.financials_editable(listing_id));
create policy financials_update on public.business_financials for update to authenticated
  using (public.financials_editable(listing_id)) with check (public.financials_editable(listing_id));
create policy financials_delete on public.business_financials for delete to authenticated
  using (public.financials_editable(listing_id));
grant select, insert, update, delete on public.business_financials to authenticated;

-- Public teaser: latest full year plus multiples. Sellers can hide it (attributes.hide_financials).
create function public.business_teaser(p_listing uuid)
returns table (fiscal_year smallint, years_reported int, source public.financials_source, currency char(3),
               asking_price numeric, revenue numeric, cash_flow numeric, ebitda numeric,
               price_to_cash_flow numeric, price_to_revenue numeric, revenue_growth_pct numeric)
language sql stable security definer set search_path = public as $$
  with l as (
    select * from public.listings
     where id = p_listing and kind in ('business_sale', 'commercial_sale')
       and (status in ('active', 'under_offer') or public.can_manage_listing(p_listing))
       and coalesce((attributes ->> 'hide_financials')::boolean, false) = false
  ), y as (
    select f.*, row_number() over (order by f.fiscal_year desc) rn, count(*) over () n
      from public.business_financials f join l on l.id = f.listing_id where f.months = 12
  )
  select cur.fiscal_year, cur.n::int, cur.source, cur.currency, l.price, cur.revenue, cur.sde, cur.ebitda,
         round(l.price / nullif(cur.sde, 0), 2), round(l.price / nullif(cur.revenue, 0), 2),
         round((cur.revenue / nullif(prev.revenue, 0) - 1) * 100, 1)
    from l join y cur on cur.rn = 1 left join y prev on prev.rn = 2;
$$;
revoke execute on function public.business_teaser(uuid) from public;
grant execute on function public.business_teaser(uuid) to anon, authenticated;
revoke execute on function public.financials_editable(uuid), public.guard_business_financials() from public, anon;
grant execute on function public.financials_editable(uuid) to authenticated;
revoke execute on function public.guard_business_financials() from authenticated;

-- What a business sale must state before review, on top of due diligence days.
create or replace function public.missing_listing_terms(p_kind public.listing_kind, p_terms jsonb) returns text[]
language sql immutable set search_path = public as $$
  select coalesce(array_agg(m), '{}') from (
    select 'financing' m where p_kind in ('sale', 'commercial_sale', 'project')
      and jsonb_array_length(coalesce(p_terms -> 'financing', '[]')) = 0
    union all select 'earnest_pct' where p_kind in ('sale', 'commercial_sale', 'project')
      and coalesce((p_terms ->> 'earnest_pct')::numeric, -1) not between 0 and 20
    union all select 'due_diligence_days' where p_kind in ('sale', 'commercial_sale', 'project', 'business_sale')
      and coalesce((p_terms ->> 'due_diligence_days')::int, 0) not between 7 and 90
    union all select 'deposit_months' where p_kind in ('long_term_rent', 'commercial_rent')
      and coalesce((p_terms ->> 'deposit_months')::numeric, 0) not between 1 and 6
    union all select 'min_term_months' where p_kind in ('long_term_rent', 'commercial_rent')
      and coalesce((p_terms ->> 'min_term_months')::int, 0) < 1
    union all select 'annual_increase' where p_kind in ('long_term_rent', 'commercial_rent')
      and coalesce(p_terms ->> 'annual_increase', '') = ''
    union all select 'min_nights' where p_kind = 'short_term_rent'
      and coalesce((p_terms ->> 'min_nights')::int, 0) < 1
    union all select 'cancellation' where p_kind = 'short_term_rent'
      and coalesce(p_terms ->> 'cancellation', '') not in ('flexible', 'moderate', 'strict')
    union all select 'cleaning_fee' where p_kind = 'short_term_rent'
      and coalesce((p_terms ->> 'cleaning_fee')::numeric, -1) < 0
    -- business sale: why, what is included and how the buyer is supported
    union all select 'reason_for_sale' where p_kind = 'business_sale'
      and length(trim(coalesce(p_terms ->> 'reason_for_sale', ''))) < 3
    union all select 'real_estate' where p_kind = 'business_sale'
      and coalesce(p_terms ->> 'real_estate', '') not in ('owned', 'leased', 'none')
    union all select 'lease_years_left' where p_kind = 'business_sale' and p_terms ->> 'real_estate' = 'leased'
      and coalesce((p_terms ->> 'lease_years_left')::numeric, -1) < 0
    union all select 'seller_financing' where p_kind = 'business_sale'
      and jsonb_typeof(p_terms -> 'seller_financing') is distinct from 'boolean'
    union all select 'training_weeks' where p_kind = 'business_sale'
      and coalesce((p_terms ->> 'training_weeks')::int, -1) not between 0 and 52
    union all select 'inventory_included' where p_kind = 'business_sale'
      and jsonb_typeof(p_terms -> 'inventory_included') is distinct from 'boolean'
  ) x;
$$;

-- Business sales also need at least one full year of P&L before review.
create or replace function public.submit_listing(p_listing uuid, p_capacity public.publisher_capacity, p_terms jsonb,
                                                 p_sworn boolean)
returns public.listing_review
language plpgsql security definer set search_path = public as $$
declare
  v public.listings;
  v_missing text[];
begin
  select * into v from public.listings where id = p_listing for update;
  if not found or not public.can_manage_listing(p_listing) then raise exception 'listing_not_found'; end if;
  if v.review_status not in ('draft', 'changes_requested') then raise exception 'already_submitted'; end if;
  if p_sworn is not true then raise exception 'sworn_statement_required'; end if;

  if p_capacity = 'owner' and v.owner_id is distinct from auth.uid() then raise exception 'not_the_owner'; end if;
  if p_capacity = 'authorized_agent' and (v.listing_agent_id is distinct from auth.uid() or not exists (
       select 1 from public.user_roles where user_id = auth.uid() and role = 'agent' and verification_status = 'verified')) then
    raise exception 'verified_agent_required';
  end if;
  if p_capacity = 'attorney_in_fact' and coalesce(p_terms ->> 'power_of_attorney', '') = '' then
    raise exception 'power_of_attorney_required';
  end if;

  if v.lat is null or v.lng is null or coalesce(v.sector, '') = '' then raise exception 'location_required'; end if;
  if (select count(*) from public.listing_media where listing_id = p_listing and kind = 'photo') < 5 then
    raise exception 'five_photos_required';
  end if;
  v_missing := public.missing_listing_terms(v.kind, coalesce(p_terms, '{}'));
  if cardinality(v_missing) > 0 then raise exception 'missing_terms: %', array_to_string(v_missing, ', '); end if;
  if v.kind = 'business_sale' and not exists (
       select 1 from public.business_financials where listing_id = p_listing and months = 12) then
    raise exception 'financials_required';
  end if;

  update public.listings set publisher_capacity = p_capacity, terms = p_terms, review_status = 'in_review',
         submitted_at = now(), sworn_at = now(), review_notes = null
   where id = p_listing;

  if v.kind in ('sale', 'commercial_sale', 'project', 'business_sale') then
    perform public.request_title_check(p_listing);
  end if;
  insert into public.audit_log (actor_id, action, entity, entity_id, data)
  values (auth.uid(), 'submit_listing', 'listings', p_listing::text, jsonb_build_object('capacity', p_capacity, 'kind', v.kind));
  return 'in_review';
end $$;
