-- Supabase lets anon call every function in public by default. Take that back and grant
-- only what signed-out visitors need: the page calculators, plus the RLS helpers that
-- public-read policies evaluate (they return false for visitors).
revoke execute on all functions in schema public from anon, public;
alter default privileges in schema public revoke execute on functions from anon, public;

grant execute on function public.is_admin() to anon;
grant execute on function public.is_org_member(uuid) to anon;
grant execute on function public.can_manage_listing(uuid) to anon;
grant execute on function public.commission_split(public.deal_scenario, numeric) to anon;
grant execute on function public.loan_payment(numeric, numeric, int) to anon;
grant execute on function public.similar_listings(uuid, int) to anon;
grant execute on function public.nearby_listings(uuid, int) to anon;
grant execute on function public.monthly_cost(uuid, numeric, numeric, int) to anon;

-- Trigger functions are never called directly.
revoke execute on function public.add_org_creator(), public.log_price_event(), public.on_message_insert(),
  public.touch_updated_at(), public.block_ledger_changes(), public.protect_listing_fields() from authenticated;

-- Pin search_path on the remaining functions.
alter function public.touch_updated_at() set search_path = public;
alter function public.block_ledger_changes() set search_path = public;
alter function public.loan_payment(numeric, numeric, int) set search_path = public;
alter function public.protect_listing_fields() set search_path = public;
