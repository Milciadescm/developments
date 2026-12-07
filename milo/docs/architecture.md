# Milo architecture

## Overview

```mermaid
flowchart LR
  ios[iPhone app<br/>SwiftUI] --> api
  pc[PC dashboard<br/>Next.js on Vercel] --> api
  api[Supabase API<br/>PostgREST + RPC] --> db[(Postgres<br/>tables + RLS)]
  ios <-. live chat .-> rt[Realtime] <-.-> db
  pc <-. live chat .-> rt
  api --> st[Storage<br/>photos, documents]
  pay[Payment processor<br/>webhook] --> fn[Edge function<br/>record_topup] --> db
  cron[pg_cron 00:05 DR] --> db
```

Both apps talk to the same Supabase project. Every rule that protects money or privacy lives
in the database (row-level security and `SECURITY DEFINER` functions), so the iPhone app, the PC
dashboard and any future partner API cannot bypass it.

## Data model

| Area | Tables | Notes |
|---|---|---|
| Identity | `profiles`, `profile_contacts`, `user_roles`, `organizations`, `org_members`, `verification_documents` | Names are public; phone, email and cédula are private to the owner. A person can hold several roles. Banks, lenders and companies act through organizations. |
| Listings | `listings`, `listing_media`, `valuations`, `favorites`, `saved_searches` | One table for all seven marketplaces; vertical fields in `attributes`. Spanish full-text search. `title_verified_at` only set by Milo. |
| Businesses for sale | `data_room_documents`, `nda_signatures` | Documents visible only after the NDA is signed. |
| Inquiries and chat | `inquiries`, `conversations`, `conversation_participants`, `messages`, `brokerage_agreements` | Buyer accepts the brokerage agreement before the first inquiry; each introduction is protected for 12 months. Contact happens in Milo chat (Realtime). |
| Daily engine | `products`, `wallets`, `subscriptions`, `wallet_ledger` | Prepaid wallet per person or organization. Append-only ledger; balance can't go below the credit limit. Daily run is idempotent and pauses products when the wallet is empty. |
| Closing engine | `deals`, `deal_events`, `escrow_transactions`, `deal_commissions`, `commission_rules` | Stages move one at a time; escrow must be funded; only the closing desk closes. At closing the split is frozen and the 5% is withheld from escrow. |
| Financing | `lender_offers`, `loan_applications` | Lenders must publish the total annual rate. Each application bills the lender a lead, respects their daily cap and opens a chat. |

## API surface for the apps

Plain reads go through the REST API (filtered by RLS). Writes that need rules are functions:

| Function | Who | What |
|---|---|---|
| `register_role(name, role, details, email, phone)` | new user | Sign-up for any of the 7 roles (admin excluded) |
| `accept_brokerage_agreement(side, listing)` | owner / buyer | Records the current agreement version |
| `create_inquiry(listing, subject, body)` | buyer, renter | Routes to agent, owner or organization and opens the chat |
| `create_org_inquiry(org, subject, body)` | anyone | Ask a bank, lender or company directly |
| `mark_conversation_read(conversation)` | participant | Unread badges |
| `subscribe(product, listing, zone)` / `cancel_subscription(id)` | pros | Turn daily products on and off (charges today) |
| `open_deal(...)` / `advance_deal(deal, stage, note)` | listing side, closing desk | The closing pipeline |
| `apply_for_loan(offer, amount, term, listing, deal)` | buyer, any user | Loan request to a verified bank or lender |
| `sign_nda(listing)` | buyer | Unlocks a data room |
| `commission_split(scenario, price)`, `loan_payment(amount, rate, months)` | anyone | Calculators |

Service-role only: `record_topup` (payment webhook), `run_daily_billing` (cron),
`resume_paused_subscriptions`, `post_ledger_entry`.

## Decisions

- **Supabase** gives auth, live chat, file storage and Postgres in one managed service, and keeps
  all rules in SQL that both apps share. Hosted in a US region; review data-residency needs with counsel
  under Ley 172-13.
- **SwiftUI for iOS** because the brand's glass layer is the system material; a cross-platform
  toolkit cannot match it. Android later (Kotlin/Compose or a shared layer, decide after launch).
