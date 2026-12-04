-- Row-level security: who can see and change what. Money, deals and verification
-- change only through the SECURITY DEFINER functions above, never by direct writes.

alter table public.profiles                  enable row level security;
alter table public.profile_contacts          enable row level security;
alter table public.organizations             enable row level security;
alter table public.org_members               enable row level security;
alter table public.user_roles                enable row level security;
alter table public.verification_documents    enable row level security;
alter table public.audit_log                 enable row level security;
alter table public.listings                  enable row level security;
alter table public.listing_media             enable row level security;
alter table public.data_room_documents       enable row level security;
alter table public.nda_signatures            enable row level security;
alter table public.favorites                 enable row level security;
alter table public.saved_searches            enable row level security;
alter table public.valuations                enable row level security;
alter table public.brokerage_agreements      enable row level security;
alter table public.app_settings              enable row level security;
alter table public.conversations             enable row level security;
alter table public.conversation_participants enable row level security;
alter table public.messages                  enable row level security;
alter table public.inquiries                 enable row level security;
alter table public.products                  enable row level security;
alter table public.wallets                   enable row level security;
alter table public.subscriptions             enable row level security;
alter table public.wallet_ledger             enable row level security;
alter table public.commission_rules          enable row level security;
alter table public.deals                     enable row level security;
alter table public.deal_events               enable row level security;
alter table public.escrow_transactions       enable row level security;
alter table public.deal_commissions          enable row level security;
alter table public.lender_offers             enable row level security;
alter table public.loan_applications         enable row level security;

-- Profiles: public names and avatars; edit only your own.
create policy profiles_read on public.profiles for select using (true);
create policy profiles_update_own on public.profiles for update using (id = auth.uid()) with check (id = auth.uid());

-- Contact details: only yourself and admins.
create policy contacts_own on public.profile_contacts for select using (user_id = auth.uid() or public.is_admin());
create policy contacts_update_own on public.profile_contacts for update using (user_id = auth.uid()) with check (user_id = auth.uid());

-- Organizations: verified ones are public; members see their own while pending.
create policy orgs_read on public.organizations for select
  using (verification_status = 'verified' or public.is_org_member(id) or public.is_admin());
create policy orgs_create on public.organizations for insert to authenticated
  with check (created_by = auth.uid() and verification_status = 'pending');
create policy org_members_read on public.org_members for select
  using (user_id = auth.uid() or public.is_org_member(org_id) or public.is_admin());

create function public.add_org_creator() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.org_members (org_id, user_id, role) values (new.id, new.created_by, 'owner');
  if new.kind in ('bank', 'lender', 'company', 'developer', 'agency') then
    insert into public.wallets (owner_org_id) values (new.id);
  end if;
  return new;
end $$;
create trigger organizations_after_insert after insert on public.organizations
  for each row execute function public.add_org_creator();

-- Roles: your own; role status is public so badges can show "Verificado".
create policy roles_read on public.user_roles for select using (true);

-- Verification documents: uploader and admins.
create policy vdocs_read on public.verification_documents for select using (user_id = auth.uid() or public.is_admin());
create policy vdocs_insert on public.verification_documents for insert to authenticated
  with check (user_id = auth.uid() and status = 'pending' and reviewed_by is null);
create policy vdocs_review on public.verification_documents for update using (public.is_admin());

create policy audit_admin on public.audit_log for select using (public.is_admin());

-- Listings: anyone (even signed out) sees active ones; managers see and edit their own.
-- Checks the row's own columns (not a lookup by id) so INSERT … RETURNING works on drafts.
create policy listings_public on public.listings for select
  using (status in ('active', 'under_offer')
         or auth.uid() in (owner_id, listing_agent_id, created_by)
         or (org_id is not null and public.is_org_member(org_id))
         or public.is_admin());
