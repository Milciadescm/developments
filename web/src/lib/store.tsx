"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { createClient } from "./supabase/client";
import { DEFAULT_RATES, makeFmt, type Fmt } from "./money";
import type { Audit, BankAccount, Certificate, Company, Currency, Cycle, Farm, Payout, Permit, Product, Profile, Project, Request, RequestEvent } from "./types";

export interface Data {
  me: Profile;
  email: string;
  companies: Company[];
  products: Product[];
  farms: Farm[];
  cycles: Cycle[];
  certs: Certificate[];     // own certificates (investor) or the company's (staff/admin)
  payouts: Payout[];
  projects: Project[];
  permits: Permit[];
  raised: Record<string, { raised: number; backers: number }>;
  sold: Record<string, { sold: number; holders: number }>;
  myPledges: { project_id: string; amount: number; created_at: string }[];
  bank: BankAccount | null;          // own payout account
  banks: BankAccount[];              // Administración: every investor's account
  people: Profile[];                 // profiles visible to the user (all for Administración and the bank)
  requests: Request[];               // requests the user can see (own, company, or all for Administración)
  events: RequestEvent[];
  audit: Audit[];                    // bank and Administración: everything; others: own actions
}

type Ctx = {
  data: Data;
  fmt: Fmt;
  rates: Record<Currency, number>;
  setRates: (r: Record<Currency, number>) => void;
  setCurrency: (c: Currency) => Promise<void>;
  brand: "gy" | "inv";
  setBrand: (b: "gy" | "inv") => void;
  refresh: () => Promise<void>;
  sb: ReturnType<typeof createClient>;
  toast: (msg: string) => void;
  toastMsg: string | null;
};

const C = createContext<Ctx | null>(null);
export const useApp = () => {
  const v = useContext(C);
  if (!v) throw new Error("useApp outside provider");
  return v;
};

const PREFS = "coopropina-web-prefs";
const num = <T extends object>(rows: T[] | null, keys: (keyof T)[]) =>
  (rows ?? []).map((r) => {
    const o = { ...r };
    keys.forEach((k) => ((o as Record<keyof T, unknown>)[k] = Number(r[k])));
    return o;
  });

async function load(sb: ReturnType<typeof createClient>): Promise<Data | "noprofile" | null> {
  const { data: u } = await sb.auth.getUser();
  if (!u.user) return null;
  const { data: me } = await sb.from("cp_profiles").select("*").eq("id", u.user.id).maybeSingle();
  if (!me) return "noprofile";
  const [co, pr, fa, cy, ce, pa, pj, pe, ra, so, pl, bk, pp, rq, ev, au] = await Promise.all([
    sb.from("cp_companies").select("*").order("name"),
    sb.from("cp_products").select("*"),
    sb.from("cp_farms").select("*").order("name"),
    sb.from("cp_cycles").select("*").order("month"),
    sb.from("cp_certificates").select("*").order("created_at"),
    sb.from("cp_payouts").select("*").order("pay_month"),
    sb.from("cp_projects").select("*").order("created_at", { ascending: false }),
    sb.from("cp_permits").select("*").order("expires_on"),
    sb.rpc("cp_project_raised"),
    sb.rpc("cp_farm_sold"),
    sb.from("cp_pledges").select("project_id,amount,created_at").eq("owner", u.user.id),
    sb.from("cp_bank_accounts").select("*"),
    sb.from("cp_profiles").select("*"),
    sb.from("cp_requests").select("*").order("updated_at", { ascending: false }),
    sb.from("cp_request_events").select("*").order("at"),
    sb.from("cp_audit").select("*").order("at", { ascending: false }).limit(300),
  ]);
  const banks = (bk.data ?? []) as BankAccount[];
  return {
    me: me as Profile,
    email: u.user.email ?? "",
    companies: num((co.data ?? []) as Company[], ["share", "wht", "min_m2"]),
    products: (pr.data ?? []) as Product[],
    farms: num((fa.data ?? []) as Farm[], ["area_m2", "price_m2", "yield_m2", "unit_price", "unit_cost"]),
    cycles: num((cy.data ?? []) as Cycle[], ["units", "revenue", "cost"]),
    certs: num((ce.data ?? []) as Certificate[], ["m2", "price_m2"]),
    payouts: num((pa.data ?? []) as Payout[], ["amount"]),
    projects: num((pj.data ?? []) as Project[], ["area_m2", "goal"]),
    permits: (pe.data ?? []) as Permit[],
    raised: Object.fromEntries(((ra.data ?? []) as { project_id: string; raised: number; backers: number }[])
      .map((r) => [r.project_id, { raised: Number(r.raised), backers: Number(r.backers) }])),
    sold: Object.fromEntries(((so.data ?? []) as { farm_id: string; sold_m2: number; holders: number }[])
      .map((r) => [r.farm_id, { sold: Number(r.sold_m2), holders: Number(r.holders) }])),
    bank: banks.find((b) => b.owner === u.user!.id) ?? null,
    banks,
    people: (pp.data ?? []) as Profile[],
    requests: ((rq.data ?? []) as Request[]).map((r) => ({ ...r, amount: r.amount == null ? null : Number(r.amount) })),
    events: (ev.data ?? []) as RequestEvent[],
    audit: (au.data ?? []) as Audit[],
    myPledges: num((pl.data ?? []) as { project_id: string; amount: number; created_at: string }[], ["amount"]),
  };
}

export function AppProvider({ children, fallback, onNoProfile }: {
  children: ReactNode; fallback: ReactNode; onNoProfile?: () => ReactNode;
}) {
  const sb = useMemo(() => createClient(), []);
  const [data, setData] = useState<Data | "noprofile" | null | undefined>(undefined);
  const [rates, setRatesS] = useState(DEFAULT_RATES);
  const [brand, setBrandS] = useState<"gy" | "inv">("gy");
  const [toastMsg, setToast] = useState<string | null>(null);

  useEffect(() => {
    try {
      const p = JSON.parse(localStorage.getItem(PREFS) || "{}");
      if (p.rates) setRatesS({ ...DEFAULT_RATES, ...p.rates });
      if (p.brand) setBrandS(p.brand);
    } catch {}
  }, []);
  useEffect(() => {
    document.documentElement.dataset.brand = brand;
    localStorage.setItem(PREFS, JSON.stringify({ rates, brand }));
  }, [rates, brand]);

  const refresh = useCallback(async () => setData(await load(sb)), [sb]);
  useEffect(() => { refresh(); }, [refresh]);

  const toast = useCallback((m: string) => {
    setToast(m);
    window.setTimeout(() => setToast((x) => (x === m ? null : x)), 3200);
  }, []);

  if (data === undefined || data === null) return <>{fallback}</>;
  if (data === "noprofile") return <>{onNoProfile?.() ?? fallback}</>;

  const fmt = makeFmt(data.me.currency, rates);
  const setCurrency = async (c: Currency) => {
    setData({ ...data, me: { ...data.me, currency: c } });
    await sb.from("cp_profiles").update({ currency: c }).eq("id", data.me.id);
  };
  return (
    <C.Provider value={{ data, fmt, rates, setRates: setRatesS, setCurrency, brand, setBrand: setBrandS, refresh, sb, toast, toastMsg }}>
      {children}
    </C.Provider>
  );
}
