begin;
do $$
declare
  v_wallet uuid;
  r record;
  v_balance numeric;
begin
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform tests.throws($q$insert into public.wallet_ledger (wallet_id, entry_type, amount, balance_after) select id, 'topup', 1000, 1000 from public.wallets limit 1$q$,
                       'permission denied', 'apps cannot write the ledger');
  perform tests.throws($q$update public.wallets set balance = 1000000$q$, 'permission denied', 'apps cannot change balances');
  perform tests.throws($q$select public.run_daily_billing()$q$, 'permission denied', 'apps cannot run billing');
  perform tests.throws($q$select public.record_topup(gen_random_uuid(), 10, 'x')$q$, 'permission denied', 'apps cannot fake a top-up');
  perform tests.throws($q$select public.subscribe('agent_pro')$q$, 'product_not_for_role', 'buyers cannot buy Agente Pro');
  perform tests.ok((select count(*) from public.wallet_ledger) = 0, 'buyer sees no other wallet''s ledger');

  -- Ana: balance 42.50, three daily products already active (6.50 a day)
  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform tests.throws($q$select public.subscribe('zone_share')$q$, 'zone_required', 'zone share needs a sector');
  perform public.subscribe('zone_share', null, 'Naco');
  select balance into v_balance from public.wallets where owner_user_id = auth.uid();
  perform tests.ok(v_balance = 39.50, 'subscribing charges today immediately');

  -- System: run billing for tomorrow twice, then until money runs out
  perform tests.as_system();
  select id into v_wallet from public.wallets where owner_user_id = '00000000-0000-0000-0000-00000000a001';
  select * into r from public.run_daily_billing(current_date + 1);
  perform tests.ok(r.charged = 4 and r.paused = 0, 'daily run charges 4 subscriptions');
  select * into r from public.run_daily_billing(current_date + 1);
  perform tests.ok(r.charged = 0 and r.skipped = 4, 're-running the same day charges nothing');
  perform tests.ok((select balance from public.wallets where id = v_wallet) = 31.50, 'balance 39.50 - 8.00 = 31.50');
  for i in 2..5 loop perform public.run_daily_billing(current_date + i); end loop;
  perform tests.ok((select balance from public.wallets where id = v_wallet) >= 0, 'balance never goes negative');
  perform tests.ok(exists (select 1 from public.subscriptions where wallet_id = v_wallet and status = 'paused' and paused_reason = 'insufficient_funds'),
                   'subscriptions pause when the wallet is empty');
  perform public.record_topup(v_wallet, 50, 'pay_123');
  perform tests.ok(public.record_topup(v_wallet, 50, 'pay_123') is null, 'webhook retry does not double-credit');
  perform tests.ok(public.resume_paused_subscriptions(v_wallet) > 0, 'top-up resumes paused products');
  perform tests.throws($q$delete from public.wallet_ledger$q$, 'append_only', 'ledger cannot be edited');
end $$;
rollback;
