// Illustrative demo inventory for investor walkthroughs. Prices of homes and Select assets come from public
// asking prices seen on 4 Dec 2026 (sources in milo/docs/demo-inventory.md); everything else is made up.
// The businesses for sale are invented entirely.
import type { FinancialYear, Kind, Listing, Period } from './types';

type Row = [Kind, string, string, number, number | null, number | null, number | null, number, number, string, number?];

const HOMES: Row[] = [
  ['sale', 'Apartamento', 'Naco', 230000, 2, 2, 114, -69.9285, 18.4815, 'Con inquilino', 226000],
  ['sale', 'Apartamento', 'Naco', 275000, 2, 2.5, 165, -69.924, 18.4765, '2 parqueos', 270000],
  ['sale', 'Apartamento', 'Piantini', 220000, 2, 2, 101, -69.938, 18.4785, 'Bajó 6%', 224000],
  ['sale', 'Apartamento amueblado', 'Piantini', 290000, 2, 2.5, 145, -69.9345, 18.4762, 'Amueblado', 284000],
  ['sale', 'Apartamento', 'Piantini', 325000, 3, 3, 146, -69.9392, 18.4738, 'Con inquilino', 318000],
  ['sale', 'Apartamento', 'Piantini', 260000, 3, 2.5, 180, -69.9338, 18.4728, 'Edificio clásico', 262000],
  ['long_term_rent', 'Apartamento amueblado', 'Evaristo Morales', 1200, 1, 1, 72, -69.9385, 18.4815, 'Mantenimiento incluido'],
  ['long_term_rent', 'Apartamento', 'Evaristo Morales', 950, 1, 1, 64, -69.933, 18.4815, 'Línea blanca'],
  ['long_term_rent', 'Apartamento', 'Evaristo Morales', 1100, 2, 2, 95, -69.9384, 18.485, 'Piscina y gym'],
  ['long_term_rent', 'Apartamento a estrenar', 'Evaristo Morales', 1500, 2, 2, 110, -69.9328, 18.485, 'Nuevo'],
  ['long_term_rent', 'Apartamento', 'Evaristo Morales', 1400, 3, 2.5, 160, -69.9356, 18.4836, 'Mantenimiento incluido'],
  ['long_term_rent', 'Apartamento', 'Naco', 1250, 2, 2, 114, -69.9262, 18.479, ''],
  ['short_term_rent', 'Loft colonial', 'Zona Colonial', 120, 1, 1, 60, -69.8862, 18.4748, 'Superanfitrión'],
  ['short_term_rent', 'Apartamento con vista', 'Piantini', 145, 2, 2, 95, -69.9368, 18.4762, ''],
  ['short_term_rent', 'Estudio', 'Gazcue', 85, 1, 1, 40, -69.9065, 18.4652, 'Nuevo'],
];

const period = (k: Kind): Period => (k === 'long_term_rent' || k === 'commercial_rent' ? 'month' : k === 'short_term_rent' ? 'night' : 'total');

const homes: Listing[] = HOMES.map((r, i) => ({
  id: 'demo-h' + (i + 1), kind: r[0], title: r[1] + ' en ' + r[2], price: r[3], currency: 'USD', period: period(r[0]),
  beds: r[4], baths: r[5], area: r[6], parking: r[0] === 'sale' ? (r[9] === '2 parqueos' ? 2 : 1) : 1,
  sector: r[2], city: 'Santo Domingo', lng: r[7], lat: r[8], badge: r[9] || undefined, value: r[10],
  description: 'Ejemplo ilustrativo basado en un anuncio público. Fotos, metrajes no publicados y demás detalles son de muestra.',
  attributes: { type: r[1] }, titleVerified: r[0] === 'sale' && i % 2 === 0, photos: [], demo: true,
}));

