# Milo

Marketplace for homes, rentals, commercial property and businesses for sale in the Dominican Republic.
Seven user roles, a daily-billed wallet, and a closing desk that settles every sale at 5%
(2.5% paid by the buyer, 2.5% by the owner).

| Part | Stack | Status |
|---|---|---|
| Backend: database, auth, chat, storage | Supabase (Postgres 16, Auth, Realtime, Storage) | **Schema, rules and tests done** |
| Shared domain rules | TypeScript package `packages/shared` | Commission, loan and role helpers done |
| iPhone app | SwiftUI (native Liquid Glass) | Next |
| PC dashboard | Next.js on Vercel | Next |

Design reference: the Milo canvas (brand board, glass rules, iOS screens per role, PC login and dashboards).
Business plan: `../business-plan/index.html`.

## Layout

```
milo/
  supabase/
    migrations/   database schema, functions and row-level security (apply in order)
    seed.sql      fictional sample data matching the design prototype
    tests/        SQL tests run by scripts/test-db.sh
    config.toml   Supabase CLI config
  packages/shared/  TypeScript types and rules mirrored from the database
  scripts/
    test-db.sh    throwaway Postgres + all migrations + seed + tests
    db/supabase_stub.sql  local stand-in for Supabase's auth schema (tests only)
  docs/architecture.md
```

## Run the checks

```bash
./scripts/test-db.sh                 # needs Postgres 16 binaries; 79 database checks
cd packages/shared && npm test       # Node 22.18+; commission and loan maths
```

## Use with Supabase

```bash
supabase start          # local stack in Docker
supabase db reset       # applies migrations + seed.sql
```

To deploy: create the Supabase project, enable `pg_cron` (daily billing schedules itself
at 00:05 Dominican time), then `supabase link` and `supabase db push`. Do not load `seed.sql` in production.
