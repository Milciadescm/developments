# Coopropiña: agro-production certificates

A banking and investment platform where money is tied to **square metres of real production**
(pineapple, beef, milk). Investors buy certificates on farm area, cooperatives report each
farm's **monthly cycle**, the government verifies it, and the net margin is distributed.

Prototype: `app/index.html` (one self-contained file, no build step; open it in a browser).
App: `web/` (Next.js + React + Motion) on Supabase, schema in `supabase/migrations/`. See `web/README.md`.
Interface in Spanish. Flow: welcome slides → sign-in (Inversionista / Cooperativa / Administración) →
first-time setup (payout bank account, local or international, and display currency) → app.

## Money display

- Amounts are stored in USD and shown in **Dominican pesos (RD$) by default**, switchable to **US$** or
  **colones (₡)**, using reference rates the user edits in Perfil (defaults RD$63 and ₡505 per US$, placeholders).
- Balances use **millions as the standard unit**: `RD$180.09 M`. Amounts under 100 000 show in full.
- **Saldo actual** (current balance) = capital in certificates + upcoming payouts.
- **Resumen** follows a host-earnings layout: monthly bars by payout date, solid = paid,
  light with outline = upcoming (verified but unpaid, awaiting verification, or estimated for the
  current month); a month card with Pagado / Próximo / Total plus payout breakdown and stats.

## Balances, buying and payouts

- **Balances start at zero.** Only certificates whose payment has been confirmed count toward Saldo actual.
- **Buying is a tracked process** (Invertir → 5 steps): choose m² → payout account → payment rail → review and
  accept that returns are estimates → pay with a unique reference (`CP-XXXXXXXX`) and tap **Ya pagué** (optional
  receipt number or transaction hash). The request reserves the m². The custodian bank (or Administración)
  confirms the payment and the certificate is issued. The investor can cancel before paying; the bank can cancel
  either state.
- **Progress trackers**: purchase = Solicitud enviada → Pago enviado → Certificado emitido → Primer ciclo
  verificado → Primer pago recibido; next payout = Ciclo reportado → Verificado → Distribuido → Depositado;
  requests = Enviada → Pre-aprobada → Aprobada (→ Desembolsada for financing).
- **Payout account**: local bank (DOP/USD), international bank (SWIFT/BIC), or a **crypto wallet**
  (USDC on Solana or Polygon, USDT on Tron, Bitcoin on-chain or Lightning). Visible only to its owner,
  the custodian bank and Administración.
- Certificates are issued by a **Panamanian company (S.A., being incorporated)**, name to be defined.

## Payment rails: fastest and cheapest

The app compares every rail the company allows for the exact amount and recommends one
(`web/src/lib/rails.ts`). Rule: **cheapest always; the fastest one when it costs about the same**
(within US$5 or 0.05 % of the amount). Fees and times are indicative estimates, labelled as such in the app,
not quotes.

| Rail | Est. cost | Time | Notes |
|---|---|---|---|
| ACH local (DR) | ~US$1 | same business day | cheapest for investors already banking in DR |
| SWIFT | ~US$35 + 0.5 % FX | 1–3 days | last resort |
| USDC on Solana | ~US$0.01 (+ ~0.2 % to buy USDC) | seconds | recommended crypto rail: no price risk |
| USDC on Polygon | ~US$0.05 | ~1 min | same, alternative network |
| USDT on Tron | ~US$1–3 | 1–3 min | widely used in the region |
| Bitcoin Lightning | ~US$0.01 | seconds | small amounts (up to ~US$5,000); BTC price moves |
| Bitcoin on-chain | ~US$2 (varies) | 10–60 min | BTC price moves |

**Proposed dynamic for our own funds (treasury):** keep operating money in USDC; collect investor payments in
USDC (Solana/Polygon) or local ACH; pay monthly payouts in batches: USDC to wallets (cents each, seconds) and
ACH to local accounts, SWIFT only when the investor has no cheaper option. Converting to or from pesos goes
through a regulated exchange or the custodian bank, which is where most of the cost is, so negotiate a volume rate.

**The demo moves no money.** Deposit details are placeholders (`DEMO-…-no-enviar-fondos`), the BTC price is read
from CoinGecko in the browser with a fixed fallback, and confirming a payment is a button for the bank.
To go live: a custodian bank or licensed payment provider for fiat, and a regulated crypto custodian or payment
processor (with on-chain monitoring) for USDC, USDT and BTC.

## Banking experience (investor)

Modelled on the patterns of large retail-bank apps, in Coopropiña's own brand:

1. **Home like a bank:** greeting, quick actions (Invertir, Estado, Tarjeta, Seguridad), "Mis cuentas" list (certificates, payouts due, debit card, payout account) and alerts for what needs doing.
2. **Coopropiña debit card (concept):** a Visa-network debit card where each monthly payout lands instantly, so it can be spent without waiting for a bank transfer. The screen has flip, freeze, add to mobile wallet, controls (online, ATM, international, daily limit) and the payouts that would land on it. It is labelled CONCEPTO everywhere. "VISA" is plain text, not the network's logo.
3. **Security center:** a protection score plus a checklist covering verified identity, 2-step verification, alerts, the payout account and trusted device, with "if something looks wrong" steps.

