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
| Inversionista | `/app` saldo + resumen de pagos, `/app/invertir`, `/app/ciclos`, `/app/proyectos`, `/app/perfil` |
| Cooperativa | `/app` reportar ciclos, distribuir, agregar fincas; `/app/proyectos`, `/app/permisos`, `/app/ciclos` |
| Administración | `/app` verificar ciclos y decidir proyectos; `/app/pagos` (filtros, CSV), `/app/permisos`, `/app/config` (módulos, métodos, parámetros, productos, empresas) |

New sign-ups are investors. Administración promotes accounts:
`update cp_profiles set role = 'coop', company_id = 'cp' where id = '<user id>';` (run as service role / SQL editor).

## Database

Migrations live in `../supabase/migrations`. Tables are prefixed `cp_` because they share the Cuetoandco project
with other apps. Money-moving actions are `SECURITY DEFINER` RPCs that check the caller's role and recompute amounts:
`cp_buy`, `cp_report_cycle`, `cp_review_cycle`, `cp_distribute`, `cp_set_payout_status`, `cp_review_project`, `cp_pledge`.
