-- Closings reported by agents, the permanent document record, and title / fee checks
-- against the national records.
--
-- How a sale closes on Milo:
--   1. Milo checks the title: who holds it (Registro de Títulos) and whether its taxes and
--      fees are paid or owed (IPI and transfer tax at the DGII, municipal fees, condo dues).
--   2. The agent negotiates and closes with the notary outside Milo, as usual.
--   3. The agent uploads the closing documents and reports the deal as closed.
--   4. Milo's closing desk checks the documents and fees and verifies the closing. That
--      freezes the 5% split and bills the agent for Milo's share.
-- Documents are never deleted or replaced in place; a correction is a new version.

-- ---------- Document record ----------

create type public.deal_doc_type as enum (
  'oferta_firmada',          -- signed offer
  'promesa_venta',           -- promise of sale
  'contrato_venta',          -- final sale contract
  'acto_notarial',           -- notary act
  'cedula_pasaporte',        -- parties' IDs
  'certificado_titulo',      -- certificate of title (current or new)
  'estado_juridico',         -- certification of the property's legal status (Registro de Títulos)
  'recibo_transferencia',    -- DGII transfer tax receipt (3%)
  'certificacion_ipi',       -- DGII property tax (IPI) status
  'comprobante_comision',    -- proof the 5% commission was collected
  'plano_catastral',         -- cadastral plan / deslinde
  'otro'
);

create table public.deal_documents (
  id           uuid primary key default gen_random_uuid(),
  deal_id      uuid not null references public.deals (id) on delete restrict,
  doc_type     public.deal_doc_type not null,
  title        text not null,
  storage_path text not null unique,         -- private bucket 'deal-records': deals/<deal_id>/<file>
  sha256       char(64) not null,            -- fingerprint, proves the file was not changed later
  version      int not null default 1,
  supersedes   uuid references public.deal_documents (id),
  uploaded_by  uuid not null references public.profiles (id),
  uploaded_at  timestamptz not null default now()
);
create index deal_documents_deal on public.deal_documents (deal_id, doc_type);

create function public.block_record_changes() returns trigger
language plpgsql set search_path = public as $$
begin
  raise exception 'records_are_permanent';
end $$;
create trigger deal_documents_permanent before update or delete on public.deal_documents
  for each row execute function public.block_record_changes();

-- Register an uploaded file (the app uploads to storage first, then calls this).
create function public.add_deal_document(p_deal uuid, p_type public.deal_doc_type, p_title text,
                                         p_storage_path text, p_sha256 text, p_supersedes uuid default null)
returns uuid
language plpgsql security definer set search_path = public as $$
declare
  v_id uuid;
  v_version int := 1;
begin
  if not public.is_deal_party(p_deal) then raise exception 'not_allowed'; end if;
  if (select stage from public.deals where id = p_deal) = 'cancelled' then raise exception 'deal_finished'; end if;
  if p_storage_path not like 'deals/' || p_deal::text || '/%' then raise exception 'wrong_storage_path'; end if;
  if p_sha256 !~ '^[0-9a-f]{64}$' then raise exception 'invalid_fingerprint'; end if;
  if p_supersedes is not null then
    select version + 1 into v_version from public.deal_documents where id = p_supersedes and deal_id = p_deal;
    if v_version is null then raise exception 'document_not_found'; end if;
  end if;
  insert into public.deal_documents (deal_id, doc_type, title, storage_path, sha256, version, supersedes, uploaded_by)
  values (p_deal, p_type, p_title, p_storage_path, p_sha256, v_version, p_supersedes, auth.uid())
  returning id into v_id;
  insert into public.deal_events (deal_id, stage, actor_id, note)
  values (p_deal, (select stage from public.deals where id = p_deal), auth.uid(), 'Documento: ' || p_title);
  return v_id;
end $$;

-- ---------- Title and fee checks (national records) ----------

create type public.check_status as enum ('requested', 'in_progress', 'clear', 'issues', 'failed');
create type public.fee_state as enum ('paid', 'due', 'exempt', 'unknown');

