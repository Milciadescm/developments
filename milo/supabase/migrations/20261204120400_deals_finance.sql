-- Milo closings (the 5% engine), escrow, and financing (banks and private lenders).

create type public.deal_scenario as enum (
  'owner_direct',       -- no agents: platform keeps the full 5%
  'agent_listing',      -- agent listed, buyer came direct
  'co_broker',          -- agents on both sides
  'platform_referral'   -- Milo sent the buyer to an agent (pay at close)
);

create type public.deal_stage as enum (
  'offer', 'offer_accepted', 'title_check', 'promise_signed', 'escrow_funded', 'notary_signed', 'closed', 'cancelled'
);

create type public.commission_party as enum ('platform', 'listing_agent', 'buyer_agent');
create type public.escrow_kind as enum ('deposit', 'release_to_owner', 'commission_withhold', 'refund_to_buyer');

-- The commission split rules: percentage points of the sale price per party.
-- Buyer always pays 2.5% and owner 2.5%; this table says who receives the 5%.
create table public.commission_rules (
  scenario public.deal_scenario not null,
  party    public.commission_party not null,
  pct      numeric(5, 3) not null check (pct >= 0),
  primary key (scenario, party)
);
insert into public.commission_rules (scenario, party, pct) values
  ('owner_direct', 'platform', 5.000),
  ('agent_listing', 'platform', 1.500), ('agent_listing', 'listing_agent', 3.500),
  ('co_broker', 'platform', 1.500), ('co_broker', 'listing_agent', 1.750), ('co_broker', 'buyer_agent', 1.750),
  ('platform_referral', 'platform', 2.000), ('platform_referral', 'buyer_agent', 3.000);

-- Exact split in money. Platform absorbs rounding so the parts always add up to 5%.
create function public.commission_split(p_scenario public.deal_scenario, p_price numeric)
returns table (party text, pct numeric, amount numeric)
language plpgsql stable set search_path = public as $$
declare
  v_total numeric := round(p_price * 0.05, 2);
  v_buyer numeric := round(p_price * 0.025, 2);
  v_agents numeric := 0;
  r record;
begin
  if p_price is null or p_price <= 0 then raise exception 'invalid_price'; end if;
  if (select sum(c.pct) from public.commission_rules c where c.scenario = p_scenario) <> 5 then
    raise exception 'commission_rules_must_total_5';
  end if;
  for r in select c.party, c.pct from public.commission_rules c
           where c.scenario = p_scenario and c.party <> 'platform' order by c.party loop
    party := r.party::text; pct := r.pct; amount := round(p_price * r.pct / 100, 2);
    v_agents := v_agents + amount;
    return next;
  end loop;
  party := 'platform';
  pct := (select c.pct from public.commission_rules c where c.scenario = p_scenario and c.party = 'platform');
  amount := v_total - v_agents;
  return next;
  party := 'buyer_pays'; pct := 2.5; amount := v_buyer; return next;
  party := 'owner_pays'; pct := 2.5; amount := v_total - v_buyer; return next;
end $$;

create table public.deals (
  id               uuid primary key default gen_random_uuid(),
  listing_id       uuid not null references public.listings (id),
  scenario         public.deal_scenario not null,
  stage            public.deal_stage not null default 'offer',
  buyer_id         uuid not null references public.profiles (id),
  owner_id         uuid references public.profiles (id),
  listing_agent_id uuid references public.profiles (id),
  buyer_agent_id   uuid references public.profiles (id),
  agreed_price     numeric(14, 2) not null check (agreed_price > 0),
  currency         char(3) not null default 'USD' check (currency in ('USD', 'DOP')),
  inquiry_id       uuid references public.inquiries (id),
  created_by       uuid not null references public.profiles (id),
  created_at       timestamptz not null default now(),
  closed_at        timestamptz,
  check ((scenario = 'owner_direct' and listing_agent_id is null and buyer_agent_id is null)
      or (scenario = 'agent_listing' and listing_agent_id is not null and buyer_agent_id is null)
      or (scenario = 'co_broker' and listing_agent_id is not null and buyer_agent_id is not null)
      or (scenario = 'platform_referral' and buyer_agent_id is not null))
);
create index deals_buyer on public.deals (buyer_id);
create index deals_listing on public.deals (listing_id);

create table public.deal_events (
  id         bigint generated always as identity primary key,
  deal_id    uuid not null references public.deals (id) on delete cascade,
  stage      public.deal_stage not null,
  actor_id   uuid references public.profiles (id),
  note       text,
  at         timestamptz not null default now()
);