- **Next.js on Vercel for PC** reuses `packages/shared` and the same Supabase client.
- **Money in the database, not the app**: wallet changes, commission splits and deal stages only
  happen inside locked, audited functions with tests.

## Still to build

1. Storage buckets `verification` and `data-room` (private). `listing-media` is done.
2. Payment top-up edge function once the processor is chosen (local options such as Azul or CardNET, or Stripe for cards abroad).
3. WhatsApp notifications (Business API) for new inquiries, messages and saved-search alerts.
4. Valuation job for "Valor Estimado" (starts as comparables by sector and m²).
5. Admin tools for the closing desk and verification review.
6. The iPhone app (SwiftUI). The web app in `apps/web` is built; see below.

## Property page

The listing page (modelled on the section order of the big US portals, adapted to the DR):

| Section | Backed by |
|---|---|
| Price, specs, title badge | `listings`, `title_verified_at` |
| Agendar visita (up to 3 slots, video option) | `request_tour`, `answer_tour`, `cancel_tour`, `tour_requests` |
| Escribir a la agente | `create_inquiry` (agreement + masked contact) |
| Valor Estimado and estimated rent | `valuations` |
| Historial de precio | `listing_price_events`, written by trigger on publish, price and status changes |
| Costo mensual (loan, IPI, maintenance, insurance) | `monthly_cost`; IPI exemption and exchange rate are `app_settings` to update yearly |
| Similares / Cerca | `similar_listings`, `nearby_listings` |

The DR has no public record of sale prices, so price history only shows what happened on Milo.
Still to build for this page: points of interest and risk layers (schools, flood, hurricane, seismic), commute times, the offer-strength model.

## Live project

Supabase project `milo` (ref `wgsoddiquwbbvjgadxqp`, us-east-1), all migrations applied, no sample data.
pg_cron jobs: `milo-daily-billing` (00:05 DR time) and `milo-expire-payments` (every 15 min).

## Payments (wallet top-ups)

| Method | How the user pays | How Milo knows it was paid |
|---|---|---|
| Azul | Azul hosted Payment Page, card charged in DOP | Return to `payments-webhook?provider=azul`, AuthHash (HMAC-SHA512) checked |
| CardNET | CardNET Payment Session page, card charged in DOP | Return with SESSION, then server-to-server status check with the session key |
| Binance Pay | Binance app / QR, BTC by default (`payment_methods.charge_currency`) | Signed Binance webhook (RSA-SHA256) |

Flow: app calls `create_topup_intent` then the `payments-checkout` edge function; the processor
confirms; `confirm_payment` credits the USD amount once (idempotent, rejects a charged amount that
does not match the quote) and resumes paused products. Secrets are listed in `milo/.env.example`.
Field names and signing follow each processor's merchant guide and must be checked against the
guide that comes with the merchant account before going live; the functions are not deployed yet.

## Closings, deal records and title checks

Milo shows the property; the agent closes the deal off-platform (notary, Registro de Títulos) and
reports it here. Everything uploaded becomes the deal's permanent record.

**Deal record (expediente).** Files go to the private `deal-records` bucket under `deals/<deal_id>/`
(PDF, JPG, PNG, HEIC, 25 MB). `add_deal_document` registers each file with its SHA-256 fingerprint.
Rows can never be edited or deleted (`block_record_changes`); a correction is a new version that
`supersedes` the old one. Every upload is logged in the deal timeline. Only deal parties can read.