create table public.title_checks (
  id                   uuid primary key default gen_random_uuid(),
  listing_id           uuid not null references public.listings (id) on delete cascade,
  requested_by         uuid not null references public.profiles (id),
  status               public.check_status not null default 'requested',
  -- what the registry says
  matricula            text,          -- title registration number
  designacion_catastral text,         -- cadastral designation (parcel)
  registered_holder    text,          -- name(s) on the title
  holder_matches_owner boolean,       -- does it match the seller Milo has on file?
  encumbrances         jsonb not null default '[]'::jsonb,  -- mortgages, liens, embargoes, annotations
  -- what is paid or owed
  ipi_status           public.fee_state not null default 'unknown',
  ipi_due_amount       numeric(14, 2),
  transfer_tax_status  public.fee_state not null default 'unknown',  -- tax on the seller's own purchase
  municipal_status     public.fee_state not null default 'unknown',
  condo_status         public.fee_state not null default 'unknown',  -- maintenance dues
  other_fees           jsonb not null default '[]'::jsonb,
  sources              text[] not null default '{}',     -- registro_titulos, dgii, ayuntamiento, administracion_condominio
  evidence_path        text,          -- scanned certification in the 'deal-records' bucket
  checked_by           uuid references public.profiles (id),
  checked_at           timestamptz,
  notes                text,
  created_at           timestamptz not null default now()
);
create index title_checks_listing on public.title_checks (listing_id, created_at desc);

-- Owner, agent or company asks Milo to check a listing's title and fees.
create function public.request_title_check(p_listing uuid) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid;
begin
  if not public.can_manage_listing(p_listing) then raise exception 'not_allowed'; end if;
  select id into v_id from public.title_checks
   where listing_id = p_listing and status in ('requested', 'in_progress');
  if v_id is not null then return v_id; end if;     -- one open check at a time
  insert into public.title_checks (listing_id, requested_by) values (p_listing, auth.uid()) returning id into v_id;
  return v_id;
end $$;

-- Milo's records team (or a future registry integration) records what the registry and DGII say.
-- A clear result with a matching holder turns on the "Título verificado" badge; anything else turns it off.
create function public.record_title_check(p_check uuid, p_result jsonb) returns public.check_status
language plpgsql security definer set search_path = public as $$
declare
  v_c public.title_checks;
  v_status public.check_status;
  v_clear boolean;
