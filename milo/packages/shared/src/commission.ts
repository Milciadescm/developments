import type { DealScenario } from './types.ts';

// Same rules as public.commission_rules / public.commission_split in the database.
// Percentage points of the sale price. Buyer pays 2.5%, owner pays 2.5%.
export const COMMISSION_RULES: Record<DealScenario, { platform: number; listingAgent: number; buyerAgent: number }> = {
  owner_direct:      { platform: 5,   listingAgent: 0,    buyerAgent: 0 },
  agent_listing:     { platform: 1.5, listingAgent: 3.5,  buyerAgent: 0 },
  co_broker:         { platform: 1.5, listingAgent: 1.75, buyerAgent: 1.75 },
  platform_referral: { platform: 2,   listingAgent: 0,    buyerAgent: 3 },
};

export interface CommissionSplit {
  total: number;
  buyerPays: number;
  ownerPays: number;
  platform: number;
  listingAgent: number;
  buyerAgent: number;
  ownerNets: number;
  buyerAllIn: number;   // price + buyer's 2.5% (+ 3% transfer tax when asked)
}

// Work in cents so the parts always add up exactly; the platform absorbs rounding.
const cents = (n: number) => Math.round(n * 100);

export function commissionSplit(price: number, scenario: DealScenario, opts: { includeTransferTax?: boolean } = {}): CommissionSplit {
  if (!Number.isFinite(price) || price <= 0) throw new Error('invalid_price');
  const r = COMMISSION_RULES[scenario];
  const p = cents(price);
  const total = Math.round(p * 0.05);
  const buyerPays = Math.round(p * 0.025);
  const listingAgent = Math.round((p * r.listingAgent) / 100);
  const buyerAgent = Math.round((p * r.buyerAgent) / 100);
  const platform = total - listingAgent - buyerAgent;
  const tax = opts.includeTransferTax ? Math.round(p * 0.03) : 0;
  const out = {
    total, buyerPays, ownerPays: total - buyerPays, platform, listingAgent, buyerAgent,
    ownerNets: p - (total - buyerPays), buyerAllIn: p + buyerPays + tax,
  };
  return Object.fromEntries(Object.entries(out).map(([k, v]) => [k, v / 100])) as unknown as CommissionSplit;
}

// Fixed-rate monthly payment, same formula as public.loan_payment.
export function loanPayment(amount: number, annualRatePct: number, months: number): number {
  if (annualRatePct === 0) return Math.round((amount / months) * 100) / 100;
  const i = annualRatePct / 1200;
  return Math.round(((amount * i) / (1 - (1 + i) ** -months)) * 100) / 100;
}

export function formatMoney(amount: number, currency: 'USD' | 'DOP' = 'USD'): string {
  const prefix = currency === 'USD' ? 'US$' : 'RD$';
  return `${prefix} ${amount.toLocaleString('en-US', { maximumFractionDigits: amount % 1 ? 2 : 0, minimumFractionDigits: amount % 1 ? 2 : 0 })}`;
}
