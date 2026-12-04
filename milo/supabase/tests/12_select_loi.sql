begin;
update public.listings set free_zone_park = 'Parque de Zona Franca Ejemplo' where id = '00000000-0000-0000-0000-0000000c0004';
do $$
declare
  v_loi uuid;
begin
  -- Milo Select
  perform tests.login('00000000-0000-0000-0000-00000000a002');
  perform tests.throws($q$select public.curate_listing('00000000-0000-0000-0000-0000000c0004', 'free_zone', 'Nave en zona franca')$q$,
                       'curation_team_only', 'owners cannot add themselves to Select');
  perform tests.login('00000000-0000-0000-0000-00000000a009');
  perform tests.throws($q$select public.curate_listing('00000000-0000-0000-0000-0000000c0003', 'commercial', 'x')$q$,
                       'listing_not_eligible', 'residential rentals are not Select');
  perform tests.throws($q$select public.curate_listing('00000000-0000-0000-0000-0000000c0001', 'free_zone', 'x')$q$,
                       'free_zone_park_required', 'free zone needs its park');
  perform public.curate_listing('00000000-0000-0000-0000-0000000c0004', 'free_zone', 'Nave de 2,400 m² con régimen de zona franca');
  perform tests.as_anon();
  perform tests.ok(exists (select 1 from public.select_collection where segment = 'free_zone'), 'visitors see the Select collection');
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform public.sign_nda('00000000-0000-0000-0000-0000000c0004');
  perform tests.ok(exists (select 1 from public.nda_signatures where listing_id = '00000000-0000-0000-0000-0000000c0004'), 'NDA opens the commercial dossier');

  -- Letter of intent instead of a direct purchase
  perform public.accept_brokerage_agreement('buyer');
  perform tests.throws($q$select public.submit_letter_of_intent('00000000-0000-0000-0000-0000000c0003', 900, 'cash')$q$,
                       'listing_not_for_sale', 'rentals take applications, not letters of intent');
  v_loi := public.submit_letter_of_intent('00000000-0000-0000-0000-0000000c0001', 236000, 'bank_mortgage', 30, 10, 'Sujeto a tasación');
  perform tests.throws($q$select public.submit_letter_of_intent('00000000-0000-0000-0000-0000000c0001', 238000, 'cash')$q$,
                       'letter_already_open', 'one open letter per property');
  perform tests.ok(exists (select 1 from public.messages m join public.inquiries i on i.conversation_id = m.conversation_id
                           join public.letters_of_intent l on l.inquiry_id = i.id where l.id = v_loi and m.body like 'Carta de intención no vinculante%'),
                   'letter arrives in the agent chat');
  perform tests.throws(format($q$select public.answer_letter_of_intent(%L, 'accepted')$q$, v_loi), 'letter_not_found', 'buyer cannot accept own letter');

  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform tests.throws(format($q$select public.answer_letter_of_intent(%L, 'countered')$q$, v_loi), 'counter_price_required', 'counteroffer needs a price');
  perform public.answer_letter_of_intent(v_loi, 'countered', 241000);
  perform tests.ok((select status = 'countered' and counter_price = 241000 from public.letters_of_intent where id = v_loi), 'agent counters');
  perform public.answer_letter_of_intent(v_loi, 'accepted');
  perform tests.ok((select status from public.listings where id = '00000000-0000-0000-0000-0000000c0001') = 'active',
                   'accepting a letter sells nothing: due diligence comes next');
  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform tests.ok(not exists (select 1 from public.letters_of_intent where id = v_loi), 'others cannot read the letter');
end $$;
rollback;
