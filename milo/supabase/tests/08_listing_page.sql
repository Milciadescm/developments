begin;
do $$
declare
  v_tour uuid;
  v_conv uuid;
  v_slot timestamptz := date_trunc('hour', now()) + interval '2 days 14 hours 30 minutes';
  v_cost record;
begin
  -- Price history
  perform tests.as_anon();
  perform tests.ok((select count(*) from public.listing_price_events where listing_id = '00000000-0000-0000-0000-0000000c0001' and event = 'listed') = 1,
                   'publishing records a "listed" event');
  perform tests.login('00000000-0000-0000-0000-00000000a001');
  update public.listings set price = 239000 where id = '00000000-0000-0000-0000-0000000c0001';
  perform tests.ok(exists (select 1 from public.listing_price_events where listing_id = '00000000-0000-0000-0000-0000000c0001'
                           and event = 'price_change' and price = 239000), 'price drop recorded');
  perform tests.throws($q$insert into public.listing_price_events (listing_id, event, price, currency) values ('00000000-0000-0000-0000-0000000c0001', 'listed', 1, 'USD')$q$,
                       'permission denied', 'apps cannot fake price history');
  update public.listings set price = 245000 where id = '00000000-0000-0000-0000-0000000c0001';

  -- Similar and nearby
  perform tests.as_anon();
  perform tests.ok((select array_agg(id) from public.similar_listings('00000000-0000-0000-0000-0000000c0001'))
                   = array['00000000-0000-0000-0000-0000000c0007'::uuid], 'similar homes: the Naco flat, not the Cap Cana villa');
  perform tests.ok((select id from public.nearby_listings('00000000-0000-0000-0000-0000000c0001') limit 1) = '00000000-0000-0000-0000-0000000c0007',
                   'nearby homes: closest first');

  -- Monthly cost
  select * into v_cost from public.monthly_cost('00000000-0000-0000-0000-0000000c0001', 20, 10.5, 20);
  perform tests.ok(v_cost.principal_interest = public.loan_payment(196000, 10.5, 240), 'loan part uses 80% of the price');
  perform tests.ok(v_cost.maintenance = 180 and v_cost.ipi > 0 and v_cost.total > v_cost.principal_interest, 'cost adds IPI and maintenance');
  perform tests.throws($q$select * from public.monthly_cost('00000000-0000-0000-0000-0000000c0003')$q$,
                       'listing_not_for_sale', 'no mortgage maths on rentals');

  -- Visit request
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform tests.throws(format($q$select public.request_tour('00000000-0000-0000-0000-0000000c0001', array[%L::timestamptz])$q$, v_slot),
                       'brokerage_agreement_required', 'visit needs the buyer agreement');
  perform public.accept_brokerage_agreement('buyer');
  perform tests.throws($q$select public.request_tour('00000000-0000-0000-0000-0000000c0001', array[now() + interval '10 minutes'])$q$,
                       'slot_too_soon', 'slots must be at least an hour away');
  v_tour := public.request_tour('00000000-0000-0000-0000-0000000c0001', array[v_slot, v_slot + interval '1 day'], false, 'Voy con mi esposa.');
  select i.conversation_id into v_conv from public.tour_requests t join public.inquiries i on i.id = t.inquiry_id where t.id = v_tour;
  perform tests.ok((select body from public.messages where conversation_id = v_conv order by created_at limit 1) like 'Solicitud de visita:%',
                   'visit request opens a Milo chat');

  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform tests.ok(not exists (select 1 from public.tour_requests where id = v_tour), 'other users cannot see the visit');
  perform tests.throws(format($q$select public.answer_tour(%L, %L)$q$, v_tour, v_slot), 'tour_not_found', 'only the agent can confirm');

  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform tests.throws(format($q$select public.answer_tour(%L, %L)$q$, v_tour, v_slot + interval '5 days'), 'slot_not_offered', 'agent picks one of the proposed slots');
  perform public.answer_tour(v_tour, v_slot);
  perform tests.ok((select status = 'confirmed' and confirmed_at = v_slot from public.tour_requests where id = v_tour), 'agent confirms the visit');
  perform tests.ok((select count(*) from public.messages where conversation_id = v_conv and body like 'Visita confirmada%') = 1, 'confirmation posted in the chat');

  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform public.cancel_tour(v_tour);
  perform tests.ok((select status from public.tour_requests where id = v_tour) = 'cancelled', 'buyer can cancel');
end $$;
rollback;
