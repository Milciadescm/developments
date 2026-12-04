begin;
do $$
declare
  v_deal uuid;
  v_chk uuid;
  v_doc uuid;
  v_tax uuid;
  v_com uuid;
  v_inv record;
  p text := 'deals/';
  h text := repeat('a', 64);
begin
  -- Title and fee check on the Piantini listing
  perform tests.login('00000000-0000-0000-0000-00000000a001');  -- Ana, listing agent
  v_chk := public.request_title_check('00000000-0000-0000-0000-0000000c0001');
  perform tests.ok(public.request_title_check('00000000-0000-0000-0000-0000000c0001') = v_chk, 'one open check per listing');
  perform tests.throws(format($q$select public.record_title_check(%L, '{}')$q$, v_chk), 'records_team_only', 'agents cannot write registry results');

  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform tests.throws($q$select public.request_title_check('00000000-0000-0000-0000-0000000c0001')$q$, 'not_allowed', 'strangers cannot order checks');

  perform tests.login('00000000-0000-0000-0000-00000000a009');  -- Milo records team
  perform tests.ok(public.record_title_check(v_chk, '{"matricula":"0100012345","registered_holder":"Rafael Núñez","holder_matches_owner":true,
      "encumbrances":[],"ipi_status":"due","ipi_due_amount":1240,"transfer_tax_status":"paid","sources":["registro_titulos","dgii"]}') = 'issues',
      'IPI owed: check shows issues');
  perform tests.ok((select title_verified_at is null from public.listings where id = '00000000-0000-0000-0000-0000000c0001'), 'no badge while taxes are owed');
  perform tests.ok(public.record_title_check(v_chk, '{"registered_holder":"Rafael Núñez","holder_matches_owner":true,"encumbrances":[],
      "ipi_status":"paid","transfer_tax_status":"paid","sources":["registro_titulos","dgii"]}') = 'clear', 'paid up and owner matches: clear');
  perform tests.ok((select title_verified_at is not null from public.listings where id = '00000000-0000-0000-0000-0000000c0001'), 'badge turned on');
  perform tests.as_anon();
  perform tests.ok((select taxes_up_to_date and not has_encumbrances from public.title_summary('00000000-0000-0000-0000-0000000c0001')), 'buyers see a summary');
  perform tests.throws($q$select 1 from public.title_checks$q$, 'permission denied', 'signed-out visitors cannot read registry details');
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform tests.ok(not exists (select 1 from public.title_checks), 'buyers do not see registry details');

  -- Agent opens the deal, closes outside Milo, uploads the record and reports
  perform tests.login('00000000-0000-0000-0000-00000000a001');
  v_deal := public.open_deal('00000000-0000-0000-0000-0000000c0001', '00000000-0000-0000-0000-00000000a006', 'agent_listing', 240000);
  p := p || v_deal::text || '/';
  perform tests.throws(format($q$select public.report_deal_closed(%L, 238000, current_date, 'Lic. Pérez')$q$, v_deal),
                       'missing_documents', 'cannot report without the contract and notary act');
  perform tests.throws(format($q$select public.add_deal_document(%L, 'contrato_venta', 'Contrato', 'deals/otro/x.pdf', %L)$q$, v_deal, h),
                       'wrong_storage_path', 'files must sit in the deal folder');
  v_doc := public.add_deal_document(v_deal, 'contrato_venta', 'Contrato de venta', p || 'contrato.pdf', h);
  perform public.add_deal_document(v_deal, 'acto_notarial', 'Acto notarial', p || 'acto.pdf', repeat('b', 64));
  perform public.add_deal_document(v_deal, 'cedula_pasaporte', 'Cédula y pasaporte', p || 'ids.pdf', repeat('c', 64));
  perform tests.throws(format($q$delete from public.deal_documents where id = %L$q$, v_doc), 'permission denied', 'documents cannot be deleted');
  v_doc := public.add_deal_document(v_deal, 'contrato_venta', 'Contrato corregido', p || 'contrato-v2.pdf', repeat('d', 64), v_doc);
  perform tests.ok((select version from public.deal_documents where id = v_doc) = 2, 'corrections are new versions');

  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform tests.throws(format($q$select public.report_deal_closed(%L, 238000, current_date, 'Lic. Pérez')$q$, v_deal),
                       'agent_reports_closing', 'the agent reports the closing, not the buyer');
  perform tests.ok((select count(*) from public.deal_documents where deal_id = v_deal) = 4, 'buyer sees the record');
  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform tests.ok(not exists (select 1 from public.deal_documents where deal_id = v_deal), 'outsiders do not');

  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform public.report_deal_closed(v_deal, 238000, current_date, 'Lic. Pérez');
  perform tests.ok((select amount from public.deal_fees where deal_id = v_deal and fee = 'buyer_commission') = 5950, 'buyer owes 2.5% = 5,950');
  perform tests.ok((select amount from public.deal_fees where deal_id = v_deal and fee = 'transfer_tax') = 7140, 'transfer tax 3% = 7,140');

  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform tests.throws(format($q$select public.verify_closing(%L, true)$q$, v_deal), 'missing_documents', 'verify needs tax receipt and commission proof');

  perform tests.login('00000000-0000-0000-0000-00000000a001');
  v_tax := public.add_deal_document(v_deal, 'recibo_transferencia', 'Recibo DGII', p || 'dgii.pdf', repeat('e', 64));
  v_com := public.add_deal_document(v_deal, 'comprobante_comision', 'Transferencias de comisión', p || 'comision.pdf', repeat('f', 64));
  perform tests.throws(format($q$select public.mark_fee_paid(%L, 'transfer_tax', %L)$q$, v_deal, v_com), 'wrong_evidence_type', 'receipt must match the fee');
  perform public.mark_fee_paid(v_deal, 'transfer_tax', v_tax);
  perform public.mark_fee_paid(v_deal, 'buyer_commission', v_com);

  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform tests.throws(format($q$select public.verify_closing(%L, true)$q$, v_deal), 'fees_not_collected', 'all fees collected before verification');
  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform public.mark_fee_paid(v_deal, 'owner_commission', v_com);
  perform tests.throws(format($q$select public.verify_closing(%L, true)$q$, v_deal), 'closing_desk_only', 'agent cannot self-verify');

  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform public.verify_closing(v_deal, true, 'Documentos conformes');
  select * into v_inv from public.commission_invoices where deal_id = v_deal;
  perform tests.ok(v_inv.amount = 3570 and v_inv.payer_id = '00000000-0000-0000-0000-00000000a001', 'Ana billed Milo''s 1.5% = 3,570');
  perform tests.ok((select amount from public.deal_commissions where deal_id = v_deal and party = 'listing_agent') = 8330, 'agent keeps 3.5% = 8,330');
  perform tests.ok((select stage from public.deals where id = v_deal) = 'closed', 'deal closed');
  perform tests.ok((select status from public.listings where id = '00000000-0000-0000-0000-0000000c0001') = 'closed', 'listing closed');
  perform public.mark_invoice_paid(v_inv.id, 'TRF-889');
  perform tests.ok((select status from public.commission_invoices where id = v_inv.id) = 'paid', 'invoice paid');
end $$;
rollback;