**Reporting a closing.** `report_deal_closed(deal, final_price, closing_date, notary)`, done by the
listing agent (or the buyer's agent, or the owner if there is no agent). It requires the sale
contract, the notarial act and the IDs. It creates the fees to track:

| Fee | Paid by | Amount |
|---|---|---|
| buyer_commission | buyer | 2.5% |
| owner_commission | owner | 2.5% |
| transfer_tax (DGII) | buyer | 3% |

`mark_fee_paid` marks one paid against a matching receipt (transfer-tax receipt or commission proof).

**Verification (Milo closing desk).** `verify_closing(deal, approve, notes)` needs all five documents
and the three fees paid. On approval it fixes the commission split, issues Milo's platform-share
invoice (due in 15 days), closes the deal and marks the listing closed. On rejection it goes back to
the agent with notes. `mark_invoice_paid` records payment.

**Title and fee check (national records).** There is no public API for the Registro de Títulos or
DGII property records, so the records team does it by hand at first:

1. The agent or owner calls `request_title_check(listing)`.
2. The team requests the *certificación de estado jurídico* from the Jurisdicción Inmobiliaria
   (title holder, matrícula, liens/mortgages) and checks IPI and transfer-tax status with the DGII;
   municipal and condominium fees when available.
3. They save the evidence under `titles/` (admins only) and call `record_title_check(check, result)`.
4. The result is **clear** only if the holder matches the owner, there are no liens, IPI and transfer
   tax are paid or exempt, and nothing else is due. Clear turns on the listing's "Título verificado"
   badge; issues turn it off. Visitors see only `title_summary` (status, holder match, liens yes/no,
   taxes up to date), never the documents.

When an agreement or API with the Jurisdicción Inmobiliaria or DGII exists, a service-role job can
call `record_title_check` directly.

## Customers first; agents and lenders apply

The base login is the **customer** (buyer and renter): `register_customer` gives both roles.
Agents and lenders are not chosen at sign-up (`register_role` refuses them). From the customer
app's profile, "Hazte agente" or "Hazte prestamista" calls `apply_as_partner(kind, fee_plan, details,
accept_fee_terms)`; the person must accept a fee plan. Milo's partner desk approves with
`review_partner_application` (a lender approval creates its organization and wallet).
`my_partner_status()` tells the app whether each upgrade is available, submitted, or active.

| Plan | For | Milo's fee |
|---|---|---|
| agent_standard | agents | its share of the 5% at every closing (1.5%, or 2% when Milo referred the buyer) |
| lender_amount | lenders | 1% of each disbursed loan, minimum US$150 |
| lender_closing_fees | lenders | 25% of the closing fees the lender charges, minimum US$150 |

Rates live in `partner_fee_plans` for finance to change. Lenders mark a loan disbursed only through
`report_loan_disbursed(application, amount, closing_fees)`, which issues Milo's invoice; a trigger
blocks setting the status by hand.

## No direct purchases: letter of intent, then due diligence

Nothing is bought in one tap. A buyer sends a non-binding **carta de intención**
(`submit_letter_of_intent`: price, financing, due-diligence days, arras %). It opens a protected chat
with the agent. The agent accepts, counters or declines (`answer_letter_of_intent`). Accepting sells
nothing: due diligence follows (title check, liens, taxes), then the agent opens the deal and closes
it outside Milo and reports the closing. Rentals use applications, not letters of intent.

## Milo Select: commercial real estate and Zonas Francas

A curated, Luxe-style section with three segments: Zonas Francas (Ley 8-90), Comercial and Hotelería
(Confotur). Only Milo's curation team adds a listing (`curate_listing`), after inspecting it. A free-zone
listing must name its park (`listings.free_zone_park`). The full dossier sits behind an NDA (`sign_nda`
now covers commercial and Select listings).

## Publishing a property (owner, authorized agent or attorney)

Migration `20261204121200_listing_submission.sql`. A listing starts as a private draft and only Milo turns it live.

1. **Purpose first.** The listing `kind` (sale, long-term rent, short stay, commercial) is chosen before anything else and drives the terms, documents and fees shown later.
2. **Who publishes** (`publisher_capacity`): `owner`; `authorized_agent` (must be the verified listing agent, with written authorization); `attorney_in_fact` (needs `terms.power_of_attorney`, a *poder notarial*).
3. **Terms** live in `listings.terms` (jsonb). `missing_listing_terms(kind, terms)` lists what is still missing:
   - sale: `financing`, `earnest_pct` 0–20 (arras), `due_diligence_days` 7–90;
   - long-term rent: `deposit_months` 1–6, `min_term_months`, `annual_increase` (IPC, fixed or none);
   - short stay: `min_nights`, `cancellation` (flexible / moderate / strict), `cleaning_fee`.
4. `submit_listing(listing, capacity, terms, sworn)` checks the *declaración jurada*, the capacity rule, the location (lat, lng, sector; `exact_location` can stay hidden behind a ~300 m area), at least 5 photos and the terms. A sale also opens a title check (`request_title_check`). The listing moves to `review_status = 'in_review'`.
5. `review_listing(listing, approve, notes)` (admin) approves and sets the listing active, or asks for changes (`changes_requested` with notes).

The `guard_listing_review` trigger stops anyone but Milo from setting the review status, and stops a listing going live without review. Tests: `supabase/tests/13_listing_submission.sql`.

## Businesses for sale (BizBuySell-style)

Owners can sell a running business, with or without its premises. Purpose "Vender mi negocio" in *Publicar* (`kind = business_sale`).

- **Yearly P&L:** `business_financials`, one row per fiscal year: revenue, cost of sales, payroll, rent, utilities, marketing, other expenses, owner's pay, one-off add-backs, depreciation, interest and income tax. The database computes gross profit, EBITDA, net income and **seller's discretionary earnings** (SDE, "flujo del dueño" = EBITDA + owner's pay + add-backs). Only `business_sale` and `commercial_sale` listings take a P&L.
- **Public teaser:** `business_teaser(listing)` returns asking price, latest revenue, cash flow (SDE), EBITDA, price ÷ cash flow, price ÷ revenue and revenue growth. Visitors without an account can call it. Sellers can hide it (`attributes.hide_financials`).
- **Full P&L only under NDA:** the line items are readable by the seller side, Milo and buyers who signed the NDA (`sign_nda`). Anonymous visitors are refused.
- **Frozen after approval:** the seller edits numbers only while the listing is a draft or has changes requested; buyers rely on approved figures.
- **Required before review:** reason for sale, premises (owned, leased with years left, or none), seller financing, training weeks, inventory included, due diligence days, and at least one full year (12 months) of P&L.
- **Documents:** 3 years of financial statements signed by a CPA, IR-2 returns (DGII), RNC and mercantile registry, ID, lease with assignment clause (or the title, if the premises are owned), TSS payroll and an asset list. Milo checks the statements against IR-2 and TSS before showing "Finanzas verificadas".
- **Screens (design canvas):** *Publicar* step "Precio y finanzas" with live SDE and multiple; "7 · Negocio en venta" (iPhone: teaser, 3-year chart, NDA-gated P&L, deal terms, seller-financing estimate); "PC: Negocios en venta" (search with filters, island map by city, detail with gallery, P&L table and a sticky action card); a "Negocios" tab inside Milo Select.
- Tests: `supabase/tests/14_business_financials.sql`.

## Web app (`apps/web`)

One Next.js 15 app serves phone and desktop. Phones get a glass tab bar, list/map toggle and a sticky
action bar; from 900px wide the layout switches to a desktop top bar, a list beside a sticky map
(Zillow-style), and a photo mosaic with a sticky side panel on listing pages (Airbnb-style).

- **Two backends, one interface** (`src/lib/data.ts`). Demo mode (`NEXT_PUBLIC_DEMO=1`, or no anon key)
  keeps users, favorites, inquiries and drafts in localStorage and shows the illustrative inventory from
  `src/lib/demo.ts`. Live mode uses supabase-js with the anon key; every write goes through the RPCs
  (`create_inquiry`, `request_tour`, `submit_letter_of_intent`, `sign_nda`, `submit_listing`,
  `apply_as_partner`), so row-level security and the database rules stay the authority.
- **Publishing** (`/publicar`): purpose, capacity, pin on the map, details, photos (5 minimum live),
  the term keys `submit_listing` checks for each kind, a 12-month P&L for businesses, sworn statement.
  Photos go to the public `listing-media` bucket at `listings/<listing_id>/…`; only someone who can
  manage the listing may upload or remove them.
- **Businesses**: the teaser (revenue, owner's cash flow, multiple) is public; the P&L stays blurred until
  the buyer signs the NDA, then the letter of intent opens.
- **Map**: Leaflet with price pins. Tiles come from `NEXT_PUBLIC_MAP_TILES` (OpenStreetMap by default;
  production should use a keyed provider such as Mapbox or MapTiler).
- Env vars: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_DEMO`,
  `NEXT_PUBLIC_MAP_TILES`, `NEXT_PUBLIC_MAP_ATTRIBUTION`.

