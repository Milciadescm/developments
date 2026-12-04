-- Sample data matching the design prototype. Fictional people, banks and amounts.
-- Loaded by `supabase db reset` locally and by scripts/test-db.sh. Never load in production.

insert into auth.users (id, email) values
  ('00000000-0000-0000-0000-00000000a001', 'ana@example.com'),
  ('00000000-0000-0000-0000-00000000a002', 'maria@example.com'),
  ('00000000-0000-0000-0000-00000000a003', 'jorge@example.com'),
  ('00000000-0000-0000-0000-00000000a004', 'hipotecas@example.com'),
  ('00000000-0000-0000-0000-00000000a005', 'luis@example.com'),
  ('00000000-0000-0000-0000-00000000a006', 'carlos@example.com'),
  ('00000000-0000-0000-0000-00000000a007', 'laura@example.com'),
  ('00000000-0000-0000-0000-00000000a008', 'rafael@example.com'),
  ('00000000-0000-0000-0000-00000000a009', 'ops@example.com');

insert into public.profiles (id, full_name, country) values
  ('00000000-0000-0000-0000-00000000a001', 'Ana Pérez', 'DO'),
  ('00000000-0000-0000-0000-00000000a002', 'María Santos', 'DO'),
  ('00000000-0000-0000-0000-00000000a003', 'Jorge Díaz', 'DO'),
  ('00000000-0000-0000-0000-00000000a004', 'Equipo Hipotecas', 'DO'),
  ('00000000-0000-0000-0000-00000000a005', 'Luis Gómez', 'DO'),
  ('00000000-0000-0000-0000-00000000a006', 'Carlos Martínez', 'US'),
  ('00000000-0000-0000-0000-00000000a007', 'Laura Gómez', 'DO'),
  ('00000000-0000-0000-0000-00000000a008', 'Rafael Núñez', 'DO'),
  ('00000000-0000-0000-0000-00000000a009', 'Milo Operaciones', 'DO');

insert into public.profile_contacts (user_id, email, phone, whatsapp) values
  ('00000000-0000-0000-0000-00000000a001', 'ana@example.com', '+18090000001', '+18090000001'),
  ('00000000-0000-0000-0000-00000000a006', 'carlos@example.com', '+12120000006', '+12120000006'),
  ('00000000-0000-0000-0000-00000000a007', 'laura@example.com', '+18090000007', '+18090000007');

-- Organizations (the trigger adds the creator as owner and opens an org wallet).
insert into public.organizations (id, name, kind, rnc, verification_status, created_by, fee_plan) values
  ('00000000-0000-0000-0000-0000000b0001', 'Banco Ejemplo', 'bank', '1-00-00001-1', 'verified', '00000000-0000-0000-0000-00000000a004', null),
  ('00000000-0000-0000-0000-0000000b0002', 'Inversiones Ejemplo', 'lender', '1-00-00002-2', 'verified', '00000000-0000-0000-0000-00000000a005', 'lender_amount'),
  ('00000000-0000-0000-0000-0000000b0003', 'Grupo Ejemplo SRL', 'company', '1-00-00003-3', 'verified', '00000000-0000-0000-0000-00000000a002', null);

insert into public.user_roles (user_id, role, org_id, verification_status, details) values
  ('00000000-0000-0000-0000-00000000a001', 'agent', null, 'verified', '{"zones": ["Piantini", "Naco", "Bávaro"], "agency": "Independiente"}'),
  ('00000000-0000-0000-0000-00000000a002', 'commercial', '00000000-0000-0000-0000-0000000b0003', 'verified', '{}'),
  ('00000000-0000-0000-0000-00000000a003', 'business', null, 'verified', '{"sector": "Restaurante"}'),
  ('00000000-0000-0000-0000-00000000a004', 'bank', '00000000-0000-0000-0000-0000000b0001', 'verified', '{}'),
  ('00000000-0000-0000-0000-00000000a005', 'lender', '00000000-0000-0000-0000-0000000b0002', 'verified', '{}'),
  ('00000000-0000-0000-0000-00000000a006', 'buyer', null, 'verified', '{"budget": 250000, "needs_financing": true}'),
  ('00000000-0000-0000-0000-00000000a007', 'renter', null, 'verified', '{"type": "long_term"}'),
  ('00000000-0000-0000-0000-00000000a008', 'buyer', null, 'verified', '{}'),
  ('00000000-0000-0000-0000-00000000a009', 'admin', null, 'verified', '{}');

update public.wallets set credit_limit = 5000 where owner_org_id = '00000000-0000-0000-0000-0000000b0001';

