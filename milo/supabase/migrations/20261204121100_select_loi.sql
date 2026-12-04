-- No property is bought "in one tap" on Milo: a purchase starts with a non-binding letter of
-- intent (carta de intención), goes through due diligence, and the agent closes it outside the app.
-- Also: Milo Select, a curated premium section for commercial real estate and free trade zones.

-- ---------- Milo Select: commercial and Zonas Francas ----------

create type public.select_segment as enum ('commercial', 'free_zone', 'hospitality');

alter table public.listings add column free_zone_park text;  -- e.g. parque de zona franca (Ley 8-90)

create table public.select_collection (
  listing_id  uuid primary key references public.listings (id) on delete cascade,
  segment     public.select_segment not null,
  headline    text not null check (length(headline) <= 120),
  curated_by  uuid not null references public.profiles (id),
  curated_at  timestamptz not null default now()
);
create index select_collection_segment on public.select_collection (segment, curated_at desc);

-- Only Milo's curation team adds a listing to Select, after an in-person inspection.
create function public.curate_listing(p_listing uuid, p_segment public.select_segment, p_headline text)
returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'curation_team_only'; end if;
  if not exists (select 1 from public.listings where id = p_listing
                 and kind in ('commercial_sale', 'commercial_rent', 'sale', 'business_sale', 'project')) then
    raise exception 'listing_not_eligible';
  end if;
  if p_segment = 'free_zone' and (select free_zone_park from public.listings where id = p_listing) is null then
    raise exception 'free_zone_park_required';
  end if;
  insert into public.select_collection (listing_id, segment, headline, curated_by)
  values (p_listing, p_segment, p_headline, auth.uid())
  on conflict (listing_id) do update set segment = excluded.segment, headline = excluded.headline,
    curated_by = excluded.curated_by, curated_at = now();
end $$;

