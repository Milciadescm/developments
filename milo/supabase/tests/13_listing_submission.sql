begin;
do $$
declare
  v_sale uuid;
  v_rent uuid;
  i int;
begin
  perform tests.login('00000000-0000-0000-0000-00000000a008');  -- Rafael, owner
  perform tests.throws($q$insert into public.listings (kind, status, owner_id, created_by, title, price, price_period)
                          values ('sale', 'active', auth.uid(), auth.uid(), 'Directo a publicado', 100000, 'total')$q$,
                       'row-level security', 'new listings start as drafts');
  insert into public.listings (kind, owner_id, created_by, title, price, price_period, sector, city, lat, lng, bedrooms, bathrooms, area_m2)
  values ('sale', auth.uid(), auth.uid(), 'Casa de 3 habitaciones en Arroyo Hondo', 285000, 'total', 'Arroyo Hondo', 'Santo Domingo', 18.49, -69.95, 3, 2.5, 220)
  returning id into v_sale;
  perform tests.throws(format($q$update public.listings set status = 'active' where id = %L$q$, v_sale), 'listing_needs_review', 'cannot go live without review');
  perform tests.throws(format($q$select public.submit_listing(%L, 'owner', '{"financing":["cash"],"earnest_pct":10,"due_diligence_days":30}', true)$q$, v_sale),
                       'five_photos_required', 'needs at least five photos');
  for i in 1..5 loop
    insert into public.listing_media (listing_id, storage_path, position) values (v_sale, 'listings/' || v_sale || '/' || i || '.jpg', i);
  end loop;
  perform tests.throws(format($q$select public.submit_listing(%L, 'owner', '{"financing":["cash"]}', true)$q$, v_sale),
                       'missing_terms: earnest_pct, due_diligence_days', 'sale terms must be complete');
  perform tests.throws(format($q$select public.submit_listing(%L, 'owner', '{"financing":["cash"],"earnest_pct":10,"due_diligence_days":30}', false)$q$, v_sale),
                       'sworn_statement_required', 'sworn statement of title required');
  perform tests.throws(format($q$select public.submit_listing(%L, 'authorized_agent', '{"financing":["cash"],"earnest_pct":10,"due_diligence_days":30}', true)$q$, v_sale),
                       'verified_agent_required', 'owner cannot claim to be the agent');
  perform tests.ok(public.submit_listing(v_sale, 'owner', '{"financing":["cash","bank_mortgage"],"earnest_pct":10,"due_diligence_days":30,"negotiable":true}', true) = 'in_review',
                   'complete sale goes to review');
  perform tests.ok(exists (select 1 from public.title_checks where listing_id = v_sale and status = 'requested'), 'submitting a sale orders the title check');
  perform tests.throws(format($q$update public.listings set review_status = 'approved' where id = %L$q$, v_sale), 'review_is_set_by_milo', 'owner cannot approve');

  -- long-term rental terms
  insert into public.listings (kind, owner_id, created_by, title, price, price_period, sector, lat, lng)
  values ('long_term_rent', auth.uid(), auth.uid(), 'Apartamento amueblado en Serrallés', 1200, 'month', 'Serrallés', 18.47, -69.94)
  returning id into v_rent;
  for i in 1..5 loop
    insert into public.listing_media (listing_id, storage_path, position) values (v_rent, 'listings/' || v_rent || '/' || i || '.jpg', i);
  end loop;
  perform tests.throws(format($q$select public.submit_listing(%L, 'owner', '{"deposit_months":2}', true)$q$, v_rent),
                       'missing_terms: min_term_months, annual_increase', 'rent needs term and increase rule');
  perform public.submit_listing(v_rent, 'owner', '{"deposit_months":2,"min_term_months":12,"annual_increase":"ipc","furnished":true,"pets":false}', true);
  perform tests.ok(not exists (select 1 from public.title_checks where listing_id = v_rent), 'rentals do not order a title check');

  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform public.review_listing(v_sale, true);
  perform tests.as_anon();
  perform tests.ok(exists (select 1 from public.listings where id = v_sale), 'approved listing is public');
  perform tests.ok(exists (select 1 from public.listings where id = v_rent), 'a submitted listing is public right away, review runs in parallel');
  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform public.review_listing(v_rent, false, 'Fotos borrosas');
  perform tests.as_anon();
  perform tests.ok(not exists (select 1 from public.listings where id = v_rent), 'asking for changes takes the listing down');
end $$;
rollback;
