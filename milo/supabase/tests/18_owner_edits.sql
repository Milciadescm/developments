begin;
do $$
declare
  v uuid;
begin
  perform tests.login('00000000-0000-0000-0000-00000000a008');
  insert into public.listings (kind, owner_id, created_by, title, price, price_period, sector)
  values ('sale', auth.uid(), auth.uid(), 'Finca de aguacates en Paraíso', 995000, 'total', 'Paraíso') returning id into v;

  update public.listings set title = 'Finca de aguacates con vista al mar', price = 990000 where id = v;
  perform tests.ok((select price from public.listings where id = v) = 990000, 'owner edits a draft before publishing');
  perform tests.throws(format($q$update public.listings set status = 'active' where id = %L$q$, v), 'listing_needs_review', 'a draft goes live only through submit');
  perform tests.throws(format($q$update public.listings set review_status = 'approved' where id = %L$q$, v), 'review_is_set_by_milo', 'owners do not approve themselves');

  perform tests.as_system();
  update public.listings set status = 'active', review_status = 'approved' where id = v;
  perform tests.login('00000000-0000-0000-0000-00000000a008');
  update public.listings set area_m2 = 254952, parking = 4 where id = v;
  perform tests.ok((select status = 'active' and review_status = 'approved' from public.listings where id = v), 'details like area and parking keep the review');
  update public.listings set price = 975000 where id = v;
  perform tests.ok((select status = 'active' and review_status = 'in_review' from public.listings where id = v), 'a new price stays live and goes back to review');

  update public.listings set status = 'paused' where id = v;
  perform tests.ok((select status from public.listings where id = v) = 'paused', 'owner pauses the listing');
  update public.listings set status = 'active' where id = v;
  perform tests.ok((select status from public.listings where id = v) = 'active', 'owner resumes the listing');

  perform tests.as_system();
  update public.listings set status = 'paused', review_status = 'changes_requested' where id = v;
  perform tests.login('00000000-0000-0000-0000-00000000a008');
  update public.listings set title = 'Finca de aguacates, título corregido' where id = v;
  perform tests.ok((select title from public.listings where id = v) like '%corregido', 'owner fixes a listing Milo paused');
  perform tests.throws(format($q$update public.listings set status = 'active' where id = %L$q$, v), 'listing_needs_review', 'a listing paused by Milo comes back through resubmission');
end $$;
rollback;