create function public.uncurate_listing(p_listing uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'curation_team_only'; end if;
  delete from public.select_collection where listing_id = p_listing;
end $$;

-- Select and commercial listings keep their dossier behind an NDA, like businesses for sale.
create or replace function public.sign_nda(p_listing uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  if not exists (select 1 from public.listings l where l.id = p_listing and l.status = 'active'
                 and (l.kind in ('business_sale', 'commercial_sale', 'commercial_rent')
                      or exists (select 1 from public.select_collection c where c.listing_id = l.id))) then
    raise exception 'listing_not_available';
  end if;
  insert into public.nda_signatures (listing_id, user_id) values (p_listing, auth.uid())
  on conflict do nothing;
end $$;

-- ---------- Letter of intent ----------

create type public.loi_financing as enum ('cash', 'bank_mortgage', 'private_loan');
create type public.loi_status as enum ('sent', 'accepted', 'countered', 'declined', 'withdrawn', 'expired');

create table public.letters_of_intent (
  id                 uuid primary key default gen_random_uuid(),
  listing_id         uuid not null references public.listings (id) on delete cascade,
  buyer_id           uuid not null references public.profiles (id),
  inquiry_id         uuid not null references public.inquiries (id),
  offered_price      numeric(14, 2) not null check (offered_price > 0),
  currency           char(3) not null,
  financing          public.loi_financing not null,
  due_diligence_days smallint not null check (due_diligence_days between 7 and 90),
  earnest_pct        numeric(4, 2) not null default 10 check (earnest_pct between 0 and 20),  -- arras
  conditions         text,
  status             public.loi_status not null default 'sent',
  counter_price      numeric(14, 2) check (counter_price > 0),
  expires_at         timestamptz not null default now() + interval '7 days',
  responded_at       timestamptz,
  created_at         timestamptz not null default now()
);
create unique index letters_of_intent_open on public.letters_of_intent (listing_id, buyer_id)
  where status in ('sent', 'countered');

create function public.submit_letter_of_intent(p_listing uuid, p_price numeric, p_financing public.loi_financing,
                                               p_due_diligence_days int default 30, p_earnest_pct numeric default 10,
                                               p_conditions text default null)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_l public.listings;
  v_inq uuid;
  v_id uuid;
begin
  select * into v_l from public.listings where id = p_listing;
  if not found or v_l.kind not in ('sale', 'commercial_sale', 'business_sale', 'project') then
    raise exception 'listing_not_for_sale';
  end if;
  if p_price is null or p_price <= 0 then raise exception 'invalid_price'; end if;
  if exists (select 1 from public.letters_of_intent where listing_id = p_listing and buyer_id = auth.uid()
             and status in ('sent', 'countered') and expires_at > now()) then
    raise exception 'letter_already_open';
  end if;

  -- create_inquiry checks sign-in, the listing is live, and the buyer's brokerage agreement
  v_inq := public.create_inquiry(p_listing, 'Carta de intención',
    format('Carta de intención no vinculante: %s %s, %s, debida diligencia de %s días, arras %s%%.%s',
           v_l.currency, to_char(p_price, 'FM999,999,999,990'),
           case p_financing when 'cash' then 'pago de contado' when 'bank_mortgage' then 'con hipoteca bancaria'
                            else 'con préstamo privado' end,
           p_due_diligence_days, p_earnest_pct, coalesce(E'\n' || nullif(trim(p_conditions), ''), '')));

  begin
    insert into public.letters_of_intent (listing_id, buyer_id, inquiry_id, offered_price, currency, financing,
                                          due_diligence_days, earnest_pct, conditions)
    values (p_listing, auth.uid(), v_inq, p_price, v_l.currency, p_financing, p_due_diligence_days, p_earnest_pct, p_conditions)
    returning id into v_id;
  exception when unique_violation then
    raise exception 'letter_already_open';
  end;
  return v_id;
end $$;

-- The listing agent (or owner) answers. Accepting does not sell anything: it opens due diligence,
-- and the agent then opens the deal (open_deal) and closes it outside Milo.
create function public.answer_letter_of_intent(p_letter uuid, p_answer public.loi_status, p_counter_price numeric default null)
returns void
language plpgsql security definer set search_path = public as $$
declare
  v public.letters_of_intent;
  v_conv uuid;
begin
  select * into v from public.letters_of_intent where id = p_letter for update;
  if not found or not public.can_manage_listing(v.listing_id) then raise exception 'letter_not_found'; end if;
  if v.status not in ('sent', 'countered') or v.expires_at < now() then raise exception 'letter_not_open'; end if;
  if p_answer not in ('accepted', 'countered', 'declined') then raise exception 'invalid_answer'; end if;
  if p_answer = 'countered' and (p_counter_price is null or p_counter_price <= 0) then raise exception 'counter_price_required'; end if;

  update public.letters_of_intent
     set status = p_answer, counter_price = case when p_answer = 'countered' then p_counter_price end,
         responded_at = now(), expires_at = case when p_answer = 'countered' then now() + interval '7 days' else expires_at end
   where id = p_letter;

  select conversation_id into v_conv from public.inquiries where id = v.inquiry_id;
  insert into public.messages (conversation_id, sender_id, body)
  values (v_conv, auth.uid(), case p_answer
    when 'accepted' then 'Carta de intención aceptada. Siguiente paso: debida diligencia (título, impuestos y gravámenes).'
    when 'countered' then 'Contraoferta: ' || v.currency || ' ' || to_char(p_counter_price, 'FM999,999,999,990') || '.'
    else 'Gracias por tu carta de intención; el propietario no la acepta por ahora.' end);
end $$;

create function public.withdraw_letter_of_intent(p_letter uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  update public.letters_of_intent set status = 'withdrawn', responded_at = now()
   where id = p_letter and buyer_id = auth.uid() and status in ('sent', 'countered');
  if not found then raise exception 'letter_not_open'; end if;
end $$;

-- ---------- Access ----------

alter table public.select_collection enable row level security;
alter table public.letters_of_intent enable row level security;
create policy select_read on public.select_collection for select
  using (exists (select 1 from public.listings l where l.id = listing_id));  -- same visibility as the listing
create policy loi_read on public.letters_of_intent for select
  using (buyer_id = auth.uid() or public.can_manage_listing(listing_id) or public.is_admin());

grant select on public.select_collection to anon, authenticated;
grant select on public.letters_of_intent to authenticated;
revoke all on public.letters_of_intent from anon;
revoke insert, update, delete on public.select_collection, public.letters_of_intent from anon, authenticated;

revoke execute on function public.curate_listing(uuid, public.select_segment, text), public.uncurate_listing(uuid),
  public.submit_letter_of_intent(uuid, numeric, public.loi_financing, int, numeric, text),
  public.answer_letter_of_intent(uuid, public.loi_status, numeric), public.withdraw_letter_of_intent(uuid) from public, anon;
grant execute on function public.curate_listing(uuid, public.select_segment, text), public.uncurate_listing(uuid),
  public.submit_letter_of_intent(uuid, numeric, public.loi_financing, int, numeric, text),
  public.answer_letter_of_intent(uuid, public.loi_status, numeric), public.withdraw_letter_of_intent(uuid) to authenticated;