create policy listings_insert on public.listings for insert to authenticated
  with check (created_by = auth.uid() and status in ('draft', 'active')
              and title_verified_at is null
              and (org_id is null or public.is_org_member(org_id)));
create policy listings_update on public.listings for update
  using (auth.uid() in (owner_id, listing_agent_id, created_by)
         or (org_id is not null and public.is_org_member(org_id)) or public.is_admin())
  with check (auth.uid() in (owner_id, listing_agent_id, created_by)
              or (org_id is not null and public.is_org_member(org_id)) or public.is_admin());

create function public.protect_listing_fields() returns trigger
language plpgsql as $$
begin
  -- only Milo's closing desk sets title verification
  -- app users run as 'authenticated'; Milo's own functions run as the owner role
  if new.title_verified_at is distinct from old.title_verified_at
     and current_user in ('authenticated', 'anon') and not public.is_admin() then
    raise exception 'title_verification_is_set_by_milo';
  end if;
  if new.status = 'active' and old.status <> 'active' then
    new.published_at := coalesce(new.published_at, now());
  end if;
  return new;
end $$;
create trigger listings_protect before update on public.listings
  for each row execute function public.protect_listing_fields();

create policy media_read on public.listing_media for select
  using (exists (select 1 from public.listings l where l.id = listing_id
                 and (l.status in ('active', 'under_offer') or public.can_manage_listing(l.id))));
create policy media_write on public.listing_media for all
  using (public.can_manage_listing(listing_id)) with check (public.can_manage_listing(listing_id));

-- Data room: managers, and buyers who signed the NDA.
create policy dataroom_read on public.data_room_documents for select
  using (public.can_manage_listing(listing_id)
         or exists (select 1 from public.nda_signatures n where n.listing_id = data_room_documents.listing_id and n.user_id = auth.uid()));
create policy dataroom_write on public.data_room_documents for all
  using (public.can_manage_listing(listing_id)) with check (public.can_manage_listing(listing_id));
create policy nda_read on public.nda_signatures for select
  using (user_id = auth.uid() or public.can_manage_listing(listing_id));

create policy favorites_own on public.favorites for all using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy searches_own on public.saved_searches for all using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy valuations_read on public.valuations for select using (true);

create policy agreements_own on public.brokerage_agreements for select using (user_id = auth.uid() or public.is_admin());
create policy settings_read on public.app_settings for select using (true);

-- Chat: participants only. Messages are sent as yourself into chats you belong to.
create policy conversations_read on public.conversations for select using (public.is_participant(id) or public.is_admin());
create policy participants_read on public.conversation_participants for select using (public.is_participant(conversation_id));
create policy messages_read on public.messages for select using (public.is_participant(conversation_id));
create policy messages_send on public.messages for insert to authenticated
  with check (sender_id = auth.uid() and public.is_participant(conversation_id));

-- Inquiries: sender, recipient, or members of the recipient organization.
create policy inquiries_read on public.inquiries for select
  using (from_user_id = auth.uid() or to_user_id = auth.uid()
         or (to_org_id is not null and public.is_org_member(to_org_id)) or public.is_admin());
create policy inquiries_status on public.inquiries for update
  using (to_user_id = auth.uid() or (to_org_id is not null and public.is_org_member(to_org_id)))
  with check (to_user_id = auth.uid() or (to_org_id is not null and public.is_org_member(to_org_id)));

-- Catalogue is public; wallets and ledger are read-only to their owners.
create policy products_read on public.products for select using (active);
create policy wallets_read on public.wallets for select
  using (owner_user_id = auth.uid() or (owner_org_id is not null and public.is_org_member(owner_org_id)) or public.is_admin());
create policy subscriptions_read on public.subscriptions for select
  using (exists (select 1 from public.wallets w where w.id = wallet_id
                 and (w.owner_user_id = auth.uid() or (w.owner_org_id is not null and public.is_org_member(w.owner_org_id)))));
