-- Milo inquiries (consultas), brokerage agreements and chat.

create type public.inquiry_status as enum ('new', 'answered', 'visit_scheduled', 'closed');
create type public.agreement_side as enum ('owner', 'buyer', 'agent');

-- The digital brokerage agreement (contrato de corretaje) a user accepts before
-- contact: owners when they list, buyers before their first inquiry. Introductions
-- made under it are protected for 12 months.
create table public.brokerage_agreements (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references public.profiles (id) on delete cascade,
  side        public.agreement_side not null,
  version     text not null,
  listing_id  uuid references public.listings (id) on delete set null,
  accepted_at timestamptz not null default now(),
  user_agent  text
);
create index brokerage_agreements_user on public.brokerage_agreements (user_id, side, version);

create table public.app_settings (
  key   text primary key,
  value jsonb not null
);
insert into public.app_settings (key, value) values
  ('brokerage_agreement_version', '"2026-12"'),
  ('commission_rate', '0.05'),
  ('protection_months', '12');

create table public.conversations (
  id              uuid primary key default gen_random_uuid(),
  listing_id      uuid references public.listings (id) on delete set null,
  created_at      timestamptz not null default now(),
  last_message_at timestamptz not null default now()
);

create table public.conversation_participants (
  conversation_id uuid not null references public.conversations (id) on delete cascade,
  user_id         uuid not null references public.profiles (id) on delete cascade,
  last_read_at    timestamptz,
  primary key (conversation_id, user_id)
);
create index conversation_participants_user on public.conversation_participants (user_id);

create table public.messages (
  id              uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations (id) on delete cascade,
  sender_id       uuid not null references public.profiles (id),
  body            text,
  attachment_path text,
  created_at      timestamptz not null default now(),
  check (coalesce(length(trim(body)), 0) > 0 or attachment_path is not null),
  check (length(body) <= 4000)
);
create index messages_conversation_time on public.messages (conversation_id, created_at);

create table public.inquiries (
  id               uuid primary key default gen_random_uuid(),
  listing_id       uuid references public.listings (id) on delete set null,
  from_user_id     uuid not null references public.profiles (id),
  to_user_id       uuid references public.profiles (id),
  to_org_id        uuid references public.organizations (id),
  subject          text not null,
  body             text not null check (length(trim(body)) > 0),
  status           public.inquiry_status not null default 'new',
  conversation_id  uuid not null references public.conversations (id) on delete cascade,
  protected_until  date not null,
  created_at       timestamptz not null default now(),
  check (to_user_id is not null or to_org_id is not null)
);
create index inquiries_to_user on public.inquiries (to_user_id, status);
create index inquiries_to_org on public.inquiries (to_org_id, status);
create index inquiries_from_user on public.inquiries (from_user_id);

create function public.is_participant(p_conversation uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.conversation_participants
                 where conversation_id = p_conversation and user_id = auth.uid());
$$;

create function public.accept_brokerage_agreement(p_side public.agreement_side, p_listing uuid default null)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_id uuid;
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  insert into public.brokerage_agreements (user_id, side, version, listing_id)
  values (auth.uid(), p_side,
          (select value #>> '{}' from public.app_settings where key = 'brokerage_agreement_version'),
          p_listing)
  returning id into v_id;
  return v_id;
end $$;

-- Send an inquiry about a listing. Requires the current buyer agreement, routes it to the
-- listing agent (or the owner, or the listing's organization) and opens the chat.
create function public.create_inquiry(p_listing uuid, p_subject text, p_body text)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_listing public.listings;
  v_to uuid;
  v_conv uuid;
  v_inquiry uuid;
  v_version text := (select value #>> '{}' from public.app_settings where key = 'brokerage_agreement_version');
  v_months int := (select (value #>> '{}')::int from public.app_settings where key = 'protection_months');
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;

  select * into v_listing from public.listings where id = p_listing and status in ('active', 'under_offer');
  if not found then raise exception 'listing_not_available'; end if;

  if not exists (select 1 from public.brokerage_agreements
                 where user_id = auth.uid() and side = 'buyer' and version = v_version) then
    raise exception 'brokerage_agreement_required';
  end if;

  v_to := coalesce(v_listing.listing_agent_id, v_listing.owner_id);
  if v_to = auth.uid() then raise exception 'cannot_inquire_own_listing'; end if;

  insert into public.conversations (listing_id) values (p_listing) returning id into v_conv;
  insert into public.conversation_participants (conversation_id, user_id, last_read_at)
    values (v_conv, auth.uid(), now());
  if v_to is not null then
    insert into public.conversation_participants (conversation_id, user_id) values (v_conv, v_to);
  else
    -- organization listing: every member of the organization joins the chat
    insert into public.conversation_participants (conversation_id, user_id)
      select v_conv, m.user_id from public.org_members m where m.org_id = v_listing.org_id
      on conflict do nothing;
  end if;

  insert into public.messages (conversation_id, sender_id, body) values (v_conv, auth.uid(), p_body);

  insert into public.inquiries (listing_id, from_user_id, to_user_id, to_org_id, subject, body,
                                conversation_id, protected_until)
  values (p_listing, auth.uid(), v_to, case when v_to is null then v_listing.org_id end,
          p_subject, p_body, v_conv, (now() + make_interval(months => v_months))::date)
  returning id into v_inquiry;

  return v_inquiry;
end $$;

-- Direct inquiry to an organization (bank, lender, company) without a listing.
create function public.create_org_inquiry(p_org uuid, p_subject text, p_body text)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_conv uuid;
  v_inquiry uuid;
begin
  if auth.uid() is null then raise exception 'not_authenticated'; end if;
  if not exists (select 1 from public.organizations where id = p_org and verification_status = 'verified') then
    raise exception 'organization_not_available';
  end if;

  insert into public.conversations default values returning id into v_conv;
  insert into public.conversation_participants (conversation_id, user_id, last_read_at)
    values (v_conv, auth.uid(), now());
  insert into public.conversation_participants (conversation_id, user_id)
    select v_conv, m.user_id from public.org_members m where m.org_id = p_org
    on conflict do nothing;
  insert into public.messages (conversation_id, sender_id, body) values (v_conv, auth.uid(), p_body);
  insert into public.inquiries (from_user_id, to_org_id, subject, body, conversation_id, protected_until)
  values (auth.uid(), p_org, p_subject, p_body, v_conv, (now() + interval '12 months')::date)
  returning id into v_inquiry;
  return v_inquiry;
end $$;

-- Keep conversation ordering and inquiry status in step with new messages.
create function public.on_message_insert() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  update public.conversations set last_message_at = new.created_at where id = new.conversation_id;
  update public.conversation_participants set last_read_at = new.created_at
    where conversation_id = new.conversation_id and user_id = new.sender_id;
  -- the first reply from anyone other than the asker marks the inquiry answered
  update public.inquiries set status = 'answered'
    where conversation_id = new.conversation_id and status = 'new' and from_user_id <> new.sender_id;
  return new;
end $$;

create trigger messages_after_insert after insert on public.messages
  for each row execute function public.on_message_insert();

create function public.mark_conversation_read(p_conversation uuid) returns void
language sql security definer set search_path = public as $$
  update public.conversation_participants set last_read_at = now()
  where conversation_id = p_conversation and user_id = auth.uid();
$$;

-- Live chat: publish messages to Supabase Realtime when the publication exists.
do $$
begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    alter publication supabase_realtime add table public.messages;
  end if;
end $$;
