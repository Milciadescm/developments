-- 1) Listings go live the moment the owner submits them. Milo's review runs in parallel; if Milo
--    asks for changes, the listing is paused until the owner fixes and resubmits it.
-- 2) Promotions, Airbnb-style, chosen at the end of publishing and changeable later.
-- 3) Partner prices adjusted to the Dominican market (Dec 2026 review, see docs/pricing.md).

-- ---------- 1) Live on submit ----------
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
         status = 'active', published_at = coalesce(published_at, now()),
         submitted_at = now(), sworn_at = now(), review_notes = null
   where id = p_listing;

  if v.kind in ('sale', 'commercial_sale', 'project', 'business_sale') then
    perform public.request_title_check(p_listing);
  end if;
  insert into public.audit_log (actor_id, action, entity, entity_id, data)
  values (auth.uid(), 'submit_listing', 'listings', p_listing::text, jsonb_build_object('capacity', p_capacity, 'kind', v.kind));
  return 'in_review';
end $$;

-- Approving keeps it live; asking for changes pauses it.
create or replace function public.review_listing(p_listing uuid, p_approve boolean, p_notes text default null) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'listing_desk_only'; end if;
  update public.listings
     set review_status = case when p_approve then 'approved' else 'changes_requested' end::public.listing_review,
         status = case when p_approve then 'active' else 'paused' end::public.listing_status,
         review_notes = p_notes
   where id = p_listing and review_status = 'in_review';
  if not found then raise exception 'listing_not_in_review'; end if;
end $$;

-- ---------- 2) Promotions ----------
-- [{ "code": "new_listing", "pct": 20, "since": "2026-12-05" }, …]
alter table public.listings add column promotions jsonb not null default '[]'::jsonb
  check (jsonb_typeof(promotions) = 'array');

-- Which promotions each kind of listing may run, and the allowed discount range (%).
create table public.promotion_types (
  code     text primary key,
  kinds    public.listing_kind[] not null,
  min_pct  numeric(5, 2) not null,
  max_pct  numeric(5, 2) not null,
  name     text not null,
  summary  text not null
);
insert into public.promotion_types (code, kinds, min_pct, max_pct, name, summary) values
  ('new_listing',   '{short_term_rent}', 10, 30, 'Oferta de nuevo anuncio', 'Descuento en las 3 primeras reservas.'),
  ('weekly',        '{short_term_rent}',  5, 40, 'Descuento semanal', 'Estadías de 7 noches o más.'),
  ('monthly',       '{short_term_rent}', 10, 60, 'Descuento mensual', 'Estadías de 28 noches o más.'),
  ('early_bird',    '{short_term_rent}',  5, 25, 'Reserva anticipada', 'Reservas hechas con 30 días o más de antelación.'),
  ('last_minute',   '{short_term_rent}',  5, 25, 'Última hora', 'Reservas para los próximos 7 días.'),
  ('first_month',   '{long_term_rent,commercial_rent}', 10, 100, 'Descuento en el primer mes', 'Se aplica a la primera renta del contrato.'),
  ('launch_price',  '{sale,commercial_sale,project,business_sale}', 2, 15, 'Precio de lanzamiento', 'Rebaja durante los primeros 30 días publicado.'),
  ('closing_costs', '{sale,commercial_sale,project}', 1, 3, 'Aporte a gastos de cierre', 'El vendedor paga parte de los gastos de cierre del comprador (% del precio).');
alter table public.promotion_types enable row level security;
create policy promotion_types_read on public.promotion_types for select using (true);
grant select on public.promotion_types to anon, authenticated;

create function public.set_listing_promotions(p_listing uuid, p_promotions jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v public.listings;
  e jsonb;
  t public.promotion_types;
  v_out jsonb := '[]'::jsonb;
  v_seen text[] := '{}';
begin
  select * into v from public.listings where id = p_listing for update;
  if not found or not public.can_manage_listing(p_listing) then raise exception 'listing_not_found'; end if;
  if jsonb_typeof(coalesce(p_promotions, '[]')) <> 'array' then raise exception 'invalid_promotion'; end if;

  for e in select * from jsonb_array_elements(coalesce(p_promotions, '[]')) loop
    select * into t from public.promotion_types where code = e ->> 'code';
    if not found or not (v.kind = any (t.kinds)) then raise exception 'promotion_not_for_listing: %', e ->> 'code'; end if;
    if (e ->> 'pct') is null or (e ->> 'pct')::numeric not between t.min_pct and t.max_pct then
      raise exception 'promotion_out_of_range: %', t.code;
    end if;
    if t.code = any (v_seen) then raise exception 'promotion_repeated: %', t.code; end if;
    v_seen := v_seen || t.code;
    -- keep the original start date when a promotion stays on (the 30-day and 3-booking windows count from it)
    v_out := v_out || jsonb_build_object('code', t.code, 'pct', (e ->> 'pct')::numeric,
      'since', coalesce((select x ->> 'since' from jsonb_array_elements(v.promotions) x where x ->> 'code' = t.code), current_date::text));
  end loop;

  update public.listings set promotions = v_out where id = p_listing;
  return v_out;
end $$;
revoke execute on function public.set_listing_promotions(uuid, jsonb) from public, anon;
grant execute on function public.set_listing_promotions(uuid, jsonb) to authenticated;

-- ---------- 3) Prices for partners ----------
-- Agents: the usual Dominican sale commission is 5%. Milo keeps 1% when the agent brings the
-- deal (20% of the commission) and 1.5% when Milo brings the buyer (30%), inside the 15–40%
-- referral range of US marketplaces and low enough to compete with free local portals.
update public.commission_rules set pct = case party when 'platform' then 1.000 else 4.000 end where scenario = 'agent_listing';
update public.commission_rules set pct = case party when 'platform' then 1.000 else 2.000 end where scenario = 'co_broker';
update public.commission_rules set pct = case party when 'platform' then 1.500 else 3.500 end where scenario = 'platform_referral';

update public.partner_fee_plans set summary =
  'Milo retiene 1% del precio en cada cierre (1.5% cuando Milo te refiere el comprador), tomado del 5% de comisión.'
 where code = 'agent_standard';
-- Lenders: Dominican lenders charge modest closing fees (admin fee plus 0.2–0.4% legal), so Milo
-- takes 0.5% of the loan or 30% of those fees, minimum US$100.
update public.partner_fee_plans set pct = 0.500, min_fee_usd = 100,
  summary = 'Milo cobra 0.5% de cada préstamo desembolsado a un cliente de Milo (mínimo US$100).' where code = 'lender_amount';
update public.partner_fee_plans set pct = 30.000, min_fee_usd = 100,
  summary = 'Milo cobra 30% de los gastos de cierre que cobras al cliente (mínimo US$100).' where code = 'lender_closing_fees';

-- Premium, billed daily from the wallet: about US$30 and US$45 a month.
update public.products set unit_price = 1.00 where code = 'agent_pro';
update public.products set unit_price = 1.50 where code = 'lender_pro';
