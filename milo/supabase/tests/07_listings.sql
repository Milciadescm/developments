begin;
do $$
declare
  v_id uuid;
begin
  perform tests.as_anon();
  perform tests.ok((select count(*) from public.listings) = 7, 'signed-out visitors see the 7 active listings');
  perform tests.ok((select count(*) from public.listings where search @@ plainto_tsquery('spanish', 'Piantini')) = 1, 'Spanish search finds Piantini');

  perform tests.login('00000000-0000-0000-0000-00000000a001');
  insert into public.listings (kind, status, listing_agent_id, created_by, title, price, price_period, sector)
    values ('sale', 'draft', auth.uid(), auth.uid(), 'Apartamento nuevo en Bávaro', 139000, 'total', 'Bávaro') returning id into v_id;
  perform tests.throws($q$insert into public.listings (kind, created_by, listing_agent_id, title, price, price_period) values ('long_term_rent', auth.uid(), auth.uid(), 'Alquiler mal cargado', 900, 'total')$q$,
                       'rent_period', 'rent must be priced per month');
  perform tests.throws($q$insert into public.listings (kind, created_by, listing_agent_id, title, price, title_verified_at) values ('sale', auth.uid(), auth.uid(), 'Trampa de verificación', 1000, now())$q$,
                       'row-level security', 'cannot self-verify a title on create');

  perform tests.as_anon();
  perform tests.ok(not exists (select 1 from public.listings where id = v_id), 'drafts are private');

  -- data room behind NDA
  perform tests.as_system();
  insert into public.data_room_documents (listing_id, name, section, storage_path)
    values ('00000000-0000-0000-0000-0000000c0005', 'Estados financieros 2025', 'finanzas', 'dataroom/c0005/ef-2025.pdf');
  perform tests.login('00000000-0000-0000-0000-00000000a006');
  perform tests.ok((select count(*) from public.data_room_documents) = 0, 'data room hidden before NDA');
  perform public.sign_nda('00000000-0000-0000-0000-0000000c0005');
  perform tests.ok((select count(*) from public.data_room_documents) = 1, 'data room visible after NDA');
end $$;
rollback;
