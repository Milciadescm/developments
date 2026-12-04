-- Publishing a property: purpose first (the listing kind), then location, details, photos and the
-- terms of the sale or rental. A listing goes live only after Milo reviews it; sales also start a
-- title and tax check, so the "Título verificado" badge can follow.

create type public.publisher_capacity as enum ('owner', 'authorized_agent', 'attorney_in_fact');
create type public.listing_review as enum ('draft', 'in_review', 'changes_requested', 'approved');

alter table public.listings
  add column publisher_capacity public.publisher_capacity,
  add column terms              jsonb not null default '{}'::jsonb,
  add column exact_location     boolean not null default false,   -- false: map shows a ~300 m area until a visit is booked
  add column review_status      public.listing_review not null default 'draft',
  add column review_notes       text,
  add column submitted_at       timestamptz,
  add column sworn_at           timestamptz;                       -- declaración jurada of the right to dispose

update public.listings set review_status = 'approved' where status <> 'draft';

-- New listings always start as drafts.
drop policy listings_insert on public.listings;
create policy listings_insert on public.listings for insert to authenticated
  with check (created_by = auth.uid() and status = 'draft' and review_status = 'draft'
              and title_verified_at is null
              and (org_id is null or public.is_org_member(org_id)));

create function public.guard_listing_review() returns trigger
language plpgsql set search_path = public as $$
begin
  if current_user in ('authenticated', 'anon') and not public.is_admin() then
    if new.review_status is distinct from old.review_status then raise exception 'review_is_set_by_milo'; end if;
    if new.status in ('active', 'under_offer') and old.status not in ('active', 'under_offer')
       and new.review_status <> 'approved' then
      raise exception 'listing_needs_review';
    end if;
  end if;
  return new;
end $$;
create trigger listings_review_guard before update on public.listings
  for each row execute function public.guard_listing_review();

-- What each purpose must state before review. Returns the missing items (empty = complete).
create function public.missing_listing_terms(p_kind public.listing_kind, p_terms jsonb) returns text[]
language sql immutable set search_path = public as $$
  select coalesce(array_agg(m), '{}') from (
    select 'financing' m where p_kind in ('sale', 'commercial_sale', 'project')
      and jsonb_array_length(coalesce(p_terms -> 'financing', '[]')) = 0
    union all select 'earnest_pct' where p_kind in ('sale', 'commercial_sale', 'project')
      and coalesce((p_terms ->> 'earnest_pct')::numeric, -1) not between 0 and 20
    union all select 'due_diligence_days' where p_kind in ('sale', 'commercial_sale', 'project', 'business_sale')
      and coalesce((p_terms ->> 'due_diligence_days')::int, 0) not between 7 and 90
    union all select 'deposit_months' where p_kind in ('long_term_rent', 'commercial_rent')
      and coalesce((p_terms ->> 'deposit_months')::numeric, 0) not between 1 and 6
    union all select 'min_term_months' where p_kind in ('long_term_rent', 'commercial_rent')
      and coalesce((p_terms ->> 'min_term_months')::int, 0) < 1
    union all select 'annual_increase' where p_kind in ('long_term_rent', 'commercial_rent')
      and coalesce(p_terms ->> 'annual_increase', '') = ''
    union all select 'min_nights' where p_kind = 'short_term_rent'
      and coalesce((p_terms ->> 'min_nights')::int, 0) < 1
    union all select 'cancellation' where p_kind = 'short_term_rent'
      and coalesce(p_terms ->> 'cancellation', '') not in ('flexible', 'moderate', 'strict')
    union all select 'cleaning_fee' where p_kind = 'short_term_rent'
      and coalesce((p_terms ->> 'cleaning_fee')::numeric, -1) < 0
  ) x;
$$;

create function public.submit_listing(p_listing uuid, p_capacity public.publisher_capacity, p_terms jsonb,
                                      p_sworn boolean)
returns public.listing_review
language plpgsql security definer set search_path = public as $$
declare
  v public.listings;
  v_missing text[];
begin
  select * into v from public.listings where id = p_listing for update;
  if not found or not public.can_manage_listing(p_listing) then raise exception 'listing_not_found'; end if;
  if v.review_status not in ('draft', 'changes_requested') then raise exception 'already_submitted'; end if;
  if p_sworn is not true then raise exception 'sworn_statement_required'; end if;

  if p_capacity = 'owner' and v.owner_id is distinct from auth.uid() then raise exception 'not_the_owner'; end if;
  if p_capacity = 'authorized_agent' and (v.listing_agent_id is distinct from auth.uid() or not exists (
       select 1 from public.user_roles where user_id = auth.uid() and role = 'agent' and verification_status = 'verified')) then
    raise exception 'verified_agent_required';
  end if;
  if p_capacity = 'attorney_in_fact' and coalesce(p_terms ->> 'power_of_attorney', '') = '' then
    raise exception 'power_of_attorney_required';
  end if;

  if v.lat is null or v.lng is null or coalesce(v.sector, '') = '' then raise exception 'location_required'; end if;
  if (select count(*) from public.listing_media where listing_id = p_listing and kind = 'photo') < 5 then
    raise exception 'five_photos_required';
  end if;
  v_missing := public.missing_listing_terms(v.kind, coalesce(p_terms, '{}'));
  if cardinality(v_missing) > 0 then raise exception 'missing_terms: %', array_to_string(v_missing, ', '); end if;

  update public.listings set publisher_capacity = p_capacity, terms = p_terms, review_status = 'in_review',
         submitted_at = now(), sworn_at = now(), review_notes = null
   where id = p_listing;

  if v.kind in ('sale', 'commercial_sale', 'project', 'business_sale') then
    perform public.request_title_check(p_listing);
  end if;
  insert into public.audit_log (actor_id, action, entity, entity_id, data)
  values (auth.uid(), 'submit_listing', 'listings', p_listing::text, jsonb_build_object('capacity', p_capacity, 'kind', v.kind));
  return 'in_review';
end $$;

create function public.review_listing(p_listing uuid, p_approve boolean, p_notes text default null) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'listing_desk_only'; end if;
  update public.listings
     set review_status = case when p_approve then 'approved' else 'changes_requested' end::public.listing_review,
         status = case when p_approve then 'active' else status end,
         review_notes = p_notes
   where id = p_listing and review_status = 'in_review';
  if not found then raise exception 'listing_not_in_review'; end if;
end $$;

revoke execute on function public.submit_listing(uuid, public.publisher_capacity, jsonb, boolean),
  public.review_listing(uuid, boolean, text), public.missing_listing_terms(public.listing_kind, jsonb),
  public.guard_listing_review() from public, anon;
grant execute on function public.submit_listing(uuid, public.publisher_capacity, jsonb, boolean),
  public.review_listing(uuid, boolean, text), public.missing_listing_terms(public.listing_kind, jsonb) to authenticated;
revoke execute on function public.guard_listing_review() from authenticated;
