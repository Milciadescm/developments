# Coopropiña web (Next.js + React + Supabase + Motion)

The production version of the `app/index.html` prototype: same Spanish UI, RD$ / US$ / ₡ in millions,
glossy 3D look and animated pineapple logo, now backed by Supabase with real accounts and row level security.

## Run

```bash
cd web
cp .env.example .env.local   # Supabase URL + publishable key
npm install
npm run dev                  # http://localhost:3000
```

Deploy: any Next.js host (e.g. Vercel). Set the two `NEXT_PUBLIC_SUPABASE_*` variables; root directory `web`.

## Stack

- **Next.js 16 App Router**, React 19, TypeScript. `src/proxy.ts` refreshes the Supabase session and guards `/app`.
- **@supabase/ssr** for cookie sessions; data is read in the browser through RLS (`src/lib/store.tsx`).
- **Motion** (`motion/react`) for animation: logo intro (body pops, crown grows leaf by leaf, light sweep),
  balance card that tilts toward the pointer, count-up balances, spring bars in the payout chart,
  staggered cards, page transitions (`app/app/template.tsx`), sliding tab pill, modals.
  `prefers-reduced-motion` turns all of it off.

## Screens

| Role | Routes |
|---|---|
| Inversionista | `/app` saldo, compras en proceso, resumen de pagos; `/app/invertir` (5 pasos, ruta de pago recomendada, "Ya pagué"); `/app/fincas/[id]`; `/app/ciclos`, `/app/proyectos`, `/app/perfil` (cuenta de cobro: banco o billetera), `/app/estado` (estado de cuenta, CSV), `/app/actividad` |
| Productor | `/app` mis fincas, margen, solicitudes; `/app/solicitudes`, `/app/ciclos`, `/app/perfil` |
| Cooperativa | `/app` reportar ciclos, distribuir, agregar fincas; `/app/productores` (asignar fincas), `/app/solicitudes`, `/app/proyectos`, `/app/permisos`, `/app/ciclos` |
| Banco | `/app` custodia, pagos por confirmar, lotes de pago por ruta (marcar lote transferido), financiamientos; `/app/solicitudes`, `/app/pagos`, `/app/actividad` |
| Administración | `/app` decisiones; `/app/solicitudes`, `/app/pagos`, `/app/usuarios`, `/app/permisos`, `/app/ciclos`, `/app/actividad`, `/app/config` |

Navigation shows a yellow badge with the number of items waiting on the signed-in user (payments to confirm, requests to decide, cycles to distribute, identities to verify…).

New sign-ups are investors. Administración changes role, cooperative and identity status in `/app/usuarios`.

**Demo mode** is on unless `NEXT_PUBLIC_DEMO=0`: a striped banner says no real money moves, the login page lists the
demo accounts (password shared separately, never in the repo), and payment details are placeholders.

- `/app/tarjeta`: concept debit card (flip, freeze, controls). Demo, saved in the browser.
- `/app/seguridad`: security center (score and checklist).

## Database

Migrations live in `../supabase/migrations`. Tables are prefixed `cp_` because they share the Cuetoandco project
with other apps. Money-moving actions are `SECURITY DEFINER` RPCs that check the caller's role and recompute amounts:
`cp_buy` (with payment rail), `cp_mark_paid`, `cp_confirm_purchase`, `cp_cancel_purchase`, `cp_submit_request`, `cp_decide_request`, `cp_report_cycle`, `cp_review_cycle`, `cp_distribute`, `cp_set_payout_status`, `cp_review_project`, `cp_pledge`.
