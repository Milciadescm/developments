// Promotions an owner can switch on at the end of publishing (Airbnb-style) and change later.
// Mirrors public.promotion_types in the database.
import { money } from './format';
import type { Kind, Listing, Promo } from './types';

export interface PromoType { code: Promo['code']; kinds: Kind[]; min: number; max: number; options: number[]; suggested: number; name: string; summary: string; recommended?: boolean }

export const PROMO_TYPES: PromoType[] = [
  { code: 'new_listing', kinds: ['short_term_rent'], min: 10, max: 30, options: [10, 15, 20, 30], suggested: 20, name: 'Oferta de nuevo anuncio', summary: 'Descuento en las 3 primeras reservas. Los anuncios nuevos con descuento consiguen sus primeras reseñas más rápido.', recommended: true },
  { code: 'weekly', kinds: ['short_term_rent'], min: 5, max: 40, options: [5, 10, 15, 20], suggested: 10, name: 'Descuento semanal', summary: 'Estadías de 7 noches o más.' },
  { code: 'monthly', kinds: ['short_term_rent'], min: 10, max: 60, options: [15, 20, 30, 40], suggested: 20, name: 'Descuento mensual', summary: 'Estadías de 28 noches o más: nómadas digitales y dominicanos de visita.' },
  { code: 'early_bird', kinds: ['short_term_rent'], min: 5, max: 25, options: [5, 10, 15], suggested: 10, name: 'Reserva anticipada', summary: 'Reservas hechas con 30 días o más de antelación.' },
  { code: 'last_minute', kinds: ['short_term_rent'], min: 5, max: 25, options: [5, 10, 15], suggested: 10, name: 'Última hora', summary: 'Reservas para los próximos 7 días; llena las noches vacías.' },
  { code: 'first_month', kinds: ['long_term_rent', 'commercial_rent'], min: 10, max: 100, options: [25, 50, 100], suggested: 50, name: 'Descuento en el primer mes', summary: 'Se aplica a la primera renta del contrato. 100% = primer mes gratis.', recommended: true },
  { code: 'launch_price', kinds: ['sale', 'commercial_sale', 'project', 'business_sale'], min: 2, max: 15, options: [3, 5, 10], suggested: 5, name: 'Precio de lanzamiento', summary: 'Rebaja visible durante los primeros 30 días: el anuncio muestra el precio anterior tachado.', recommended: true },
  { code: 'closing_costs', kinds: ['sale', 'commercial_sale', 'project'], min: 1, max: 3, options: [1, 2, 3], suggested: 2, name: 'Aporte a gastos de cierre', summary: 'Pagas parte de los gastos de cierre del comprador (traspaso, notario), en % del precio. Atrae a quien compra con hipoteca.' },
];

export const promoTypesFor = (k: Kind) => PROMO_TYPES.filter(t => t.kinds.includes(k));
export const promoType = (code: string) => PROMO_TYPES.find(t => t.code === code);

const daysSince = (d?: string) => d ? Math.floor((Date.now() - new Date(d + 'T00:00:00').getTime()) / 86_400_000) : 0;

/** Promotions still running: the launch price lasts 30 days. */
export const activePromos = (l: Pick<Listing, 'promos'>) => (l.promos || []).filter(p => p.code !== 'launch_price' || daysSince(p.since) < 30);

/** Price after a running launch price, or null. */
export function launchPrice(l: Pick<Listing, 'promos' | 'price'>): number | null {
  const p = activePromos(l).find(x => x.code === 'launch_price');
  return p ? Math.round(l.price * (1 - p.pct / 100)) : null;
}

/** Short label for cards and badges. */
export function promoLabel(p: Promo, l?: Pick<Listing, 'price' | 'currency'>): string {
  switch (p.code) {
    case 'new_listing': return `${p.pct}% en las 3 primeras reservas`;
    case 'weekly': return `${p.pct}% por semana`;
    case 'monthly': return `${p.pct}% por mes`;
    case 'early_bird': return `${p.pct}% reservando con tiempo`;
    case 'last_minute': return `${p.pct}% de última hora`;
    case 'first_month': return p.pct >= 100 ? 'Primer mes gratis' : `${p.pct}% menos el primer mes`;
    case 'launch_price': return `Lanzamiento: ${p.pct}% menos`;
    case 'closing_costs': return l ? `Vendedor aporta ${money(l.price * p.pct / 100, l.currency)} al cierre` : `Vendedor aporta ${p.pct}% al cierre`;
  }
}