insert into public.listings (id, kind, status, owner_id, listing_agent_id, org_id, created_by, title, description,
                             price, price_period, bedrooms, bathrooms, area_m2, parking, sector, city, province, lat, lng, attributes) values
  ('00000000-0000-0000-0000-0000000c0001', 'sale', 'active', '00000000-0000-0000-0000-00000000a008', '00000000-0000-0000-0000-00000000a001', null,
   '00000000-0000-0000-0000-00000000a001', 'Apartamento de 3 habitaciones en Piantini', 'Piso alto, balcón, 2 parqueos.',
   245000, 'total', 3, 2.5, 145, 2, 'Piantini', 'Santo Domingo', 'Distrito Nacional', 18.4719, -69.9389, '{}'),
  ('00000000-0000-0000-0000-0000000c0002', 'sale', 'active', null, '00000000-0000-0000-0000-00000000a001', null,
   '00000000-0000-0000-0000-00000000a001', 'Villa con piscina en Cap Cana', 'Frente al campo de golf.',
   890000, 'total', 4, 4.5, 420, 3, 'Cap Cana', 'Punta Cana', 'La Altagracia', 18.4400, -68.4100, '{}'),
  ('00000000-0000-0000-0000-0000000c0003', 'long_term_rent', 'active', '00000000-0000-0000-0000-00000000a008', '00000000-0000-0000-0000-00000000a001', null,
   '00000000-0000-0000-0000-00000000a001', 'Apartamento de 1 habitación en Naco', 'Amueblado, cerca de todo.',
   950, 'month', 1, 1, 60, 1, 'Naco', 'Santo Domingo', 'Distrito Nacional', 18.4790, -69.9300, '{}'),
  ('00000000-0000-0000-0000-0000000c0004', 'commercial_rent', 'active', null, null, '00000000-0000-0000-0000-0000000b0003',
   '00000000-0000-0000-0000-00000000a002', 'Nave industrial en Haina', '2 muelles de carga, 9 m de altura libre.',
   9, 'm2_month', null, null, 2400, 10, 'Haina', 'Bajos de Haina', 'San Cristóbal', 18.4150, -70.0300, '{"land_use": "industrial"}'),
  ('00000000-0000-0000-0000-0000000c0005', 'business_sale', 'active', '00000000-0000-0000-0000-00000000a003', null, null,
   '00000000-0000-0000-0000-00000000a003', 'Restaurante en la Zona Colonial', 'Operando, con contrato de alquiler vigente.',
   450000, 'total', null, null, 220, 0, 'Zona Colonial', 'Santo Domingo', 'Distrito Nacional', 18.4730, -69.8840,
   '{"business_sector": "Restaurante", "nda_required": true}'),
  ('00000000-0000-0000-0000-0000000c0006', 'short_term_rent', 'active', '00000000-0000-0000-0000-00000000a008', null, null,
   '00000000-0000-0000-0000-00000000a008', 'Villa frente al mar en Las Terrenas', 'Para 6 personas, con parqueo techado.',
   180, 'night', 3, 3, 200, 1, 'Las Terrenas', 'Las Terrenas', 'Samaná', 19.3100, -69.5400, '{"max_guests": 6}');

-- Extra facts for the property page, and a second Piantini-area flat so "similar homes" has a match.
update public.listings set attributes = '{"maintenance_monthly": 180, "year_built": 2019, "floor": 9, "property_type": "apartment"}'
 where id = '00000000-0000-0000-0000-0000000c0001';
insert into public.listings (id, kind, status, listing_agent_id, created_by, title, description, price, price_period,
                             bedrooms, bathrooms, area_m2, parking, sector, city, province, lat, lng, attributes) values
  ('00000000-0000-0000-0000-0000000c0007', 'sale', 'active', '00000000-0000-0000-0000-00000000a001', '00000000-0000-0000-0000-00000000a001',
   'Apartamento de 3 habitaciones en Naco', 'Torre con gimnasio y planta full.', 262000, 'total', 3, 3, 160, 2,
   'Naco', 'Santo Domingo', 'Distrito Nacional', 18.4785, -69.9325, '{"maintenance_monthly": 210}');

insert into public.valuations (listing_id, estimate, low, high, model_version) values
  ('00000000-0000-0000-0000-0000000c0001', 238000, 226000, 251000, 'v0-manual');

insert into public.lender_offers (id, org_id, name, annual_total_rate, max_amount, max_term_months, collateral, daily_lead_cap) values
  ('00000000-0000-0000-0000-0000000d0001', '00000000-0000-0000-0000-0000000b0001', 'Hipoteca vivienda', 10.50, 500000, 240, '{hipoteca}', 8),
  ('00000000-0000-0000-0000-0000000d0002', '00000000-0000-0000-0000-0000000b0002', 'Préstamo puente', 18.00, 60000, 24, '{hipoteca,vehiculo}', 2);

-- Wallets with sample balances (top-ups recorded as if the payment webhook confirmed them).
insert into public.wallets (owner_user_id) values
  ('00000000-0000-0000-0000-00000000a001'), ('00000000-0000-0000-0000-00000000a003'), ('00000000-0000-0000-0000-00000000a006');
select public.post_ledger_entry(w.id, 'topup', 42.50, null, null, null, 'seed-topup-ana')
  from public.wallets w where w.owner_user_id = '00000000-0000-0000-0000-00000000a001';
select public.post_ledger_entry(w.id, 'topup', 60.00, null, null, null, 'seed-topup-jorge')
  from public.wallets w where w.owner_user_id = '00000000-0000-0000-0000-00000000a003';
select public.post_ledger_entry(w.id, 'topup', 220.00, null, null, null, 'seed-topup-lender')
  from public.wallets w where w.owner_org_id = '00000000-0000-0000-0000-0000000b0002';

insert into public.subscriptions (wallet_id, product_code, listing_id, zone, started_on)
select w.id, x.code, x.listing, x.zone, current_date
from public.wallets w,
  (values ('agent_pro', null::uuid, null::text),
          ('listing_boost', '00000000-0000-0000-0000-0000000c0002'::uuid, null),
          ('zone_share', null, 'Piantini')) as x(code, listing, zone)
where w.owner_user_id = '00000000-0000-0000-0000-00000000a001';
