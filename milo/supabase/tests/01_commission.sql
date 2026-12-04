begin;
do $$
declare
  s record;
  v_sum numeric;
begin
  for s in select unnest(enum_range(null::public.deal_scenario)) as sc loop
    select sum(amount) into v_sum from public.commission_split(s.sc, 240000) where party not in ('buyer_pays', 'owner_pays');
    perform tests.ok(v_sum = 12000, format('%s: parts add up to 5%% of US$240,000', s.sc));
    select sum(amount) into v_sum from public.commission_split(s.sc, 123456.78) where party not in ('buyer_pays', 'owner_pays');
    perform tests.ok(v_sum = round(123456.78 * 0.05, 2), format('%s: rounding still adds up', s.sc));
    select sum(amount) into v_sum from public.commission_split(s.sc, 123456.78) where party in ('buyer_pays', 'owner_pays');
    perform tests.ok(v_sum = round(123456.78 * 0.05, 2), format('%s: buyer + owner pay the 5%%', s.sc));
  end loop;
  perform tests.ok((select amount from public.commission_split('agent_listing', 240000) where party = 'listing_agent') = 8400, 'agent_listing: agent gets 3.5%');
  perform tests.ok((select amount from public.commission_split('agent_listing', 240000) where party = 'platform') = 3600, 'agent_listing: Milo gets 1.5%');
  perform tests.ok((select amount from public.commission_split('owner_direct', 240000) where party = 'platform') = 12000, 'owner_direct: Milo gets 5%');
  perform tests.ok((select amount from public.commission_split('platform_referral', 240000) where party = 'buyer_agent') = 7200, 'referral: agent gets 3%');
  perform tests.ok((select amount from public.commission_split('co_broker', 240000) where party = 'buyer_pays') = 6000, 'buyer pays 2.5%');
  perform tests.ok(public.loan_payment(45000, 18, 12) = 4125.60, 'loan payment matches the prototype chat (US$4,126)');
  perform tests.throws($q$select * from public.commission_split('owner_direct', 0)$q$, 'invalid_price', 'zero price rejected');
end $$;
rollback;