create policy ledger_read on public.wallet_ledger for select
  using (exists (select 1 from public.wallets w where w.id = wallet_id
                 and (w.owner_user_id = auth.uid() or (w.owner_org_id is not null and public.is_org_member(w.owner_org_id))))
         or public.is_admin());

-- Deals: parties to the deal.
create policy rules_read on public.commission_rules for select using (true);
create policy deals_read on public.deals for select using (public.is_deal_party(id));
create policy deal_events_read on public.deal_events for select using (public.is_deal_party(deal_id));
create policy escrow_read on public.escrow_transactions for select using (public.is_deal_party(deal_id));
create policy commissions_read on public.deal_commissions for select
  using (payee_id = auth.uid() or public.is_admin()
         or exists (select 1 from public.deals d where d.id = deal_id and auth.uid() in (d.buyer_id, d.owner_id)));

-- Financing: offers are public; lender org members manage their own.
create policy offers_read on public.lender_offers for select using (active or public.is_org_member(org_id));
create policy offers_write on public.lender_offers for all
  using (public.is_org_member(org_id)) with check (public.is_org_member(org_id));
create policy loans_read on public.loan_applications for select
  using (applicant_id = auth.uid() or public.is_org_member(org_id) or public.is_admin());
create policy loans_status on public.loan_applications for update
  using (public.is_org_member(org_id)) with check (public.is_org_member(org_id));

-- Table privileges for the API roles (RLS above still filters every row).
grant usage on schema public to anon, authenticated;
grant select on all tables in schema public to anon, authenticated;
grant insert, update, delete on public.profiles, public.profile_contacts, public.organizations,
  public.verification_documents, public.listings, public.listing_media, public.data_room_documents,
  public.favorites, public.saved_searches, public.messages, public.inquiries, public.lender_offers,
  public.loan_applications to authenticated;
revoke insert, update, delete on public.wallets, public.wallet_ledger, public.subscriptions, public.deals,
  public.deal_events, public.escrow_transactions, public.deal_commissions, public.products,
  public.commission_rules, public.app_settings, public.audit_log, public.user_roles from anon, authenticated;

-- Functions the apps may call. Internal ones (post_ledger_entry, record_topup,
-- run_daily_billing, resume_paused_subscriptions) stay service-role only.
grant execute on function public.register_role(text, public.app_role, jsonb, text, text) to authenticated;
grant execute on function public.sign_nda(uuid) to authenticated;
grant execute on function public.accept_brokerage_agreement(public.agreement_side, uuid) to authenticated;
grant execute on function public.create_inquiry(uuid, text, text) to authenticated;
grant execute on function public.create_org_inquiry(uuid, text, text) to authenticated;
grant execute on function public.mark_conversation_read(uuid) to authenticated;
grant execute on function public.ensure_wallet() to authenticated;
grant execute on function public.subscribe(text, uuid, text) to authenticated;
grant execute on function public.cancel_subscription(uuid) to authenticated;
grant execute on function public.open_deal(uuid, uuid, public.deal_scenario, numeric, uuid, uuid) to authenticated;
grant execute on function public.advance_deal(uuid, public.deal_stage, text) to authenticated;
grant execute on function public.apply_for_loan(uuid, numeric, int, uuid, uuid) to authenticated;
grant execute on function public.commission_split(public.deal_scenario, numeric) to anon, authenticated;
grant execute on function public.loan_payment(numeric, numeric, int) to anon, authenticated;

-- Supabase grants EXECUTE on new functions to anon and authenticated by default:
-- take the money-moving internals back.
revoke execute on function public.post_ledger_entry(uuid, public.ledger_type, numeric, text, uuid, date, text) from anon, authenticated;
revoke execute on function public.record_topup(uuid, numeric, text) from anon, authenticated;
revoke execute on function public.run_daily_billing(date) from anon, authenticated;
revoke execute on function public.resume_paused_subscriptions(uuid) from anon, authenticated;
