-- Sample data matching the HTML prototype: two companies, four farms, 12 months
-- of cycles, projects and permits. Values are placeholders, not real figures.

insert into public.cp_products(key, name, unit, emoji) values
  ('pina',  'Piña',  'kg',        '🍍'),
  ('carne', 'Carne', 'kg en pie', '🐂'),
  ('leche', 'Leche', 'L',         '🥛')
on conflict (key) do nothing;

insert into public.cp_companies(id, name, share, wht, min_m2, prods) values
  ('cp', 'Coopropiña',    0.60, 0.08, 5000, '{pina}'),
  ('ap', 'Asopropimopla', 0.60, 0.08, 5000, '{carne,leche}')
on conflict (id) do nothing;

insert into public.cp_farms(company_id, name, location, product, area_m2, price_m2, yield_m2, unit_price, unit_cost)
select * from (values
  ('cp', 'Finca La Esperanza',  'Buenos Aires de Puntarenas', 'pina',  1200000, 6.00, 0.65,   0.30, 0.200),
  ('cp', 'Finca Los Laureles',  'Buenos Aires de Puntarenas', 'pina',   800000, 6.00, 0.62,   0.30, 0.205),
  ('ap', 'Hacienda El Roble',   'Pérez Zeledón',              'carne', 2500000, 0.15, 0.0015, 2.20, 1.400),
  ('ap', 'Lechería San Isidro', 'Pérez Zeledón',              'leche',  900000, 2.00, 0.135,  0.55, 0.420)
) v(company_id, name, location, product, area_m2, price_m2, yield_m2, unit_price, unit_cost)
where not exists (select 1 from public.cp_farms f where f.name = v.name);

-- 12 monthly cycles per farm ending last month, with seasonality and noise.
-- The newest month is left 'reported' so Administración has something to verify.
with f as (
  select f.*, row_number() over (order by name) as k,
         case product when 'pina' then 0.25 when 'carne' then 0.10 else 0.15 end as amp
    from public.cp_farms f
), m as (
  select i, (date_trunc('month', now()) - make_interval(months => 12 - i))::date as month
    from generate_series(0, 11) i
), u as (
  select f.id as farm_id, m.i, m.month, f.unit_price, f.unit_cost,
         round(f.area_m2 * f.yield_m2 * (1 + f.amp * sin((extract(month from m.month) - 3) / 12 * 2 * pi())
                                           + 0.08 * sin(m.i * 7 + f.k))) as units, f.k
    from f cross join m
)
insert into public.cp_cycles(farm_id, month, units, revenue, cost, status, verified_at, distributed)
select farm_id, month, units,
       round(units * unit_price * (1 + 0.04 * sin(i * 3 + k))),
       round(units * unit_cost  * (1 + 0.05 * cos(i * 5 + k))),
       case when i = 11 then 'reported' else 'verified' end,
       case when i = 11 then null else month + interval '1 month 5 days' end,
       i < 10
  from u
on conflict (farm_id, month) do nothing;

insert into public.cp_projects(company_id, title, product, area_m2, goal, status, permits, summary, created_at)
select * from (values
  ('cp', 'Finca Las Brisas: ampliación de 600.000 m² de piña MD-2', 'pina', 600000, 3600000, 'open',
   '{"ambiental":true,"suelo":true,"agua":true}'::jsonb,
   'Nuevo bloque de siembra junto a Finca La Esperanza, compartiendo su planta empacadora. Primera cosecha estimada 16 meses después de la siembra.',
   now() - interval '3 months'),
  ('ap', 'Sala de ordeño y tanque de frío de 20.000 L', 'leche', 900000, 850000, 'funded',
   '{"ambiental":true,"suelo":true,"agua":true}'::jsonb,
   'Mejora la calidad de la leche de Lechería San Isidro y reduce pérdidas por descomposición.',
   now() - interval '6 months'),
  ('ap', 'Pastoreo rotativo silvopastoril en 1.500.000 m²', 'carne', 1500000, 225000, 'review',
   '{"ambiental":true,"suelo":true,"agua":false}'::jsonb,
   'Cercas vivas, árboles de sombra y rotación de apartos en Hacienda El Roble.',
   now() - interval '1 month'),
  ('cp', 'Piloto de fertirriego por goteo en 200.000 m²', 'pina', 200000, 480000, 'submitted',
   '{"ambiental":false,"suelo":true,"agua":false}'::jsonb,
   'Piloto para reducir fertilizante y agua por kilo de fruta en Finca Los Laureles.',
   now())
) v(company_id, title, product, area_m2, goal, status, permits, summary, created_at)
where not exists (select 1 from public.cp_projects p where p.title = v.title);

insert into public.cp_permits(company_id, farm_id, kind, issuer, number, expires_on)
select v.company_id, f.id, v.kind, v.issuer, v.number, (now() + make_interval(days => v.days))::date
  from (values
    ('cp', 'Finca La Esperanza',  'Viabilidad ambiental',                   'Autoridad ambiental',       'VA-2291', 410),
    ('cp', 'Finca La Esperanza',  'Registro de aplicación de agroquímicos', 'Ministerio de Agricultura', 'AG-0874',  38),
    ('cp', 'Finca Los Laureles',  'Viabilidad ambiental',                   'Autoridad ambiental',       'VA-2410', -12),
    ('cp', 'Finca Los Laureles',  'Concesión de agua',                      'Autoridad de aguas',        'CA-1130', 220),
    ('cp', null,                  'Inscripción de la cooperativa',          'Registro de cooperativas',  'RC-0042', 900),
    ('ap', 'Hacienda El Roble',   'Certificado veterinario de operación',   'Servicio de salud animal',  'SA-5521',  25),
    ('ap', 'Hacienda El Roble',   'Registro de movilización de ganado',     'Servicio de salud animal',  'MG-7810', 160),
    ('ap', 'Lechería San Isidro', 'Permiso sanitario de funcionamiento',    'Ministerio de Salud',       'PS-3307',  75),
    ('ap', 'Lechería San Isidro', 'Concesión de agua',                      'Autoridad de aguas',        'CA-1388', 300),
    ('ap', null,                  'Inscripción de la cooperativa',          'Registro de cooperativas',  'RC-0057', 640)
  ) v(company_id, farm, kind, issuer, number, days)
  left join public.cp_farms f on f.name = v.farm
 where not exists (select 1 from public.cp_permits p where p.number = v.number);