const SELECT: [Kind, string, string, string, number, string, number | null, number, number, Listing['select'], string][] = [
  ['commercial_rent', 'Dos naves en parque de zona franca', 'San Isidro', 'Santo Domingo Este', 5.75, 'm2_month', 7300, -69.79, 18.505, 'free_zone',
    'Para operar con incentivos de la Ley 8-90 el inquilino necesita su propio permiso del CNZFE.'],
  ['commercial_rent', 'Nave nueva con estatus de zona franca', 'Autopista Duarte', 'Santo Domingo Oeste', 23500, 'month', 2350, -69.99, 18.52, 'free_zone',
    'Naves de 1,600 a 5,300 m² en el mismo parque. Contrato con garantía bancaria.'],
  ['commercial_sale', 'Solar de esquina con naves', 'Santo Domingo Este', 'Santo Domingo Este', 772438, 'total', 791, -69.83, 18.49, 'commercial',
    'Tasación de enero 2026 en el expediente. Verificar deslinde, no gravamen y uso de suelo.'],
  ['commercial_rent', 'Nave industrial sobre autopista', 'Autopista Las Américas', 'Santo Domingo Este', 6500, 'month', 750, -69.8, 18.45, 'commercial',
    'Fuera de zona franca: aplica ITBIS al alquiler.'],
];
const select: Listing[] = SELECT.map((r, i) => ({
  id: 'demo-s' + (i + 1), kind: r[0], title: r[1], sector: r[2], city: r[3], price: r[4], currency: 'USD', period: r[5] as Period,
  beds: null, baths: null, area: r[6], parking: null, lng: r[7], lat: r[8], select: r[9], description: r[10],
  attributes: {}, titleVerified: false, photos: [], demo: true, badge: r[9] === 'free_zone' ? 'Zona franca' : 'Comercial',
}));

// [id, type, title, sector, city, lng, lat, price, revenue x3 (k), cash flow x3 (k), employees, since, premises, seller financing %, training weeks, reason]
const BIZ: [string, string, string, string, string, number, number, number, number[], number[], number, number, string, number, number, string][] = [
  ['r1', 'Restaurante', 'Restaurante con terraza en la Zona Colonial', 'Ciudad Colonial', 'Santo Domingo', -69.8845, 18.4735, 450000, [760, 820, 900], [205, 229, 272], 22, 2014, 'leased:6', 40, 6, 'Los dueños se retiran'],
  ['g1', 'Gimnasio', 'Gimnasio con 600 socios activos', 'Naco', 'Santo Domingo', -69.926, 18.479, 180000, [205, 224, 240], [66, 75, 84], 9, 2016, 'leased:4', 30, 4, 'El dueño se muda al exterior'],
  ['f1', 'Ferretería', 'Ferretería con flota de reparto', 'Los Jardines', 'Santiago', -70.69, 19.45, 620000, [1210, 1320, 1400], [198, 214, 236], 18, 2005, 'owned', 20, 8, 'Sucesión familiar'],
  ['l1', 'Lavandería', 'Lavandería industrial para hoteles', 'Zona Franca Las Américas', 'Santo Domingo Este', -69.75, 18.45, 950000, [920, 1010, 1100], [268, 301, 330], 35, 2012, 'leased:8', 0, 8, 'El dueño se enfoca en otro proyecto'],
  ['p1', 'Farmacia', 'Farmacia de barrio con delivery', 'Bella Vista', 'Santo Domingo', -69.94, 18.455, 260000, [540, 575, 610], [84, 90, 98], 8, 2009, 'leased:5', 25, 4, 'La dueña se retira'],
  ['h1', 'Hostal', 'Hostal boutique de 9 habitaciones', 'Las Terrenas', 'Samaná', -69.54, 19.31, 540000, [262, 288, 310], [139, 151, 168], 7, 2017, 'owned', 30, 6, 'Los dueños regresan a Europa'],
  ['c1', 'Colmado', 'Colmado con delivery y licencia de alcohol', 'Los Prados', 'Santo Domingo', -69.955, 18.475, 95000, [342, 361, 380], [44, 48, 52], 5, 2011, 'leased:3', 50, 2, 'El dueño abre otro negocio'],
];