To launch the card for real, Coopropiña needs:
- an issuing bank or BIN sponsor;
- a processor/program manager;
- approval of the card program by the network;
- KYC/AML on every cardholder;
- PCI DSS (card data never touches our servers);
- disclosures and fee schedule.

In the demo, the card and security settings are saved only in the browser.

## Roles

| Role | Can do |
|---|---|
| **Inversionista** | Portfolio and monthly payouts; buy certificates (m²) by bank or crypto; farm due-diligence page; screen every farm's cycles; support projects; own activity log. |
| **Productor** | Farms assigned to them: revenue, investors' part and own margin (12 months); report cycles; send requests (financing, new farm, other) and follow each step. |
| **Cooperativa** (Coopropiña, Asopropimopla) | Report cycles; distribute verified cycles; add farms; requests of the company and its producers; projects, permits. |
| **Banco** (custodian) | Confirm incoming purchase payments (bank or crypto, with tx reference); monthly payout batches by rail with estimated batch cost; approve, deny and disburse financing that Administración pre-approved; full activity log. |
| **Administración** | Validates, pre-approves, approves, denies or asks for changes on every request (a note is required to deny or ask for changes); verifies cycles; approves projects; users page (role, cooperative, identity check / KYC); payments ledger (CSV with bank and wallet details); permits; company configuration incl. payment methods (local, international, crypto). |

## Per-company configuration (Administración → Configuración por empresa)

Each company on the platform can be expanded or reduced to fit its needs:
- **Modules** on/off: certificate sales, monthly cycles, projects, permits, members. Turned-off modules disappear
  from that company's screens, from investor views and from the admin decision queue; investor tabs hide when
  no company uses a module.
- **Payout methods**: local and/or international bank transfer (at least one stays on).
- **Parameters**: investor share of net margin, tax withholding, minimum m² per certificate.
- **Products**: add (e.g. café, cacao) or remove (blocked while a farm uses it).
- **Farms**: add with area, price per m², expected yield and unit economics; remove only if no certificates exist.
- **New companies** can be added; they start with every module on.

## Economic model (all values configurable)

- **Farm (lot)**: product, area m², certificate price per m², expected yield per m² per month,
  unit price, unit cost.
- **Monthly cycle**: output units, revenue, cost → **net margin per m²** = (revenue − cost) / area.
  Status: `reported` → `verified` (or `returned`).
- **Certificate**: owner, farm, m², price per m², purchase month. Earns from cycles after the purchase month.
- **Distribution** (verified cycles only): payout = max(0, net/m²) × m² held × **investor share (60%)**,
  minus **withholding (default 8%, per company)**. Losses are not charged to investors in the prototype (payout floors at 0).
- **Estimated yield** shown to investors = average net/m² of the last 3 verified cycles × 12 / price per m²
  × share × (1 − withholding). Always labelled as an estimate.
- **Project**: cooperative, product, area, funding goal, permits held (environmental, land use, water).
  `submitted` → `review` → `open` (only when all permits are held) → `funded`; or `changes` requested.

Investor share, withholding rate and the permit checklist are placeholders. They must be set
by the cooperatives' statutes and current tax law.

## Brand

Platform brand: **Coopropiña**, with an original glossy 3D pineapple mark (animated: the body pops in,
the crown grows leaf by leaf, a light sweep crosses the fruit). Asopropimopla is a member cooperative that uses
the platform; its own logo is not embedded. Add it only with the association's permission.


Green `#0B7A3B` + yellow `#FFC914`. The **Inverse** palette uses their exact RGB complements:
green ↔ pink `#F485C4`, yellow ↔ blue `#0036EB`. Both are switchable in Perfil (investor) or the page footer (cooperative, government).

## Before going live: what the prototype does not do

1. **Regulation.** The Panama issuer and any public offering of certificates likely fall under Panama's securities regulator, and investors in Costa Rica or elsewhere may trigger rules there too. Selling investment certificates to the public is usually a regulated securities
   offering, and holding/moving member money may fall under financial or cooperative supervision.
   Get legal review on the certificate structure before taking real money.
2. **Backend**: the `web/` app stores data in Supabase Postgres with row level security and an audit table.
   Still missing: double-entry accounting and reconciliation.
3. **Auth and roles**: login, KYC/AML for investors, role-based access (investor / cooperative staff /
   government auditor), audit log of every verification and approval.
4. **Payments**: the demo simulates them. Live needs a custodian bank or licensed payment provider for fiat and a regulated crypto custodian for USDC, USDT and BTC, with automatic payment matching and reconciliation.
5. **Evidence for cycles**: attach sales invoices, weigh tickets, milk delivery receipts, photos;
   field inspections before verification.
6. **Documents**: permit files with expiry reminders by email/SMS; certificate PDFs.
7. **Language and currency**: Spanish UI and local currency alongside USD.
