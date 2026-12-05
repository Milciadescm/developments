begin;
do $$
declare
  v_biz uuid;
  v_home uuid;
  i int;
  r record;
begin
  -- Seed P&L for the active restaurant (c0005), as Milo would after review.
  perform tests.as_system();
  update public.listings set review_status = 'approved' where id = '00000000-0000-0000-0000-0000000c0005';
  insert into public.business_financials (listing_id, fiscal_year, source, revenue, cogs, payroll, rent, utilities, marketing, other_opex, owner_comp, addbacks, depreciation, interest, income_tax)
  values ('00000000-0000-0000-0000-0000000c0005', 2024, 'tax_return', 820000, 287000, 164000, 60000, 33000, 12000, 41000, 48000, 6000, 15000, 0, 28000),
         ('00000000-0000-0000-0000-0000000c0005', 2025, 'tax_return', 900000, 306000, 175000, 62000, 35000, 14000, 44000, 50000, 8000, 15000, 0, 32000);

  -- Anyone sees the teaser: asking price, revenue, cash flow and multiples.
  perform tests.as_anon();
  select * into r from public.business_teaser('00000000-0000-0000-0000-0000000c0005');
  perform tests.ok(r.fiscal_year = 2025 and r.years_reported = 2, 'teaser uses the latest of two full years');
  perform tests.ok(r.revenue = 900000 and r.cash_flow = 272000 and r.ebitda = 214000, 'cash flow (SDE) = EBITDA + owner pay + add-backs');
  perform tests.ok(r.price_to_cash_flow = 1.65 and r.revenue_growth_pct = 9.8, 'multiple and growth are computed');
  perform tests.throws('select count(*) from public.business_financials', 'permission denied', 'visitors cannot read the P&L lines');

  -- A buyer sees the lines only after signing the NDA.
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform tests.ok((select count(*) from public.business_financials) = 0, 'P&L hidden before NDA');
  perform public.sign_nda('00000000-0000-0000-0000-0000000c0005');
  perform tests.ok((select net_income from public.business_financials where fiscal_year = 2025) = 167000, 'P&L visible after NDA, with net income');
  update public.business_financials set revenue = 1 where fiscal_year = 2025;
  perform tests.ok((select revenue from public.business_financials where fiscal_year = 2025) = 900000, 'buyer edit changed nothing');

  -- The seller sees their numbers but cannot change them after approval.
  perform tests.login('00000000-0000-0000-0000-00000000a003');
  perform tests.ok((select count(*) from public.business_financials) = 2, 'seller reads own P&L');
  update public.business_financials set revenue = 1 where fiscal_year = 2025;
  perform tests.ok((select revenue from public.business_financials where fiscal_year = 2025) = 900000, 'approved numbers are frozen');

  -- A new business goes through the seller flow.
  perform tests.login('00000000-0000-0000-0000-00000000a008');
  insert into public.listings (kind, owner_id, created_by, title, price, price_period, sector, city, lat, lng, attributes)
  values ('business_sale', auth.uid(), auth.uid(), 'Gimnasio con 600 socios en Naco', 180000, 'total', 'Naco', 'Santo Domingo', 18.479, -69.926,
          '{"business_sector":"Gimnasio","established_year":2016,"employees":9}')
  returning id into v_biz;
  for i in 1..5 loop
    insert into public.listing_media (listing_id, storage_path, position) values (v_biz, 'listings/' || v_biz || '/' || i || '.jpg', i);
  end loop;
  perform tests.throws(format($q$select public.submit_listing(%L, 'owner', '{"due_diligence_days":30}', true)$q$, v_biz),
                       'missing_terms: reason_for_sale, real_estate, seller_financing, training_weeks, inventory_included', 'business terms are required');
  perform tests.throws(format($q$select public.submit_listing(%L, 'owner', '{"due_diligence_days":30,"reason_for_sale":"Me mudo","real_estate":"leased","seller_financing":true,"training_weeks":4,"inventory_included":true}', true)$q$, v_biz),
                       'missing_terms: lease_years_left', 'a leased location needs the years left on the lease');
  perform tests.throws(format($q$select public.submit_listing(%L, 'owner', '{"due_diligence_days":30,"reason_for_sale":"Me mudo","real_estate":"leased","lease_years_left":4,"seller_financing":true,"training_weeks":4,"inventory_included":true}', true)$q$, v_biz),
                       'financials_required', 'needs at least one full year of P&L');
  insert into public.business_financials (listing_id, fiscal_year, revenue, cogs, payroll, rent, utilities, other_opex, owner_comp)
  values (v_biz, 2025, 240000, 0, 72000, 36000, 18000, 30000, 24000);
  perform tests.ok(public.submit_listing(v_biz, 'owner', '{"due_diligence_days":30,"reason_for_sale":"Me mudo","real_estate":"leased","lease_years_left":4,"seller_financing":true,"training_weeks":4,"inventory_included":true}', true) = 'in_review',
                   'complete business listing goes to review');
  perform tests.ok((select cash_flow from public.business_teaser(v_biz)) = 84000, 'seller previews the teaser before approval');

  -- Homes do not carry a P&L.
  insert into public.listings (kind, owner_id, created_by, title, price, price_period, sector)
  values ('sale', auth.uid(), auth.uid(), 'Apartamento en Gazcue', 120000, 'total', 'Gazcue') returning id into v_home;
  perform tests.throws(format($q$insert into public.business_financials (listing_id, fiscal_year, revenue) values (%L, 2025, 1000)$q$, v_home),
                       'financials_for_business_or_commercial_only', 'P&L only for businesses and commercial sales');

  perform tests.as_anon();
  perform tests.ok((select cash_flow from public.business_teaser(v_biz)) = 84000, 'teaser is public as soon as the business is listed');
end $$;
rollback;