const businesses: Listing[] = BIZ.map(b => ({
  id: 'demo-b' + b[0], kind: 'business_sale', title: b[2], sector: b[3], city: b[4], lng: b[5], lat: b[6], price: b[7], currency: 'USD', period: 'total',
  beds: null, baths: null, area: null, parking: null, titleVerified: false, photos: [], demo: true,
  badge: b[13] ? 'Financia ' + b[13] + '%' : 'Contado',
  description: 'Ejemplo ilustrativo: negocio y cifras inventados para la demostración.',
  attributes: { business_sector: b[1], employees: b[10], established_year: b[11], real_estate: b[12].split(':')[0], lease_years_left: Number(b[12].split(':')[1] || 0),
    seller_financing_pct: b[13], training_weeks: b[14], reason_for_sale: b[15], revenue_k: b[8], cash_flow_k: b[9] },
}));

// A few illustrative promotions, so the badges show in the demo search.
const today = new Date().toISOString().slice(0, 10);
const PROMOS: Record<string, Listing['promos']> = {
  'demo-h1': [{ code: 'launch_price', pct: 3, since: today }],
  'demo-h3': [{ code: 'closing_costs', pct: 2, since: today }],
  'demo-h15': [{ code: 'new_listing', pct: 20, since: today }, { code: 'weekly', pct: 10, since: today }],
  'demo-h7': [{ code: 'first_month', pct: 50, since: today }],
  'demo-bg1': [{ code: 'launch_price', pct: 5, since: today }],
};
export const DEMO_LISTINGS: Listing[] = [...homes, ...select, ...businesses].map(l => PROMOS[l.id] ? { ...l, promos: PROMOS[l.id] } : l);

const R1: number[][] = [[760, 270, 152, 58, 31, 10, 38, 46, 4, 15, 0, 22], [820, 287, 164, 60, 33, 12, 41, 48, 6, 15, 0, 28], [900, 306, 175, 62, 35, 14, 44, 50, 8, 15, 0, 32]];
const COGS: Record<string, number> = { Restaurante: 0.34, Gimnasio: 0.04, 'Ferretería': 0.68, 'Lavandería': 0.22, Farmacia: 0.71, Hostal: 0.12, Colmado: 0.76 };

/** Three fiscal years per demo business. The restaurant is spelled out; the others are split from revenue and cash flow. */
export function demoFinancials(l: Listing): FinancialYear[] {
  const a = l.attributes as { revenue_k: number[]; cash_flow_k: number[]; business_sector: string };
  const rows = l.id === 'demo-br1' ? R1.map(r => r.map(v => v * 1000)) : a.revenue_k.map((rk, i) => {
    const rv = rk * 1000, r1 = (x: number) => Math.round(x / 1000) * 1000;
    const own = r1(rv * 0.06), add = r1(rv * 0.008), cogs = r1(rv * (COGS[a.business_sector] ?? 0.3));
    const ebitda = a.cash_flow_k[i] * 1000 - own - add, opex = rv - cogs - ebitda - own;
    const sp = [0.5, 0.18, 0.12, 0.05].map(x => r1(opex * x)), dep = r1(rv * 0.02);
    return [rv, cogs, sp[0], sp[1], sp[2], sp[3], opex - sp[0] - sp[1] - sp[2] - sp[3], own, add, dep, 0, Math.max(0, r1((ebitda - dep) * 0.27))];
  });
  return rows.map((r, i) => ({ year: 2023 + i, months: 12, source: 'tax_return', revenue: r[0], cogs: r[1], payroll: r[2], rent: r[3], utilities: r[4],
    marketing: r[5], otherOpex: r[6], ownerComp: r[7], addbacks: r[8], depreciation: r[9], interest: r[10], incomeTax: r[11] }));
}
