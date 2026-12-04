begin;
do $$
declare
  v_pi uuid;
  v_pi2 uuid;
  v_org_pi uuid;
  v_before numeric;
begin
  perform tests.login('00000000-0000-0000-0000-00000000a001');  -- Ana
  perform tests.ok((select count(*) from public.payment_methods) = 3, 'Azul, CardNET and Binance Pay offered');
  perform tests.throws($q$select public.create_topup_intent(5, 'azul')$q$, 'amount_out_of_range', 'minimum top-up enforced');
  perform tests.throws($q$select public.create_topup_intent(10, 'binance_pay')$q$, 'amount_out_of_range', 'crypto minimum is higher');
  v_pi := public.create_topup_intent(50, 'azul');
  v_pi2 := public.create_topup_intent(100, 'binance_pay');
  perform tests.throws(format($q$select public.confirm_payment('azul', 'X', true, 1, 'DOP', '{}')$q$),
                       'permission denied', 'apps cannot confirm their own payments');
  perform tests.throws(format($q$update public.payment_intents set status = 'paid' where id = %L$q$, v_pi),
                       'permission denied', 'apps cannot mark a payment paid');

  -- Laura cannot see Ana's payments
  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform tests.ok(not exists (select 1 from public.payment_intents where id = v_pi), 'payments are private');
  perform tests.throws($q$select public.create_topup_intent(100, 'azul', '00000000-0000-0000-0000-0000000b0001')$q$,
                       'not_org_admin', 'only org admins top up an org wallet');

  -- processor side (service role)
  perform tests.as_system();
  select balance into v_before from public.wallets where owner_user_id = '00000000-0000-0000-0000-00000000a001';
  perform public.attach_checkout(v_pi, 'AZ-1001', 'https://pagos.example/azul', 3150, 63);
  perform tests.ok(public.confirm_payment('azul', 'AZ-1001', true, 3000, 'DOP', '{}') = 'amount_mismatch', 'wrong charged amount is held for review');
  perform tests.ok((select balance from public.wallets where owner_user_id = '00000000-0000-0000-0000-00000000a001') = v_before, 'nothing credited on mismatch');

  perform public.attach_checkout(v_pi2, 'BN-77', 'https://pay.example/binance', 0.00105, 0.0000105);
  perform tests.ok(public.confirm_payment('binance_pay', 'BN-77', true, 0.00105, 'BTC', '{"bizStatus":"PAY_SUCCESS"}') = 'paid', 'BTC payment credits the wallet');
  perform tests.ok((select balance from public.wallets where owner_user_id = '00000000-0000-0000-0000-00000000a001') = v_before + 100, 'credited US$ 100, the amount chosen');
  perform tests.ok(public.confirm_payment('binance_pay', 'BN-77', true, 0.00105, 'BTC', '{}') = 'already_paid', 'webhook retry does not double-credit');
  perform tests.ok((select balance from public.wallets where owner_user_id = '00000000-0000-0000-0000-00000000a001') = v_before + 100, 'balance unchanged after retry');

  -- bank admin tops up the bank wallet with CardNET; a paused product resumes
  perform tests.login('00000000-0000-0000-0000-00000000a004');
  v_org_pi := public.create_topup_intent(500, 'cardnet', '00000000-0000-0000-0000-0000000b0001');
  perform tests.as_system();
  perform public.attach_checkout(v_org_pi, 'CN-SESS-9', 'https://pagos.example/cardnet', 31500, 63);
  perform tests.ok(public.confirm_payment('cardnet', 'CN-SESS-9', true, 31500, 'DOP', '{}') = 'paid', 'CardNET payment credits the org wallet');
  perform tests.ok((select status from public.payment_intents where id = v_org_pi) = 'paid', 'intent marked paid');
end $$;
rollback;
