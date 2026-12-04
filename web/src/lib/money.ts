import type { Currency } from "./types";

export const CURS: Record<Currency, { s: string; loc: string; n: string }> = {
  DOP: { s: "RD$", loc: "es-DO", n: "Pesos RD$" },
  USD: { s: "US$", loc: "en-US", n: "Dólares US$" },
  CRC: { s: "₡", loc: "es-CR", n: "Colones ₡" },
};
// Reference rates per US$ (placeholders; the user edits them in Perfil).
export const DEFAULT_RATES: Record<Currency, number> = { USD: 1, DOP: 63, CRC: 505 };

export type Fmt = ReturnType<typeof makeFmt>;

export function makeFmt(cur: Currency, rates: Record<Currency, number>) {
  const r = cur === "USD" ? 1 : rates[cur] || 1;
  const nf = (n: number, d: number) =>
    Number(n).toLocaleString(CURS[cur].loc, { minimumFractionDigits: d, maximumFractionDigits: d });
  const sym = CURS[cur].s;
  // Balances in millions: RD$180.09 M. Under 100 000 shows in full.
  const M = (usd: number) => {
    const v = usd * r, a = Math.abs(v), s = v < 0 ? "−" : "";
    return a >= 1e5 ? `${s}${sym}${nf(a / 1e6, 2)} M` : `${s}${sym}${nf(a, a < 100 ? 2 : 0)}`;
  };
  const unit = (usd: number) => sym + nf(usd * r, Math.abs(usd * r) < 1 ? 3 : 2);
  return {
    cur, sym, rate: r, M, unit,
    conv: (usd: number) => usd * r,
    toUSD: (v: number) => v / r,
    num: (n: number) => nf(n, 0),
    pct: (n: number) => nf(n * 100, 1) + " %",
  };
}

const MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
const MESL = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
export const ym = (d: string) => d.slice(0, 7);
export const mShort = (d: string) => MES[+d.slice(5, 7) - 1];
export const mLong = (d: string) => `${MESL[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
export const addM = (d: string, k: number) => {
  const y = +d.slice(0, 4), m = +d.slice(5, 7) - 1 + k;
  const yy = y + Math.floor(m / 12), mm = ((m % 12) + 12) % 12;
  return `${yy}-${String(mm + 1).padStart(2, "0")}`;
};
export const thisMonth = () => new Date().toISOString().slice(0, 7);