## After publishing: what the owner sees

A listing goes **live the moment the owner submits it** (`submit_listing` sets `status = 'active'` and
`published_at`); Milo's review runs in parallel. If the desk asks for changes (`review_listing` with
`p_approve = false`) the listing is paused until the owner fixes and resubmits it; approving keeps it live.

`/cuenta/anuncio/<id>` turns this into a timeline (`src/lib/journey.ts`), different for sales, rentals,
short stays and businesses: sent and published → Milo's review, in parallel (up to 2 h) → documents →
title check at the Registro de Títulos (sales, 24–72 h) or numbers checked against IR-2 and TSS
(businesses, 3–5 days) → visits, messages and letters of intent (or NDA for businesses) → promise of sale
with earnest money in escrow → closing before a notary. It shows what the owner receives after Milo's fee.

The owner uploads the papers Milo asks for (title certificate, cédula, IPI; statements, IR-2, RNC, TSS
for businesses; brokerage contract or power of attorney when not the owner) to the private
`verification` bucket at `listings/<listing_id>/…`, filed in `verification_documents.listing_id`. Only
someone who can manage the listing may file papers; only the uploader and Milo's desk can read them.
In demo mode a "Simular" button plays Milo's desk so the next steps can be seen.

## Partners: Standard or Premium

