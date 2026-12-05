begin;
insert into auth.users (id, email) values ('00000000-0000-0000-0000-0000000000f4', 'agentepro@example.com'),
                                          ('00000000-0000-0000-0000-0000000000f5', 'prestamistapro@example.com');
do $$
declare
  v_app uuid;
  v_org uuid;
  v_wallet uuid;
  v_listing uuid;
begin
  -- Agent picks Premium; the empty wallet keeps Agente Pro paused until the first top-up.
  perform tests.login('00000000-0000-0000-0000-0000000000f4');
  perform public.register_customer('Luis Peña', 'agentepro@example.com');
  v_app := public.apply_as_partner('agent', 'agent_standard', '{"zones":["Naco"],"premium":true}', true);
  perform tests.ok((select premium from public.partner_applications where id = v_app), 'application records the Premium choice');
  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform public.review_partner_application(v_app, true);
  perform tests.as_system();
  select id into v_wallet from public.wallets where owner_user_id = '00000000-0000-0000-0000-0000000000f4';
  perform tests.ok((select status from public.subscriptions where wallet_id = v_wallet and product_code = 'agent_pro') = 'paused',
                   'Agente Pro starts paused when the wallet is empty');
  perform public.record_topup(v_wallet, 20, 'pay_pro_1');
  perform public.resume_paused_subscriptions(v_wallet);  -- what confirm_payment does after a top-up
  perform tests.ok((select status from public.subscriptions where wallet_id = v_wallet and product_code = 'agent_pro') = 'active',
                   'Agente Pro resumes after the top-up');

  -- Lender picks Premium: Prestamista Pro lands on the lender organization's wallet.
  perform tests.login('00000000-0000-0000-0000-0000000000f5');
  perform public.register_customer('Crédito Ágil', 'prestamistapro@example.com');
  v_app := public.apply_as_partner('lender', 'lender_amount', '{"legal_name":"Crédito Ágil SRL","max_amount":50000,"premium":true}', true);
  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform public.review_partner_application(v_app, true);
  perform tests.as_system();
  select org_id into v_org from public.partner_applications where id = v_app;
  perform tests.ok(exists (select 1 from public.subscriptions s join public.wallets w on w.id = s.wallet_id
                           where w.owner_org_id = v_org and s.product_code = 'lender_pro'), 'Prestamista Pro billed to the lender org');

  -- Standard plan: no subscription at all; Milo's fee comes out of each deal.
  perform tests.ok(not exists (select 1 from public.subscriptions s join public.wallets w on w.id = s.wallet_id
                               where w.owner_user_id = '00000000-0000-0000-0000-0000000000f2'), 'standard agent pays no subscription');

  -- Documents after publishing: only someone who manages the listing can file papers against it.
  perform tests.login('00000000-0000-0000-0000-00000000a008');
  insert into public.listings (kind, owner_id, created_by, title, price, price_period, sector)
  values ('sale', auth.uid(), auth.uid(), 'Apartamento en Bella Vista', 210000, 'total', 'Bella Vista') returning id into v_listing;
  insert into public.verification_documents (user_id, listing_id, doc_type, storage_path)
  values (auth.uid(), v_listing, 'certificado_titulo', 'listings/' || v_listing || '/certificado_titulo.pdf');
  perform tests.ok((select count(*) from public.verification_documents where listing_id = v_listing) = 1, 'owner files the title certificate');
  perform tests.login('00000000-0000-0000-0000-0000000000f4');
  perform tests.throws(format($q$insert into public.verification_documents (user_id, listing_id, doc_type, storage_path)
                                 values (auth.uid(), %L, 'cedula', 'x')$q$, v_listing), 'row-level security', 'strangers cannot file papers on a listing');
end $$;
rollback;
