export type Kind = 'sale' | 'long_term_rent' | 'short_term_rent' | 'commercial_sale' | 'commercial_rent' | 'business_sale' | 'project';
export type Mode = 'buy' | 'rent' | 'short' | 'select' | 'business';
export type Period = 'total' | 'month' | 'night' | 'm2_month';
export type Currency = 'USD' | 'DOP';

export interface Listing {
  id: string;
  kind: Kind;
  title: string;
  description: string;
  price: number;
  currency: Currency;
  period: Period;
  beds: number | null;
  baths: number | null;
  area: number | null;
  parking: number | null;
  sector: string;
  city: string;
  lat: number | null;
  lng: number | null;
  attributes: Record<string, unknown>;
  titleVerified: boolean;
  photos: string[];          // public URLs; empty = Milo's drawn placeholder
  badge?: string;
  promos?: Promo[];
  value?: number;            // Valor Estimado Milo
  select?: 'commercial' | 'free_zone' | 'hospitality';
  demo?: boolean;
}

export interface Teaser {
  fiscalYear: number;
  yearsReported: number;
  currency: Currency;
  askingPrice: number;
  revenue: number;
  cashFlow: number;
  ebitda: number;
  priceToCashFlow: number | null;
  priceToRevenue: number | null;
  growthPct: number | null;
}

/** One fiscal year of a business, as the seller files it. */
export interface FinancialYear {
  year: number;
  months: number;
  source: 'owner_declared' | 'tax_return' | 'reviewed' | 'audited';
  revenue: number; cogs: number; payroll: number; rent: number; utilities: number; marketing: number;
  otherOpex: number; ownerComp: number; addbacks: number; depreciation: number; interest: number; incomeTax: number;
}

export interface User { id: string; name: string; email: string; demo?: boolean }

export interface Promo { code: 'new_listing' | 'weekly' | 'monthly' | 'early_bird' | 'last_minute' | 'first_month' | 'launch_price' | 'closing_costs'; pct: number; since?: string }

/** One of my listings, with what Milo's review has done so far. */
export interface MyListing extends Listing {
  review: 'draft' | 'in_review' | 'changes_requested' | 'approved';
  live: boolean;            // visible in search (listed on submit; paused if Milo asks for changes)
  reviewNotes?: string;
  submittedAt?: string;
  capacity?: 'owner' | 'authorized_agent' | 'attorney_in_fact';
  docs: { type: string; status: 'pending' | 'verified' | 'rejected' }[];
}

export type PartnerKind = 'agent' | 'lender';
export interface PartnerStatus { status: 'available' | 'submitted' | 'in_review' | 'approved' | 'rejected' | 'active'; plan?: string; premium?: boolean; notes?: string }

export interface Draft {
  purpose: 'sale' | 'rent' | 'short' | 'commercial' | 'business';
  commercialMode: 'sale' | 'rent';
  capacity: 'owner' | 'authorized_agent' | 'attorney_in_fact';
  title: string; description: string;
  sector: string; city: string; street: string; lat: number; lng: number;
  type: string; beds: number; baths: number; parking: number; area: number; year: number;
  price: number; currency: Currency;
  terms: Record<string, unknown>;
  financials: FinancialYear | null;
  photos: File[];
  sworn: boolean;
  promos: Promo[];
}

export type LoiFinancing = 'cash' | 'bank_mortgage' | 'private_loan';