begin
  -- admins in the app, or a registry integration calling with the service key
  if not public.is_admin()
     and coalesce(nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role', '') <> 'service_role' then
    raise exception 'records_team_only';
  end if;
  select * into v_c from public.title_checks where id = p_check for update;
  if not found then raise exception 'check_not_found'; end if;

  update public.title_checks set
    matricula             = coalesce(p_result ->> 'matricula', matricula),
    designacion_catastral = coalesce(p_result ->> 'designacion_catastral', designacion_catastral),
    registered_holder     = coalesce(p_result ->> 'registered_holder', registered_holder),
    holder_matches_owner  = (p_result ->> 'holder_matches_owner')::boolean,
    encumbrances          = coalesce(p_result -> 'encumbrances', '[]'::jsonb),
    ipi_status            = coalesce((p_result ->> 'ipi_status')::public.fee_state, 'unknown'),
    ipi_due_amount        = (p_result ->> 'ipi_due_amount')::numeric,
    transfer_tax_status   = coalesce((p_result ->> 'transfer_tax_status')::public.fee_state, 'unknown'),
    municipal_status      = coalesce((p_result ->> 'municipal_status')::public.fee_state, 'unknown'),
    condo_status          = coalesce((p_result ->> 'condo_status')::public.fee_state, 'unknown'),
    other_fees            = coalesce(p_result -> 'other_fees', '[]'::jsonb),
    sources               = coalesce(array(select jsonb_array_elements_text(p_result -> 'sources')), '{}'),
    evidence_path         = coalesce(p_result ->> 'evidence_path', evidence_path),
    notes                 = p_result ->> 'notes',
    checked_by            = auth.uid(),
    checked_at            = now()
  where id = p_check
  returning * into v_c;

  if (p_result ->> 'failed')::boolean then
    v_status := 'failed';
  else
    v_clear := coalesce(v_c.holder_matches_owner, false)
           and jsonb_array_length(v_c.encumbrances) = 0
           and v_c.ipi_status in ('paid', 'exempt')
           and v_c.transfer_tax_status in ('paid', 'exempt')
           and v_c.municipal_status in ('paid', 'exempt', 'unknown')
           and v_c.condo_status in ('paid', 'exempt', 'unknown')
           and not exists (select 1 from jsonb_array_elements(v_c.other_fees) f where f ->> 'status' = 'due');
    v_status := case when v_clear then 'clear' else 'issues' end;
  end if;
  update public.title_checks set status = v_status where id = p_check;

  -- the badge follows the latest check (this function runs as owner, so the listing trigger allows it)
  update public.listings set title_verified_at = case when v_status = 'clear' then now() end
   where id = v_c.listing_id and v_status in ('clear', 'issues');
  return v_status;
end $$;

-- What the buyer sees on the listing page: no names or amounts beyond what the listing shows.
create function public.title_summary(p_listing uuid)
returns table (status public.check_status, checked_at timestamptz, holder_matches_owner boolean,
               has_encumbrances boolean, taxes_up_to_date boolean)
language sql stable security definer set search_path = public as $$
  select c.status, c.checked_at, c.holder_matches_owner, jsonb_array_length(c.encumbrances) > 0,
         c.ipi_status in ('paid', 'exempt') and c.transfer_tax_status in ('paid', 'exempt')
  from public.title_checks c
  join public.listings l on l.id = c.listing_id and l.status in ('active', 'under_offer')
  where c.listing_id = p_listing and c.status in ('clear', 'issues')
  order by c.checked_at desc limit 1;
$$;

-- ---------- Closings reported by the agent ----------

create type public.closing_status as enum ('reported', 'verified', 'rejected');
create type public.deal_fee as enum ('buyer_commission', 'owner_commission', 'transfer_tax', 'notary', 'registry');

create table public.deal_closings (
  deal_id        uuid primary key references public.deals (id) on delete restrict,
  final_price    numeric(14, 2) not null check (final_price > 0),
  closing_date   date not null,
  notary_name    text not null,
  reported_by    uuid not null references public.profiles (id),
  reported_at    timestamptz not null default now(),
  status         public.closing_status not null default 'reported',
  reviewed_by    uuid references public.profiles (id),
  reviewed_at    timestamptz,
  review_notes   text
);

-- Fees of the closing and whether each is collected. Commissions are 2.5% + 2.5% of the
-- final price; transfer tax is 3% (the DGII may use its own valuation if higher).
create table public.deal_fees (
  deal_id      uuid not null references public.deals (id) on delete restrict,
  fee          public.deal_fee not null,
  payer        text not null check (payer in ('buyer', 'owner')),
  amount       numeric(14, 2) not null check (amount >= 0),
  status       public.fee_state not null default 'due',
  evidence_id  uuid references public.deal_documents (id),
  updated_at   timestamptz not null default now(),
  primary key (deal_id, fee)
);

-- Milo's share, billed to whoever collected the 5% (the listing agent, or the owner if direct).
create type public.invoice_status as enum ('due', 'paid', 'void');
create table public.commission_invoices (
  id             uuid primary key default gen_random_uuid(),
  deal_id        uuid not null unique references public.deals (id) on delete restrict,
  payer_id       uuid not null references public.profiles (id),
  amount         numeric(14, 2) not null check (amount >= 0),
  currency       char(3) not null,
  due_on         date not null,
  status         public.invoice_status not null default 'due',
  paid_reference text,
  paid_at        timestamptz,
  created_at     timestamptz not null default now()
);

-- Documents required before a closing can be reported, and before Milo verifies it.
create function public.missing_closing_documents(p_deal uuid, p_for_verify boolean default false)
returns public.deal_doc_type[]
language sql stable security definer set search_path = public as $$
  select coalesce(array_agg(t order by t), '{}')
  from unnest(case when p_for_verify
                then array['contrato_venta','acto_notarial','cedula_pasaporte','recibo_transferencia','comprobante_comision']::public.deal_doc_type[]
                else array['contrato_venta','acto_notarial','cedula_pasaporte']::public.deal_doc_type[] end) t
  where not exists (select 1 from public.deal_documents d where d.deal_id = p_deal and d.doc_type = t);
$$;

create function public.report_deal_closed(p_deal uuid, p_final_price numeric, p_closing_date date, p_notary text)
returns void
language plpgsql security definer set search_path = public as $$
declare
  v_deal public.deals;
  v_missing public.deal_doc_type[];
begin
  select * into v_deal from public.deals where id = p_deal for update;
  if not found then raise exception 'deal_not_found'; end if;
  if auth.uid() is distinct from coalesce(v_deal.listing_agent_id, v_deal.buyer_agent_id, v_deal.owner_id) then
    raise exception 'agent_reports_closing';
  end if;
  if v_deal.stage in ('closed', 'cancelled') then raise exception 'deal_finished'; end if;
  if p_closing_date > current_date then raise exception 'closing_date_in_future'; end if;
  if coalesce(trim(p_notary), '') = '' then raise exception 'notary_required'; end if;
  v_missing := public.missing_closing_documents(p_deal);
  if cardinality(v_missing) > 0 then raise exception 'missing_documents: %', array_to_string(v_missing, ', '); end if;

  insert into public.deal_closings (deal_id, final_price, closing_date, notary_name, reported_by)
  values (p_deal, p_final_price, p_closing_date, p_notary, auth.uid())
  on conflict (deal_id) do update
    set final_price = excluded.final_price, closing_date = excluded.closing_date, notary_name = excluded.notary_name,
        reported_by = excluded.reported_by, reported_at = now(), status = 'reported', reviewed_by = null, reviewed_at = null;

  insert into public.deal_fees (deal_id, fee, payer, amount) values
    (p_deal, 'buyer_commission', 'buyer', round(p_final_price * 0.025, 2)),
    (p_deal, 'owner_commission', 'owner', round(p_final_price * 0.05, 2) - round(p_final_price * 0.025, 2)),
    (p_deal, 'transfer_tax',     'buyer', round(p_final_price * 0.03, 2))
  on conflict (deal_id, fee) do update set amount = excluded.amount, updated_at = now()
    where deal_fees.status <> 'paid';

  insert into public.deal_events (deal_id, stage, actor_id, note)
  values (p_deal, v_deal.stage, auth.uid(), 'Cierre reportado: ' || to_char(p_final_price, 'FM999,999,999,990') || ' ante ' || p_notary);
end $$;

-- The agent marks a fee as collected, pointing at the receipt in the record.
create function public.mark_fee_paid(p_deal uuid, p_fee public.deal_fee, p_document uuid) returns void
language plpgsql security definer set search_path = public as $$
declare
  v_type public.deal_doc_type;
begin
  if not public.is_deal_party(p_deal) then raise exception 'not_allowed'; end if;
  select doc_type into v_type from public.deal_documents where id = p_document and deal_id = p_deal;
  if v_type is null then raise exception 'document_not_found'; end if;
  if (p_fee = 'transfer_tax' and v_type <> 'recibo_transferencia')
     or (p_fee in ('buyer_commission', 'owner_commission') and v_type <> 'comprobante_comision') then
    raise exception 'wrong_evidence_type';
  end if;
  update public.deal_fees set status = 'paid', evidence_id = p_document, updated_at = now()
   where deal_id = p_deal and fee = p_fee;
  if not found then raise exception 'fee_not_found'; end if;
end $$;

-- Milo's closing desk verifies (or rejects) a reported closing.
create function public.verify_closing(p_deal uuid, p_approve boolean, p_notes text default null) returns void
language plpgsql security definer set search_path = public as $$
declare
  v_deal public.deals;
  v_close public.deal_closings;
  v_missing public.deal_doc_type[];
  v_platform numeric;
begin
  if not public.is_admin() then raise exception 'closing_desk_only'; end if;
  select * into v_deal from public.deals where id = p_deal for update;
  select * into v_close from public.deal_closings where deal_id = p_deal for update;
  if v_close.deal_id is null or v_close.status <> 'reported' then raise exception 'nothing_to_verify'; end if;

  if not p_approve then
    update public.deal_closings set status = 'rejected', reviewed_by = auth.uid(), reviewed_at = now(), review_notes = p_notes
     where deal_id = p_deal;
    insert into public.deal_events (deal_id, stage, actor_id, note) values (p_deal, v_deal.stage, auth.uid(), 'Cierre devuelto: ' || coalesce(p_notes, ''));
    return;
  end if;

  v_missing := public.missing_closing_documents(p_deal, true);
  if cardinality(v_missing) > 0 then raise exception 'missing_documents: %', array_to_string(v_missing, ', '); end if;
  if exists (select 1 from public.deal_fees where deal_id = p_deal and fee in ('buyer_commission', 'owner_commission', 'transfer_tax')
             and status <> 'paid') then
    raise exception 'fees_not_collected';
  end if;

  insert into public.deal_commissions (deal_id, party, pct, amount, payee_id)
    select p_deal, s.party, s.pct, s.amount,
           case s.party when 'listing_agent' then v_deal.listing_agent_id when 'buyer_agent' then v_deal.buyer_agent_id end
    from public.commission_split(v_deal.scenario, v_close.final_price) s
  on conflict (deal_id, party) do update set amount = excluded.amount, pct = excluded.pct;

  select amount into v_platform from public.deal_commissions where deal_id = p_deal and party = 'platform';
  insert into public.commission_invoices (deal_id, payer_id, amount, currency, due_on)
  values (p_deal, coalesce(v_deal.listing_agent_id, v_deal.buyer_agent_id, v_deal.owner_id), v_platform, v_deal.currency,
          current_date + 15);

  update public.deal_closings set status = 'verified', reviewed_by = auth.uid(), reviewed_at = now(), review_notes = p_notes
   where deal_id = p_deal;
  update public.deals set stage = 'closed', closed_at = v_close.closing_date, agreed_price = v_close.final_price where id = p_deal;
  update public.listings set status = 'closed' where id = v_deal.listing_id;
  insert into public.deal_events (deal_id, stage, actor_id, note) values (p_deal, 'closed', auth.uid(), 'Cierre verificado por Milo');
end $$;

create function public.mark_invoice_paid(p_invoice uuid, p_reference text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'closing_desk_only'; end if;
  update public.commission_invoices set status = 'paid', paid_reference = p_reference, paid_at = now()
   where id = p_invoice and status = 'due';
  if not found then raise exception 'invoice_not_due'; end if;
end $$;

-- ---------- Access ----------

alter table public.deal_documents enable row level security;
alter table public.title_checks enable row level security;
alter table public.deal_closings enable row level security;
alter table public.deal_fees enable row level security;
alter table public.commission_invoices enable row level security;

create policy deal_documents_read on public.deal_documents for select using (public.is_deal_party(deal_id));
create policy title_checks_read on public.title_checks for select using (public.can_manage_listing(listing_id) or public.is_admin());
create policy deal_closings_read on public.deal_closings for select using (public.is_deal_party(deal_id));
create policy deal_fees_read on public.deal_fees for select using (public.is_deal_party(deal_id));
create policy invoices_read on public.commission_invoices for select using (payer_id = auth.uid() or public.is_admin());

grant select on public.deal_documents, public.title_checks, public.deal_closings, public.deal_fees,
  public.commission_invoices to authenticated;
revoke insert, update, delete on public.deal_documents, public.title_checks, public.deal_closings,
  public.deal_fees, public.commission_invoices from anon, authenticated;

revoke execute on function public.add_deal_document(uuid, public.deal_doc_type, text, text, text, uuid),
  public.request_title_check(uuid), public.record_title_check(uuid, jsonb), public.title_summary(uuid),
  public.missing_closing_documents(uuid, boolean), public.report_deal_closed(uuid, numeric, date, text),
  public.mark_fee_paid(uuid, public.deal_fee, uuid), public.verify_closing(uuid, boolean, text),
  public.mark_invoice_paid(uuid, text), public.block_record_changes() from public, anon;
grant execute on function public.add_deal_document(uuid, public.deal_doc_type, text, text, text, uuid),
  public.request_title_check(uuid), public.record_title_check(uuid, jsonb),
  public.missing_closing_documents(uuid, boolean), public.report_deal_closed(uuid, numeric, date, text),
  public.mark_fee_paid(uuid, public.deal_fee, uuid), public.verify_closing(uuid, boolean, text),
  public.mark_invoice_paid(uuid, text) to authenticated;
grant execute on function public.title_summary(uuid) to anon, authenticated;
revoke execute on function public.block_record_changes() from authenticated;

-- Private storage for the record. Path: deals/<deal_id>/<file>. Parties read and upload;
-- nobody can overwrite or delete (no update/delete policies). Runs only on Supabase.
do $$
begin
  if exists (select 1 from pg_namespace where nspname = 'storage') then
    insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
    values ('deal-records', 'deal-records', false, 26214400, array['application/pdf', 'image/jpeg', 'image/png', 'image/heic'])
    on conflict (id) do nothing;

    execute $p$create policy deal_records_read on storage.objects for select to authenticated
      using (bucket_id = 'deal-records' and (storage.foldername(name))[1] = 'deals'
             and public.is_deal_party(((storage.foldername(name))[2])::uuid))$p$;
    execute $p$create policy deal_records_upload on storage.objects for insert to authenticated
      with check (bucket_id = 'deal-records' and (storage.foldername(name))[1] = 'deals'
                  and public.is_deal_party(((storage.foldername(name))[2])::uuid))$p$;
    execute $p$create policy title_evidence_read on storage.objects for select to authenticated
      using (bucket_id = 'deal-records' and (storage.foldername(name))[1] = 'titles' and public.is_admin())$p$;
  end if;
end $$;
