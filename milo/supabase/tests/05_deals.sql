begin;
do $$
declare
  v_deal uuid;
begin
  perform tests.login('00000000-0000-0000-0000-00000000a001');
  v_deal := public.open_deal('00000000-0000-0000-0000-0000000c0001', '00000000-0000-0000-0000-00000000a006', 'agent_listing', 240000);
  perform tests.ok((select status from public.listings where id = '00000000-0000-0000-0000-0000000c0001') = 'under_offer', 'listing goes under offer');
  perform tests.throws(format($q$select public.advance_deal(%L, 'closed')$q$, v_deal), 'invalid_stage_order', 'stages cannot be skipped');
  perform public.advance_deal(v_deal, 'title_check');
  perform public.advance_deal(v_deal, 'promise_signed');
  perform tests.throws(format($q$select public.advance_deal(%L, 'escrow_funded')$q$, v_deal), 'escrow_deposit_required', 'escrow needs the deposit on record');
  perform tests.throws($q$update public.listings set title_verified_at = null where id = '00000000-0000-0000-0000-0000000c0001'$q$,
                       'title_verification_is_set_by_milo', 'agents cannot change title verification');

  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform tests.ok(exists (select 1 from public.deals where id = v_deal), 'buyer sees own deal');
  perform tests.throws(format($q$select public.advance_deal(%L, 'escrow_funded')$q$, v_deal), 'not_allowed', 'buyer cannot move the deal');
  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform tests.ok(not exists (select 1 from public.deals where id = v_deal), 'outsider cannot see the deal');

  perform tests.as_system();
  insert into public.escrow_transactions (deal_id, kind, amount, bank_reference) values (v_deal, 'deposit', 48000, 'FID-0001');
  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform public.advance_deal(v_deal, 'escrow_funded');
  perform public.advance_deal(v_deal, 'notary_signed');
  perform tests.throws(format($q$select public.advance_deal(%L, 'closed')$q$, v_deal), 'closing_desk_only', 'only the closing desk closes');

  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform public.advance_deal(v_deal, 'closed', 'Firmado ante notario');
  perform tests.ok((select amount from public.deal_commissions where deal_id = v_deal and party = 'listing_agent') = 8400, 'agent earns 3.5% = 8,400');
  perform tests.ok((select amount from public.deal_commissions where deal_id = v_deal and party = 'platform') = 3600, 'Milo earns 1.5% = 3,600');
  perform tests.ok((select amount from public.escrow_transactions where deal_id = v_deal and kind = 'commission_withhold') = 12000, '5% withheld from escrow');
  perform tests.ok((select status from public.listings where id = '00000000-0000-0000-0000-0000000c0001') = 'closed', 'listing closed');

  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform tests.ok((select count(*) from public.deal_commissions where deal_id = v_deal) = 1, 'agent sees only own commission line');
end $$;
rollback;
