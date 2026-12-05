begin;
insert into auth.users (id, email) values ('00000000-0000-0000-0000-0000000000f2', 'cliente@example.com'),
                                          ('00000000-0000-0000-0000-0000000000f3', 'prestamista@example.com');
do $$
declare
  v_agent uuid;
  v_lender uuid;
  v_org uuid;
  v_loan uuid;
  v_inv uuid;
begin
  -- Everyone signs up as a customer: buyer and renter at once
  perform tests.login('00000000-0000-0000-0000-0000000000f2');
  perform tests.throws($q$select public.apply_as_partner('agent', 'agent_standard', '{"zones":["Naco"]}', true)$q$,
                       'customer_account_required', 'must have a customer account first');
  perform public.register_customer('Paola Reyes', 'cliente@example.com', '+18095550101');
  perform tests.ok((select count(*) from public.user_roles where user_id = auth.uid() and role in ('buyer', 'renter')) = 2,
                   'customer sign-up gives buyer and renter');
  perform tests.throws($q$select public.register_role('Paola Reyes', 'agent')$q$, 'apply_as_partner', 'agent is not self-assigned at sign-up');
  perform tests.ok((select status from public.my_partner_status() where kind = 'agent') = 'available', 'Hazte agente shows as available');

  -- Hazte agente
  perform tests.throws($q$select public.apply_as_partner('agent', 'agent_standard', '{"zones":["Naco"]}', false)$q$,
                       'fee_terms_required', 'must accept the fee terms');
  perform tests.throws($q$select public.apply_as_partner('agent', 'lender_amount', '{"zones":["Naco"]}', true)$q$,
                       'fee_plan_not_available', 'agent cannot pick a lender plan');
  perform tests.throws($q$select public.apply_as_partner('agent', 'agent_standard', '{}', true)$q$, 'zones_required', 'agent names zones');
  v_agent := public.apply_as_partner('agent', 'agent_standard', '{"zones":["Naco","Piantini"],"license_no":"AEI-1234"}', true);
  perform tests.throws($q$select public.apply_as_partner('agent', 'agent_standard', '{"zones":["Naco"]}', true)$q$,
                       'application_already_open', 'one open application at a time');
  perform tests.ok((select status from public.my_partner_status() where kind = 'agent') = 'submitted', 'status shows submitted');
  perform tests.throws(format($q$select public.review_partner_application(%L, true)$q$, v_agent), 'partner_desk_only', 'cannot approve yourself');

  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform public.review_partner_application(v_agent, true, 'Licencia verificada');
  perform tests.login('00000000-0000-0000-0000-0000000000f2');
  perform tests.ok((select status from public.my_partner_status() where kind = 'agent') = 'active', 'approved: agent tools unlocked');
  perform tests.ok(public.has_role('buyer') and public.has_role('agent'), 'still a customer after becoming an agent');

  -- Hazte prestamista
  perform tests.login('00000000-0000-0000-0000-0000000000f3');
  perform public.register_customer('Prestamos Caribe', 'prestamista@example.com');
  perform tests.throws($q$insert into public.organizations (name, kind, created_by) values ('Mi Financiera', 'lender', auth.uid())$q$,
                       'row-level security', 'lenders cannot create their own organization');
  perform tests.throws($q$select public.apply_as_partner('lender', 'lender_amount', '{"legal_name":"X"}', true)$q$,
                       'lender_details_required', 'lender states a maximum amount');
  v_lender := public.apply_as_partner('lender', 'lender_closing_fees',
                '{"legal_name":"Préstamos Caribe SRL","rnc":"1-31-99999-9","lender_type":"empresa","max_amount":80000}', true);
  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform public.review_partner_application(v_lender, true);
  select org_id into v_org from public.partner_applications where id = v_lender;
  perform tests.ok((select fee_plan from public.organizations where id = v_org) = 'lender_closing_fees', 'lender org keeps the chosen fee plan');
  perform tests.ok(exists (select 1 from public.wallets where owner_org_id = v_org), 'lender org has a wallet');
  perform tests.ok(exists (select 1 from public.org_members where org_id = v_org and user_id = '00000000-0000-0000-0000-0000000000f3' and role = 'owner'),
                   'applicant owns the lender org');

  -- Lender fee on disbursement (seed lender: 1% of the amount, minimum US$150)
  perform tests.ok(public.lender_fee('lender_amount', 40000, 0) = 200, '0.5% of a US$40,000 loan');
  perform tests.ok(public.lender_fee('lender_amount', 5000, 0) = 100, 'minimum fee applies');
  perform tests.ok(public.lender_fee('lender_closing_fees', 40000, 1200) = 360, '30% of US$1,200 closing fees');

  perform tests.login('00000000-0000-0000-0000-00000000a007');
  v_loan := public.apply_for_loan('00000000-0000-0000-0000-0000000d0002', 40000, 24);
  perform tests.login('00000000-0000-0000-0000-00000000a005');
  update public.loan_applications set status = 'approved' where id = v_loan;
  perform tests.throws(format($q$update public.loan_applications set status = 'disbursed' where id = %L$q$, v_loan),
                       'use_report_loan_disbursed', 'cannot mark disbursed without the fee');
  perform tests.throws(format($q$update public.loan_applications set amount = 1 where id = %L$q$, v_loan),
                       'permission denied', 'lender cannot edit the amount');
  v_inv := public.report_loan_disbursed(v_loan, 40000, 900);
  perform tests.ok((select amount from public.commission_invoices where id = v_inv) = 200, 'Milo invoices 0.5% of the disbursed loan');
  perform tests.ok((select status from public.loan_applications where id = v_loan) = 'disbursed', 'loan marked disbursed');
  perform tests.throws(format($q$update public.loan_applications set status = 'approved' where id = %L$q$, v_loan),
                       'loan_already_disbursed', 'disbursed loans are final');

  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform tests.ok(not exists (select 1 from public.commission_invoices where id = v_inv), 'borrower does not see the lender invoice');
end $$;
rollback;
