export type Role = "inv" | "coop" | "admin";
export type Currency = "DOP" | "USD" | "CRC";
export type Method = "local" | "intl";
export type Mods = { invest: boolean; cycles: boolean; projects: boolean; permits: boolean; members: boolean };

export interface Profile {
  id: string; full_name: string | null; role: Role; company_id: string | null;
  currency: Currency; onboarded: boolean;
}
export interface Company {
  id: string; name: string; share: number; wht: number; min_m2: number;
  mods: Mods; methods: Record<Method, boolean>; prods: string[];
}
export interface Product { key: string; name: string; unit: string; emoji: string }
export interface Farm {
  id: string; company_id: string; name: string; location: string | null; product: string;
  area_m2: number; price_m2: number; yield_m2: number; unit_price: number; unit_cost: number;
}
export interface Cycle {
  id: string; farm_id: string; month: string; units: number; revenue: number; cost: number;
  status: "reported" | "verified" | "returned"; note: string | null; distributed: boolean;
}
export interface Certificate {
  id: string; owner: string; farm_id: string; m2: number; price_m2: number; purchased_month: string;
  status: "pending_payment" | "issued" | "cancelled"; reference: string | null; issued_at: string | null; created_at: string;
}
export interface BankAccount {
  owner: string; kind: Method; holder: string; bank: string; country: string;
  account_type: "ahorro" | "corriente" | null; account_number: string; swift: string | null;
  currency: "DOP" | "USD" | "CRC" | "EUR";
}
export const METHOD_LABEL: Record<Method, string> = { local: "Transferencia local", intl: "Transferencia internacional" };
export const mask = (n: string) => "•••• " + n.replace(/\s/g, "").slice(-4);
export interface Payout {
  id: string; certificate_id: string; cycle_id: string; owner: string; amount: number;
  pay_month: string; method: Method; status: "pending" | "sent" | "cashed"; paid_at: string | null;
}
export interface Project {
  id: string; company_id: string; title: string; product: string; area_m2: number; goal: number;
  status: "submitted" | "review" | "changes" | "open" | "funded";
  permits: Record<string, boolean>; summary: string | null; created_at: string;
}
export interface Permit {
  id: string; company_id: string; farm_id: string | null; kind: string; number: string | null;
  issuer: string | null; expires_on: string | null;
}
