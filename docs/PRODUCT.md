# Coopropiña: agro-production certificates

A banking and investment platform where money is tied to **square metres of real production**
(pineapple, beef, milk). Investors buy certificates on farm area, cooperatives report each
farm's **monthly cycle**, the government verifies it, and the net margin is distributed.

Prototype: `app/index.html` (one self-contained file, no build step; open it in a browser).
App: `web/` (Next.js + React + Motion) on Supabase, schema in `supabase/migrations/`. See `web/README.md`.
Interface in Spanish. Flow: welcome slides → sign-in (Inversionista / Cooperativa / Administración) →
first-time payout setup (cheque or Remitly, beneficiary, currency) → app.

## Money display

- Amounts are stored in USD and shown in **Dominican pesos (RD$) by default**, switchable to **US$** or
  **colones (₡)**, using reference rates the user edits in Perfil (defaults RD$63 and ₡505 per US$, placeholders).
- Balances use **millions as the standard unit**: `RD$180.09 M`. Amounts under 100 000 show in full.
- **Saldo actual** (current balance) = capital in certificates + upcoming payouts.
- **Resumen** follows a host-earnings layout: monthly bars by payout date, solid = paid,
  light with outline = upcoming (verified but unpaid, awaiting verification, or estimated for the
  current month); a month card with Pagado / Próximo / Total plus payout breakdown and stats.

## Payouts and issuer

- Investors are paid by **cheque** or **Remitly**, chosen at first login and editable in Perfil.
  The ledger records the channel and status (cheque emitido / cobrado, enviado por Remitly).
  The prototype does not connect to Remitly; that needs a business agreement and API access.
- Certificates are issued by a **Panamanian company (S.A., being incorporated)**, name to be defined.

## Roles

| Role | Can do |
|---|---|
| **Investor** | See portfolio and monthly payouts by product; buy certificates (m²) on any farm; screen every farm's monthly cycles; support projects. |
| **Cooperative** (Coopropiña, Asopropimopla) | Report monthly cycles; distribute verified cycles to certificate holders; submit projects for support; see members and permits. |
| **Administración** (platform admin) | Verify or return cycle reports; approve projects once permits are complete; track permits (expired / expiring in 60 days); full payments ledger with filters and CSV export; per-cooperative summary. |

## Per-company configuration (Administración → Configuración por empresa)

Each company on the platform can be expanded or reduced to fit its needs:
- **Modules** on/off: certificate sales, monthly cycles, projects, permits, members. Turned-off modules disappear
  from that company's screens, from investor views and from the admin decision queue; investor tabs hide when
  no company uses a module.
- **Payment methods**: Remitly, cheque, bank transfer (at least one stays on).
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
4. **Payments**: bank transfer / payment-rail integration for purchases and payouts; reconciliation.
5. **Evidence for cycles**: attach sales invoices, weigh tickets, milk delivery receipts, photos;
   field inspections before verification.
6. **Documents**: permit files with expiry reminders by email/SMS; certificate PDFs.
7. **Language and currency**: Spanish UI and local currency alongside USD.
