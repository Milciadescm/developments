import type { Currency, FinancialYear, Kind, Listing, Mode, Period } from './types';

export const money = (n: number, c: Currency = 'USD') => (c === 'DOP' ? 'RD$' : 'US$') + Math.round(n).toLocaleString('en-US');
/** Price per m²: cents when it is under 100 (land: US$3.90/m², not US$4). */
export const perM2 = (n: number, c: Currency = 'USD') => n >= 100 ? money(n, c)
  : (c === 'DOP' ? 'RD$' : 'US$') + n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const TAREA_M2 = 628.86;
export type AreaUnit = 'tareas' | 'ha';
/** Land is large when it is over 2 ha; then it is shown in tareas (or hectares) and acres. */
export const isLand = (m2: number) => m2 > 20000;
const n1 = (n: number) => n.toLocaleString('en-US', { maximumFractionDigits: 1 });
/** Area in the chosen land unit: "405 tareas" or "25.5 ha". */
export const landText = (m2: number, u: AreaUnit = 'tareas') =>
  u === 'ha' ? n1(m2 / 10000) + ' ha' : Math.round(m2 / TAREA_M2).toLocaleString('en-US') + ' tareas';
/** Area as people say it: m² for homes; tareas or hectares, plus acres, for land over 2 ha. */
export const areaText = (m2: number, u: AreaUnit = 'tareas') => isLand(m2)
  ? landText(m2, u) + ' · ' + Math.round(m2 / 4046.86).toLocaleString('en-US') + ' acres'
  : m2.toLocaleString('en-US') + ' m²';

export const short = (n: number, c: Currency = 'USD') => {
  const p = c === 'DOP' ? 'RD$' : 'US$';
  if (n >= 1e6) return p + (n / 1e6).toFixed(n % 1e6 === 0 ? 0 : n >= 1e7 ? 0 : 2).replace(/\.?0+$/, '') + 'M';
  if (n >= 1e4) return p + Math.round(n / 1000) + 'k';
  if (n >= 1000) return p + (n / 1000).toFixed(1).replace(/\.0$/, '') + 'k';
  return p + Math.round(n);
};

export const thousands = (n: number) => (n < 0 ? '(' + Math.round(-n / 1000).toLocaleString('en-US') + ')' : Math.round(n / 1000).toLocaleString('en-US'));

export const unit = (p: Period) => (p === 'month' ? '/mes' : p === 'night' ? '/noche' : p === 'm2_month' ? '/m²/mes' : '');

export const MODE_KINDS: Record<Mode, Kind[]> = {
  buy: ['sale', 'project'],
  rent: ['long_term_rent'],
  short: ['short_term_rent'],
  select: ['commercial_sale', 'commercial_rent'],
  business: ['business_sale'],
};

export const MODE_LABEL: Record<Mode, string> = { buy: 'En venta', rent: 'Alquiler', short: 'Corta estadía', select: '✦ Select', business: 'Negocios' };

export const KIND_LABEL: Record<Kind, string> = {
  sale: 'En venta', long_term_rent: 'En alquiler', short_term_rent: 'Corta estadía', commercial_sale: 'Comercial · venta',
  commercial_rent: 'Comercial · alquiler', business_sale: 'Negocio en venta', project: 'Proyecto',
};

export const facts = (l: Listing, u: AreaUnit = 'tareas') =>
  [l.beds != null ? l.beds + ' hab' : '', l.baths != null ? l.baths + ' baños' : '', l.area ? areaText(l.area, u) : '']
    .filter(Boolean).join(' · ');

/** Loan payment: amount, annual rate in %, months. Mirrors public.loan_payment. */
export const payment = (amount: number, rate: number, months: number) => {
  if (amount <= 0) return 0;
  const r = rate / 1200;
  return r === 0 ? amount / months : (amount * r) / (1 - Math.pow(1 + r, -months));
};

/** Estimated monthly cost of a purchase: mortgage at 80%, IPI above the exemption, maintenance and insurance. */
export const monthlyCost = (price: number, downPct = 20, rate = 10.5, years = 20) => {
  const loan = payment(price * (1 - downPct / 100), rate, years * 12);
  const ipi = Math.max(price * 63 - 9_000_000, 0) * 0.01 / 12 / 63; // 1% over RD$9M, in USD at ~63
  const maintenance = 180, insurance = (price * 0.0015) / 12;
  return { loan, ipi, maintenance, insurance, total: loan + ipi + maintenance + insurance };
};

/** Same formulas as the generated columns of public.business_financials. */
export const pnl = (y: FinancialYear) => {
  const grossProfit = y.revenue - y.cogs;
  const ebitda = grossProfit - y.payroll - y.rent - y.utilities - y.marketing - y.otherOpex - y.ownerComp;
  return { grossProfit, ebitda, sde: ebitda + y.ownerComp + y.addbacks, netIncome: ebitda - y.depreciation - y.interest - y.incomeTax };
};