-- Money held in the partner bank's fideicomiso (Ley 189-11). Milo records, the bank moves.
create table public.escrow_transactions (
  id             bigint generated always as identity primary key,
  deal_id        uuid not null references public.deals (id) on delete cascade,
  kind           public.escrow_kind not null,
  amount         numeric(14, 2) not null check (amount > 0),
  bank_reference text not null,
  recorded_by    uuid references public.profiles (id),
  at             timestamptz not null default now()
);

-- Frozen at closing: who earned what.
create table public.deal_commissions (
  deal_id    uuid not null references public.deals (id) on delete cascade,
  party      text not null,
  pct        numeric(5, 3) not null,
  amount     numeric(14, 2) not null,
  payee_id   uuid references public.profiles (id),
  primary key (deal_id, party)
);

create function public.is_deal_party(p_deal uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.deals d where d.id = p_deal
    and auth.uid() in (d.buyer_id, d.owner_id, d.listing_agent_id, d.buyer_agent_id)) or public.is_admin();
$$;

-- Opened by whoever manages the listing once an offer is accepted in chat.
create function public.open_deal(p_listing uuid, p_buyer uuid, p_scenario public.deal_scenario,
                                 p_price numeric, p_buyer_agent uuid default null, p_inquiry uuid default null)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_listing public.listings;
  v_deal uuid;
begin
  if not public.can_manage_listing(p_listing) then raise exception 'not_allowed'; end if;
  select * into v_listing from public.listings where id = p_listing;
  if v_listing.kind not in ('sale', 'commercial_sale', 'business_sale', 'project') then
    raise exception 'deals_are_for_sales';
  end if;
  insert into public.deals (listing_id, scenario, stage, buyer_id, owner_id, listing_agent_id, buyer_agent_id,
                            agreed_price, currency, inquiry_id, created_by)
  values (p_listing, p_scenario, 'offer_accepted', p_buyer, v_listing.owner_id,
          case when p_scenario in ('agent_listing', 'co_broker') then v_listing.listing_agent_id end,
          case when p_scenario in ('co_broker', 'platform_referral') then p_buyer_agent end,
          p_price, v_listing.currency, p_inquiry, auth.uid())
  returning id into v_deal;
  insert into public.deal_events (deal_id, stage, actor_id) values (v_deal, 'offer_accepted', auth.uid());
  update public.listings set status = 'under_offer' where id = p_listing;
  return v_deal;
end $$;

-- Move a deal forward one stage at a time. Escrow and closing need the money on record;
-- closing freezes the commission split and withholds it from escrow.
create function public.advance_deal(p_deal uuid, p_stage public.deal_stage, p_note text default null)
returns void
language plpgsql security definer set search_path = public as $$
declare
  v_deal public.deals;
  v_order public.deal_stage[] := array['offer','offer_accepted','title_check','promise_signed',
                                       'escrow_funded','notary_signed','closed']::public.deal_stage[];
  v_deposits numeric;
  v_commission numeric;
begin
  select * into v_deal from public.deals where id = p_deal for update;
  if not found then raise exception 'deal_not_found'; end if;
  if not (public.is_admin() or auth.uid() in (v_deal.listing_agent_id, v_deal.owner_id, v_deal.created_by)) then
    raise exception 'not_allowed';
  end if;
  if v_deal.stage in ('closed', 'cancelled') then raise exception 'deal_finished'; end if;

  if p_stage = 'cancelled' then
    update public.deals set stage = 'cancelled' where id = p_deal;
    update public.listings set status = 'active' where id = v_deal.listing_id and status = 'under_offer';
  else
    if array_position(v_order, p_stage) <> array_position(v_order, v_deal.stage) + 1 then
      raise exception 'invalid_stage_order';
    end if;
    select coalesce(sum(amount), 0) into v_deposits from public.escrow_transactions
      where deal_id = p_deal and kind = 'deposit';
    if p_stage = 'escrow_funded' and v_deposits = 0 then raise exception 'escrow_deposit_required'; end if;

    if p_stage = 'closed' then
      if not public.is_admin() then raise exception 'closing_desk_only'; end if;
      v_commission := round(v_deal.agreed_price * 0.05, 2);
      insert into public.deal_commissions (deal_id, party, pct, amount, payee_id)
        select p_deal, s.party, s.pct, s.amount,
               case s.party when 'listing_agent' then v_deal.listing_agent_id
                            when 'buyer_agent' then v_deal.buyer_agent_id end
        from public.commission_split(v_deal.scenario, v_deal.agreed_price) s;
      insert into public.escrow_transactions (deal_id, kind, amount, bank_reference, recorded_by)
        values (p_deal, 'commission_withhold', v_commission, 'closing-' || p_deal::text, auth.uid());
      update public.deals set stage = 'closed', closed_at = now() where id = p_deal;
      update public.listings set status = 'closed' where id = v_deal.listing_id;
    else
      update public.deals set stage = p_stage where id = p_deal;
      if p_stage = 'title_check' then
        update public.listings set title_verified_at = now() where id = v_deal.listing_id;
      end if;
    end if;
  end if;

  insert into public.deal_events (deal_id, stage, actor_id, note) values (p_deal, p_stage, auth.uid(), p_note);
