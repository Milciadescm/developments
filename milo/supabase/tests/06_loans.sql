begin;
do $$
declare
  v_app uuid;
  v_before numeric;
begin
  select balance into v_before from public.wallets where owner_org_id = '00000000-0000-0000-0000-0000000b0001';
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  v_app := public.apply_for_loan('00000000-0000-0000-0000-0000000d0001', 192000, 240, '00000000-0000-0000-0000-0000000c0001');
  perform tests.throws($q$select public.apply_for_loan('00000000-0000-0000-0000-0000000d0001', 900000, 240)$q$, 'outside_offer_limits', 'amount above offer is refused');

  perform tests.login('00000000-0000-0000-0000-00000000a004');
  perform tests.ok(exists (select 1 from public.loan_applications where id = v_app), 'bank sees the application');
  perform tests.ok((select balance from public.wallets where owner_org_id = '00000000-0000-0000-0000-0000000b0001') = v_before - 22, 'bank billed US$22 for the lead');
  perform tests.ok(exists (select 1 from public.messages m join public.loan_applications a on a.conversation_id = m.conversation_id where a.id = v_app),
                   'application opens a chat with the bank');
  update public.loan_applications set status = 'reviewing' where id = v_app;

  perform tests.login('00000000-0000-0000-0000-00000000a005');
  perform tests.ok(not exists (select 1 from public.loan_applications where id = v_app), 'other lenders cannot see it');

  -- lender cap is 2 a day
  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform public.apply_for_loan('00000000-0000-0000-0000-0000000d0002', 10000, 12);
  perform public.apply_for_loan('00000000-0000-0000-0000-0000000d0002', 12000, 12);
  perform tests.throws($q$select public.apply_for_loan('00000000-0000-0000-0000-0000000d0002', 8000, 12)$q$, 'lender_daily_cap_reached', 'daily lead cap enforced');
end $$;
rollback;
