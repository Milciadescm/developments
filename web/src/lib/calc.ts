import type { Certificate, Company, Cycle, Farm, Payout } from "./types";
import { addM, thisMonth, ym } from "./money";

export const npm = (c: Cycle, f: Farm) => (c.revenue - c.cost) / f.area_m2;

export function estYield(f: Farm, co: Company, cycles: Cycle[]) {
  const v = cycles.filter((c) => c.farm_id === f.id && c.status === "verified")
    .sort((a, b) => (a.month < b.month ? -1 : 1)).slice(-3);
  if (!v.length) return 0;
  const avg = v.reduce((a, c) => a + npm(c, f), 0) / v.length;
  return (avg * 12 / f.price_m2) * co.share * (1 - co.wht);
}

export interface UpItem { month: string; farm: Farm; amount: number; kind: "pending" | "verified" | "reported" }

/** Upcoming payouts: distributed but unpaid, plus estimates for cycles not yet distributed. */
export function upcoming(
  certs: Certificate[], payouts: Payout[], cycles: Cycle[], farms: Farm[], companies: Company[],
): UpItem[] {
  const F = new Map(farms.map((f) => [f.id, f]));
  const C = new Map(companies.map((c) => [c.id, c]));
  const out: UpItem[] = [];
  for (const p of payouts) {
    if (p.status !== "pending") continue;
    const cy = cycles.find((c) => c.id === p.cycle_id);
    const f = cy && F.get(cy.farm_id);
    if (f) out.push({ month: ym(p.pay_month), farm: f, amount: Number(p.amount), kind: "pending" });
  }
  for (const k of certs) {
    if (k.status !== "issued") continue;
    const f = F.get(k.farm_id), co = f && C.get(f.company_id);
    if (!f || !co) continue;
    for (const cy of cycles) {
      if (cy.farm_id !== f.id || cy.distributed || cy.status === "returned") continue;
      if (cy.month <= k.purchased_month) continue;
      const amt = Math.max(0, npm(cy, f)) * k.m2 * co.share * (1 - co.wht);
      out.push({ month: addM(cy.month, 1), farm: f, amount: amt, kind: cy.status === "verified" ? "verified" : "reported" });
    }
  }
  return out;
}

export interface MonthBar { month: string; paid: number; up: number }

export function monthBars(payouts: Payout[], up: UpItem[], span = 18): MonthBar[] {
  const end = addM(thisMonth(), 2);
  const months = Array.from({ length: span }, (_, i) => addM(end, i - span + 1));
  return months.map((m) => ({
    month: m,
    paid: payouts.filter((p) => p.status !== "pending" && ym(p.pay_month) === m).reduce((a, p) => a + Number(p.amount), 0),
    up: up.filter((u) => u.month === m).reduce((a, u) => a + u.amount, 0),
  }));
}
