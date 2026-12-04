# Coopropiña / Asopropimopla: agro-production certificates

A banking and investment platform where money is tied to **square metres of real production**
(pineapple, beef, milk). Investors buy certificates on farm area, cooperatives report each
farm's **monthly cycle**, the government verifies it, and the net margin is distributed.

Prototype: `app/index.html` (one self-contained file, no build step; open it in a browser).

## Roles

| Role | Can do |
|---|---|
| **Investor** | See portfolio and monthly payouts by product; buy certificates (m²) on any farm; screen every farm's monthly cycles; support projects. |
| **Cooperative** (Coopropiña, Asopropimopla) | Report monthly cycles; distribute verified cycles to certificate holders; submit projects for support; see members and permits. |
| **Government** | Verify or return cycle reports; approve projects once permits are complete; track permits (expired / expiring in 60 days); full payments ledger with filters and CSV export; per-cooperative summary. |

## Economic model (all values configurable)

- **Farm (lot)**: product, area m², certificate price per m², expected yield per m² per month,
  unit price, unit cost.
- **Monthly cycle**: output units, revenue, cost → **net margin per m²** = (revenue − cost) / area.
  Status: `reported` → `verified` (or `returned`).
- **Certificate**: owner, farm, m², price per m², purchase month. Earns from cycles after the purchase month.
- **Distribution** (verified cycles only): payout = max(0, net/m²) × m² held × **investor share (60%)**,
  minus **withholding (8%)**. Losses are not charged to investors in the prototype (payout floors at 0).
- **Estimated yield** shown to investors = average net/m² of the last 3 verified cycles × 12 / price per m²
  × share × (1 − withholding). Always labelled as an estimate.
- **Project**: cooperative, product, area, funding goal, permits held (environmental, land use, water).
  `submitted` → `review` → `open` (only when all permits are held) → `funded`; or `changes` requested.

Investor share, withholding rate and the permit checklist are placeholders. They must be set
by the cooperatives' statutes and current tax law.

## Brand

Green `#0B7A3B` + yellow `#FFC914`. The **Inverse** palette uses their exact RGB complements:
green ↔ pink `#F485C4`, yellow ↔ blue `#0036EB`. Both are switchable in the header.

## Before going live: what the prototype does not do

1. **Regulation.** Selling investment certificates to the public is usually a regulated securities
   offering, and holding/moving member money may fall under financial or cooperative supervision.
   Get legal review on the certificate structure before taking real money.
2. **Backend**: data lives in the browser (localStorage). Needs a database (e.g. Postgres), an API,
   and an append-only ledger with double-entry accounting.
3. **Auth and roles**: login, KYC/AML for investors, role-based access (investor / cooperative staff /
   government auditor), audit log of every verification and approval.
4. **Payments**: bank transfer / payment-rail integration for purchases and payouts; reconciliation.
5. **Evidence for cycles**: attach sales invoices, weigh tickets, milk delivery receipts, photos;
   field inspections before verification.
6. **Documents**: permit files with expiry reminders by email/SMS; certificate PDFs.
7. **Language and currency**: Spanish UI and local currency alongside USD.
