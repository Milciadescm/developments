# Milo: pending items (as of 7 Dec 2026)

## Needs your computer (planned for Sunday)

- **Exact map streets.** Allow `overpass-api.de` (OpenStreetMap data) in this cloud environment's network settings. Claude then redraws the map from real street data, so homes and listings sit at their exact location. OpenStreetMap needs a small credit line on the map.
- **Demo photos.** Upload free-license photos (Unsplash or Pexels license) or approve AI-generated illustrative images. Stock-photo sites are blocked here.

## Decisions for you

- Agent fee on long-term rentals: one month's rent at signing (assumed).
- Milo service fee on short stays: 3% (assumed).
- Merchant accounts: Azul and CardNET credentials (sandbox first).
- Whether the iPhone app or the PC dashboard is built next.

## Product work left

- Prices: confirm the Dec 2026 repricing in [pricing.md](pricing.md) (agents 1% / 1.5% referred; lenders 0.5% of the loan or 30% of closing fees, US$100 minimum; Agente Pro US$1.00/day, Prestamista Pro US$1.50/day).
- Premium perks: The billing works; the perks themselves (lead priority, stats, featured profile, first place in "Cómo se paga") still need building.
- Promotions: apply the chosen discount in the booking flow (short stays), the lease (first month) and the closing statement (launch price, closing-cost credit).
- Review desk: listings now go live on submit, so the desk matters more: an admin screen to pause or approve listings, verify uploaded documents and set "Título verificado" (today done in the database).
- Web app live test: run `apps/web` with the anon key against the live project (this cloud session cannot reach Supabase), then deploy to Vercel.
- Map tiles for production: pick Mapbox or MapTiler and set `NEXT_PUBLIC_MAP_TILES` with Milo's key.
- Live database has no listings yet. The first real listing, the avocado farm in Paraíso, Barahona (US$995,000), lives in `apps/web/src/lib/showcase.ts` and shows in every mode. In demo mode, owner edits to it are kept only in that browser; move it into the database once the owner has an account.
- Listing stats need `NEXT_PUBLIC_SUPABASE_ANON_KEY` (the publishable key) on Vercel; without it views and saves are counted only in each browser.
- Card-to-listing photo morph: wired (`VT.tsx`), but it does not fire yet because the listing page loads its data after navigation. Needs the listing data on first render.
- Farm due diligence: title search, survey (mensura) and liens before the badge "Título verificado".
- Property page: show the listing that was tapped (today it is one fixed sample, Piantini US$245k).
- Partner panels (agent, lender, bank, commercial, business) still use the older login flow; align them with "customer first".
- Real map in production: Apple MapKit on iPhone, Google Maps or Mapbox on the PC dashboard, each with Milo's own key.
- Owner outreach kit: invitation message, short guide to "Publicar propiedad", and the document checklist per purpose (sale, rent, short stay, commercial).
- Businesses for sale: decide the intermediation fee (5% assumed in the screens) and whether Milo or licensed business brokers handle the sale; write the NDA text with counsel.
- Owner outreach for businesses: a short guide on preparing 3 years of statements and IR-2 returns before publishing.
- Demo listings stay labeled "Ejemplo ilustrativo" until real owners publish. Sources: `docs/demo-inventory.md`.

## Legal review (outside counsel)

Questions to take to a Dominican lawyer before collecting payments:

1. **Company and tax set-up:** company registration, RNC, electronic invoicing (e-CF) with the DGII, and ITBIS (18%) on Milo's commissions and service fees.
2. **Card payments (Azul, CardNET):** merchant agreements, holding money for others (deposits, *arras*) versus only charging Milo's own fees, and refund and chargeback rules.
3. **Crypto (Binance Pay, BTC):** whether accepting or settling crypto is allowed under current Banco Central and Superintendencia rules, and how to book it for tax.
4. **Anti-money-laundering (Ley 155-17):** real estate brokers and dealers are reporting subjects; KYC, source of funds and suspicious-transaction reports to the UAF.
5. **Data protection (Ley 172-13):** consent, storage of cédulas and documents, and how long to keep them.
6. **Consumer and e-commerce rules:** terms of use, privacy policy, Ley 358-05 (consumer protection) and Ley 126-02 (electronic commerce and digital signatures).
7. **Brokerage:** whether Milo itself needs to be a registered broker to earn a share of the commission, and how agents' licenses fit in.
8. **Selling businesses:** whether intermediating the sale of a company or its assets needs a license, the NDA's enforceability, and labor liabilities (Código de Trabajo) that pass to the buyer.
9. **Free zones and Confotur:** what Milo may say about Ley 8-90 and Ley 158-01 incentives without giving legal advice.