Joining as agent or lender costs nothing up front; Milo's fee comes out of each deal (agent: 1% of
the price, 1.5% when Milo refers the buyer, taken from the 5%; lender: 0.5% of the loan or 30% of the
closing fees, US$100 minimum). On top, the applicant can pick Premium, a subscription billed daily from
the wallet: **Agente Pro** (`agent_pro`, US$1.00/day) or **Prestamista Pro** (`lender_pro`,
US$1.50/day). The market study behind these numbers is in [pricing.md](pricing.md). The choice is stored as `details.premium` (column `partner_applications.premium`). When
Milo approves the application, `review_partner_application` starts the product on the right wallet
(the agent's own; the lender organization's). With an empty wallet it waits paused and resumes on the
first top-up.

## Promotions (Airbnb-style)

The last step of publishing, before the sworn statement, offers discounts that help a new listing get
its first buyers, tenants or guests. The recommended one for the kind of listing starts switched on.
The owner can change or remove them any time from `/cuenta/anuncio/<id>`.

| Code | For | Range | Shown as |
|---|---|---|---|
| `new_listing` | short stays | 10–30% | "20% en las 3 primeras reservas" |
| `weekly` / `monthly` | short stays | 5–40% / 10–60% | 7+ / 28+ nights |
| `early_bird` / `last_minute` | short stays | 5–25% | 30+ days ahead / next 7 days |
| `first_month` | long-term and commercial rent | 10–100% | "Primer mes gratis" at 100% |
| `launch_price` | sales, projects, businesses | 2–15% | old price struck through, 30 days |
| `closing_costs` | sales and projects | 1–3% of price | "Vendedor aporta US$X al cierre" |

Stored in `listings.promotions` (`[{code, pct, since}]`), validated by `set_listing_promotions` against
`promotion_types`; `since` is kept while a promotion stays on, so the 30-day window counts from launch.
The web mirror is `src/lib/promos.ts`. Booking and closing flows still have to apply the discounts.

## Listing stats and owner edits (Dec 2026)

- `listing_events` (RLS on, no policies) records views, saves, unsaves, shares and contacts per listing reference (text, so showcase slugs work). A visitor is a random per-browser token; views, shares and contacts count once per visitor per day. Written only through `track_listing_event` and read through `listing_stats` (security definer, callable by anon).
- Owners can edit a listing in any status (`/cuenta/anuncio/[id]/editar`), save drafts from the publish wizard and pause or resume. `guard_listing_review`: owners never set `review_status`; changing title, description, price, currency, sector or location on an approved listing sends it back to review while it stays live.
- Showcase listings (`lib/showcase.ts`) are real owner listings kept in code until the owner has an account.
