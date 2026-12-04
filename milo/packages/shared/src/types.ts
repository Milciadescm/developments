// Mirrors the Postgres enums in supabase/migrations. Keep in step when a migration changes them.

export const APP_ROLES = ['agent', 'commercial', 'business', 'bank', 'lender', 'buyer', 'renter', 'admin'] as const;
export type AppRole = (typeof APP_ROLES)[number];

export type Tier = 'pros' | 'capital' | 'end_users';
export const ROLE_TIER: Record<Exclude<AppRole, 'admin'>, Tier> = {
  agent: 'pros', commercial: 'pros', business: 'pros',
  bank: 'capital', lender: 'capital',
  buyer: 'end_users', renter: 'end_users',
};

export const ROLE_LABEL_ES: Record<AppRole, string> = {
  agent: 'Agente inmobiliario', commercial: 'Inmuebles comerciales', business: 'Negocios en venta',
  bank: 'Banco', lender: 'Prestamista privado', buyer: 'Comprador', renter: 'Inquilino', admin: 'Milo',
};

export type ListingKind = 'sale' | 'long_term_rent' | 'short_term_rent' | 'commercial_sale' | 'commercial_rent' | 'business_sale' | 'project';
export type DealScenario = 'owner_direct' | 'agent_listing' | 'co_broker' | 'platform_referral';
export type DealStage = 'offer' | 'offer_accepted' | 'title_check' | 'promise_signed' | 'escrow_funded' | 'notary_signed' | 'closed' | 'cancelled';
export type InquiryStatus = 'new' | 'answered' | 'visit_scheduled' | 'closed';
export type Currency = 'USD' | 'DOP';

export const DEAL_STAGES_IN_ORDER: DealStage[] = ['offer', 'offer_accepted', 'title_check', 'promise_signed', 'escrow_funded', 'notary_signed', 'closed'];

export const DEAL_STAGE_LABEL_ES: Record<DealStage, string> = {
  offer: 'Oferta', offer_accepted: 'Oferta aceptada', title_check: 'Revisión de título',
  promise_signed: 'Promesa de venta firmada', escrow_funded: 'Inicial en fideicomiso',
  notary_signed: 'Firma ante notario', closed: 'Cerrado', cancelled: 'Cancelado',
};
