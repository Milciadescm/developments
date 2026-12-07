-- Owners edit their listing in any state (draft, live, paused). From the app they may not:
--   - set the review outcome (only Milo's desk does, via review_listing);
--   - put a draft, or a listing Milo paused for changes, live without submit_listing (sworn statement, checks).
-- They may pause and resume a listing that Milo has not paused.
-- Editing the title, description, price or location of a reviewed listing keeps it live and sends it
-- back to Milo's review, which runs in parallel (as on submit).
create or replace function public.guard_listing_review() returns trigger
language plpgsql set search_path = public as $$
begin
  if current_user in ('authenticated', 'anon') and not public.is_admin() then
    if new.review_status is distinct from old.review_status then raise exception 'review_is_set_by_milo'; end if;
    if new.status is distinct from old.status and not (
         (old.status = 'active' and new.status = 'paused')
      or (old.status = 'paused' and new.status = 'active' and old.review_status in ('in_review', 'approved'))) then
      raise exception 'listing_needs_review';
    end if;
    if old.review_status = 'approved' and (new.title, new.description, new.price, new.currency, new.sector, new.lat, new.lng)
         is distinct from (old.title, old.description, old.price, old.currency, old.sector, old.lat, old.lng) then
      new.review_status := 'in_review';
    end if;
  end if;
  return new;
end $$;
