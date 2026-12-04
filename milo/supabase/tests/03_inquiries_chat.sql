begin;
do $$
declare
  v_inq uuid;
  v_conv uuid;
begin
  -- Carlos (buyer) asks about Ana's Piantini listing
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform tests.throws($q$select public.create_inquiry('00000000-0000-0000-0000-0000000c0001', 'Oferta', 'Hola')$q$,
                       'brokerage_agreement_required', 'inquiry needs the buyer agreement first');
  perform public.accept_brokerage_agreement('buyer');
  v_inq := public.create_inquiry('00000000-0000-0000-0000-0000000c0001', 'Oferta', '¿Aceptan US$ 240,000?');
  select conversation_id into v_conv from public.inquiries where id = v_inq;
  perform tests.ok((select protected_until from public.inquiries where id = v_inq) > current_date + 360, 'introduction protected for 12 months');
  perform tests.ok((select count(*) from public.messages where conversation_id = v_conv) = 1, 'first message posted');

  -- Ana sees it and replies
  perform tests.login('00000000-0000-0000-0000-00000000a001');
  perform tests.ok(exists (select 1 from public.inquiries where id = v_inq and status = 'new'), 'agent sees the new inquiry');
  insert into public.messages (conversation_id, sender_id, body) values (v_conv, auth.uid(), 'El dueño acepta.');
  perform tests.ok((select status from public.inquiries where id = v_inq) = 'answered', 'reply marks inquiry answered');
  perform tests.throws(format($q$insert into public.messages (conversation_id, sender_id, body) values (%L, '00000000-0000-0000-0000-00000000a006', 'fake')$q$, v_conv),
                       'row-level security', 'cannot send as someone else');

  -- Laura is not in this chat
  perform tests.login('00000000-0000-0000-0000-00000000a007');
  perform tests.ok(not exists (select 1 from public.inquiries where id = v_inq), 'outsider cannot see the inquiry');
  perform tests.ok(not exists (select 1 from public.messages where conversation_id = v_conv), 'outsider cannot read the chat');
  perform tests.throws(format($q$insert into public.messages (conversation_id, sender_id, body) values (%L, auth.uid(), 'hola')$q$, v_conv),
                       'row-level security', 'outsider cannot post into the chat');
  perform tests.ok((select count(*) from public.profile_contacts where user_id = '00000000-0000-0000-0000-00000000a001') = 0,
                   'agent phone stays hidden; contact goes through chat');

  -- Organization listing: every member of Grupo Ejemplo joins the chat
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  v_inq := public.create_inquiry('00000000-0000-0000-0000-0000000c0004', 'Nave', '¿Disponible en marzo?');
  perform tests.login('00000000-0000-0000-0000-00000000a002');
  perform tests.ok(exists (select 1 from public.inquiries where id = v_inq), 'company member sees org inquiry');
end $$;
rollback;
