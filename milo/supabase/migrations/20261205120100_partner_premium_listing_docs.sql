-- 1) Premium plans for partners. Joining as agent or lender costs nothing up front: Milo's
--    fee comes out of each deal (agent: share of the 5%; lender: % of the loan or of the
--    closing fees). On top, either can choose Premium, a subscription billed daily from the
--    wallet: Agente Pro (agent_pro, already a product) or Prestamista Pro (new).
-- 2) After publishing, the owner uploads the documents Milo asks for (title certificate,
--    cédula, statements…) to a private bucket, filed against the listing.

-- ---------- Premium ----------
insert into public.products (code, name, billing, unit_price, audience)
values ('lender_pro', 'Prestamista Pro', 'daily', 2.00, '{lender}')
on conflict (code) do nothing;

-- The applicant picks Premium in the application (details.premium = true).
alter table public.partner_applications
  add column premium boolean generated always as (coalesce((details ->> 'premium')::boolean, false)) stored;

-- Start a daily product for a wallet without the caller's auth.uid(). Charges today when the
-- wallet can pay; otherwise the subscription waits paused and resumes on the next top-up.
create function public.start_subscription_for_wallet(p_wallet uuid, p_product text, p_by uuid) returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_price numeric;
  v_sub uuid;
begin
  select unit_price into v_price from public.products where code = p_product and billing = 'daily' and active;
  if not found then raise exception 'product_not_available'; end if;
  select id into v_sub from public.subscriptions
  where wallet_id = p_wallet and product_code = p_product and status in ('active', 'paused');
  if found then return v_sub; end if;

  insert into public.subscriptions (wallet_id, product_code, created_by)
  values (p_wallet, p_product, p_by) returning id into v_sub;
  begin
    perform public.post_ledger_entry(p_wallet, 'daily_charge', -v_price, p_product, v_sub, current_date, null);
  exception when others then
    if sqlerrm = 'insufficient_funds' then
      update public.subscriptions set status = 'paused', paused_reason = 'insufficient_funds' where id = v_sub;
    else
      raise;
    end if;
  end;
  return v_sub;
end $$;
revoke all on function public.start_subscription_for_wallet(uuid, text, uuid) from public, anon, authenticated;

-- Same as before, plus: an approved Premium applicant gets the Pro product on the right wallet
-- (agent: personal wallet; lender: the new lender organization's wallet).
create or replace function public.review_partner_application(p_application uuid, p_approve boolean, p_notes text default null)
returns void
language plpgsql security definer set search_path = public as $$
declare
  v_app public.partner_applications;
  v_org uuid;
  v_wallet uuid;
begin
  if not public.is_admin() then raise exception 'partner_desk_only'; end if;
  select * into v_app from public.partner_applications where id = p_application for update;
  if not found or v_app.status not in ('submitted', 'in_review') then raise exception 'application_not_open'; end if;

  if not p_approve then
    update public.partner_applications set status = 'rejected', reviewed_by = auth.uid(), reviewed_at = now(),
           review_notes = p_notes where id = p_application;
    return;
  end if;

  if v_app.kind = 'lender' then
    insert into public.organizations (name, kind, rnc, verification_status, created_by, fee_plan)
    values (v_app.details ->> 'legal_name', 'lender', nullif(v_app.details ->> 'rnc', ''), 'verified', v_app.user_id, v_app.fee_plan)
    returning id into v_org;  -- add_org_creator makes the applicant owner and opens the org wallet
  end if;

  insert into public.user_roles (user_id, role, org_id, verification_status, details)
  values (v_app.user_id, v_app.kind::text::public.app_role, v_org, 'verified',
          v_app.details || jsonb_build_object('fee_plan', v_app.fee_plan))
  on conflict (user_id, role) do update
    set org_id = excluded.org_id, verification_status = 'verified', details = excluded.details;

  if v_app.premium then
    if v_app.kind = 'lender' then
      select id into v_wallet from public.wallets where owner_org_id = v_org;
    else
      insert into public.wallets (owner_user_id) values (v_app.user_id) on conflict (owner_user_id) do nothing;
      select id into v_wallet from public.wallets where owner_user_id = v_app.user_id;
    end if;
    perform public.start_subscription_for_wallet(v_wallet,
      case v_app.kind when 'agent' then 'agent_pro' else 'lender_pro' end, v_app.user_id);
  end if;

  update public.partner_applications set status = 'approved', org_id = v_org, reviewed_by = auth.uid(),
         reviewed_at = now(), review_notes = p_notes where id = p_application;
  insert into public.audit_log (actor_id, action, entity, entity_id, data)
  values (auth.uid(), 'approve_partner', 'partner_applications', p_application::text,
          jsonb_build_object('kind', v_app.kind, 'user', v_app.user_id, 'premium', v_app.premium));
end $$;
revoke execute on function public.review_partner_application(uuid, boolean, text) from public, anon;
grant execute on function public.review_partner_application(uuid, boolean, text) to authenticated;

-- ---------- Documents for a submitted listing ----------
alter table public.verification_documents
  add column listing_id uuid references public.listings (id) on delete cascade;
create index verification_documents_listing on public.verification_documents (listing_id) where listing_id is not null;

drop policy vdocs_insert on public.verification_documents;
create policy vdocs_insert on public.verification_documents for insert to authenticated
  with check (user_id = auth.uid() and status = 'pending' and reviewed_by is null
              and (listing_id is null or public.can_manage_listing(listing_id)));

-- Private bucket. Paths: users/<user_id>/… (identity) and listings/<listing_id>/… (listing papers).
-- The uploader and Milo's desk read; nobody overwrites. Runs only on Supabase.
do $$
begin
  if exists (select 1 from pg_namespace where nspname = 'storage') then
    insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
    values ('verification', 'verification', false, 26214400, array['application/pdf', 'image/jpeg', 'image/png', 'image/heic', 'image/heif'])
    on conflict (id) do nothing;

    execute $p$create policy verification_upload on storage.objects for insert to authenticated
      with check (bucket_id = 'verification' and (
        ((storage.foldername(name))[1] = 'users' and (storage.foldername(name))[2] = auth.uid()::text)
        or ((storage.foldername(name))[1] = 'listings' and public.can_manage_listing(((storage.foldername(name))[2])::uuid))))$p$;
    execute $p$create policy verification_read on storage.objects for select to authenticated
      using (bucket_id = 'verification' and (owner = auth.uid() or public.is_admin()))$p$;
  end if;
end $$;