end $$;

-- ---------- Financing ----------

-- What a bank or verified lender offers. Total annual cost must be disclosed.
create table public.lender_offers (
  id                uuid primary key default gen_random_uuid(),
  org_id            uuid not null references public.organizations (id) on delete cascade,
  name              text not null,
  annual_total_rate numeric(5, 2) not null check (annual_total_rate > 0 and annual_total_rate < 100),
  max_amount        numeric(14, 2) not null check (max_amount > 0),
  max_term_months   smallint not null check (max_term_months between 1 and 360),
  collateral        text[] not null default '{}',
  daily_lead_cap    smallint not null default 8 check (daily_lead_cap > 0),
  active            boolean not null default true,
  created_at        timestamptz not null default now()
);

create type public.loan_status as enum ('new', 'reviewing', 'documents', 'approved', 'rejected', 'disbursed', 'withdrawn');

create table public.loan_applications (
  id           uuid primary key default gen_random_uuid(),
  applicant_id uuid not null references public.profiles (id),
  offer_id     uuid not null references public.lender_offers (id),
  org_id       uuid not null references public.organizations (id),
  listing_id   uuid references public.listings (id),
  deal_id      uuid references public.deals (id),
  amount       numeric(14, 2) not null check (amount > 0),
  term_months  smallint not null check (term_months > 0),
  status       public.loan_status not null default 'new',
  conversation_id uuid references public.conversations (id),
  created_at   timestamptz not null default now()
);
create index loan_applications_org on public.loan_applications (org_id, status);

-- Monthly payment for a fixed-rate loan (shown to the applicant before they apply).
create function public.loan_payment(p_amount numeric, p_annual_rate numeric, p_months int)
returns numeric
language sql immutable as $$
  select case when p_annual_rate = 0 then round(p_amount / p_months, 2)
         else round(p_amount * (p_annual_rate / 1200) / (1 - power(1 + p_annual_rate / 1200, -p_months)), 2) end;
$$;

-- Apply for a loan. Bills the lender a lead, respects their daily cap, opens a chat.
create function public.apply_for_loan(p_offer uuid, p_amount numeric, p_term int,
                                      p_listing uuid default null, p_deal uuid default null)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_offer public.lender_offers;
  v_org public.organizations;
  v_wallet uuid;
  v_product text;
  v_price numeric;
  v_conv uuid;
  v_app uuid;
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  select * into v_offer from public.lender_offers where id = p_offer and active;
  if not found then raise exception 'offer_not_available'; end if;
  select * into v_org from public.organizations where id = v_offer.org_id;
  if v_org.verification_status <> 'verified' then raise exception 'lender_not_verified'; end if;
  if p_amount > v_offer.max_amount or p_term > v_offer.max_term_months then raise exception 'outside_offer_limits'; end if;
  if (select count(*) from public.loan_applications
      where offer_id = p_offer and created_at >= date_trunc('day', now())) >= v_offer.daily_lead_cap then
    raise exception 'lender_daily_cap_reached';
  end if;

  v_product := case when v_org.kind = 'bank' then 'bank_lead' else 'lender_lead' end;
  select unit_price into v_price from public.products where code = v_product;
  select id into v_wallet from public.wallets where owner_org_id = v_org.id;
  if v_wallet is null then raise exception 'lender_wallet_missing'; end if;

  insert into public.conversations default values returning id into v_conv;
  insert into public.conversation_participants (conversation_id, user_id, last_read_at) values (v_conv, auth.uid(), now());
  insert into public.conversation_participants (conversation_id, user_id)
    select v_conv, m.user_id from public.org_members m where m.org_id = v_org.id on conflict do nothing;

  insert into public.loan_applications (applicant_id, offer_id, org_id, listing_id, deal_id, amount, term_months, conversation_id)
  values (auth.uid(), p_offer, v_org.id, p_listing, p_deal, p_amount, p_term, v_conv)
  returning id into v_app;

  perform public.post_ledger_entry(v_wallet, 'lead_charge', -v_price, v_product, null, current_date, v_app::text);

  insert into public.messages (conversation_id, sender_id, body)
  values (v_conv, auth.uid(), format('Solicitud de préstamo: %s %s a %s meses.', 'US$', to_char(p_amount, 'FM999,999,990'), p_term));
  return v_app;
end $$;
