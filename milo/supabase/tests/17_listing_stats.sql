begin;
do $$
declare
  s jsonb;
begin
  perform tests.as_anon();
  perform public.track_listing_event('finca-test', 'view', 'visitor-aaaa');
  perform public.track_listing_event('finca-test', 'view', 'visitor-aaaa');  -- same day: counts once
  perform public.track_listing_event('finca-test', 'view', 'visitor-bbbb');
  perform public.track_listing_event('finca-test', 'save', 'visitor-aaaa');
  perform public.track_listing_event('finca-test', 'save', 'visitor-bbbb');
  perform public.track_listing_event('finca-test', 'unsave', 'visitor-bbbb');
  perform public.track_listing_event('finca-test', 'share', 'visitor-bbbb');
  perform public.track_listing_event('finca-test', 'contact', 'visitor-aaaa');
  s := public.listing_stats('finca-test');
  perform tests.ok((s ->> 'views')::int = 2 and (s ->> 'visitors')::int = 2, 'a visitor''s repeat view the same day counts once');
  perform tests.ok((s ->> 'saves')::int = 1, 'saves count the latest toggle per visitor');
  perform tests.ok((s ->> 'shares')::int = 1 and (s ->> 'contacts')::int = 1, 'shares and contacts are counted');
  perform tests.ok(jsonb_array_length(s -> 'days') = 14 and (s -> 'days' -> 13 ->> 'views')::int = 2, 'fourteen days of views, today last');
  perform tests.throws($q$select public.track_listing_event('finca-test', 'like', 'visitor-aaaa')$q$, 'unknown_event', 'only known events');
  perform tests.throws($q$select public.track_listing_event('finca-test', 'view', 'x')$q$, 'listing_events_visitor_check', 'visitor id must look like a random token');
  perform tests.throws($q$select count(*) from public.listing_events$q$, 'permission denied', 'the raw events are not readable');
end $$;
rollback;
