begin;
do $$
declare
  v_stay uuid;
  v_sale uuid;
  r jsonb;
begin
  perform tests.login('00000000-0000-0000-0000-00000000a008');
  insert into public.listings (kind, owner_id, created_by, title, price, price_period, sector)
  values ('short_term_rent', auth.uid(), auth.uid(), 'Estudio frente al mar en Juan Dolio', 95, 'night', 'Juan Dolio') returning id into v_stay;
  insert into public.listings (kind, owner_id, created_by, title, price, price_period, sector)
  values ('sale', auth.uid(), auth.uid(), 'Casa en Cerros de Gurabo', 310000, 'total', 'Cerros de Gurabo') returning id into v_sale;

  r := public.set_listing_promotions(v_stay, '[{"code":"new_listing","pct":20},{"code":"weekly","pct":10}]');
  perform tests.ok(jsonb_array_length(r) = 2 and (r -> 0 ->> 'since') = current_date::text, 'short stay runs a new-listing and a weekly discount');
  perform tests.throws(format($q$select public.set_listing_promotions(%L, '[{"code":"new_listing","pct":50}]')$q$, v_stay),
                       'promotion_out_of_range', 'new-listing discount tops out at 30%');
  perform tests.throws(format($q$select public.set_listing_promotions(%L, '[{"code":"first_month","pct":50}]')$q$, v_stay),
                       'promotion_not_for_listing', 'first-month discount is for long rentals');
  perform tests.throws(format($q$select public.set_listing_promotions(%L, '[{"code":"weekly","pct":10},{"code":"weekly","pct":15}]')$q$, v_stay),
                       'promotion_repeated', 'one of each promotion');

  perform public.set_listing_promotions(v_sale, '[{"code":"launch_price","pct":5},{"code":"closing_costs","pct":2}]');
  perform tests.ok((select jsonb_array_length(promotions) from public.listings where id = v_sale) = 2, 'sale runs a launch price and a closing-cost contribution');
  perform public.set_listing_promotions(v_sale, '[]');
  perform tests.ok((select promotions from public.listings where id = v_sale) = '[]'::jsonb, 'owner turns promotions off');

  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform tests.throws(format($q$select public.set_listing_promotions(%L, '[]')$q$, v_sale), 'listing_not_found', 'only the listing''s managers set promotions');
end $$;
rollback;
