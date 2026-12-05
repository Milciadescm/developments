import type { Network, Rail } from "./types";

/**
 * Payment rails for buying certificates and receiving payouts.
 * Fees and times are INDICATIVE estimates for comparison only, not quotes:
 * network fees move with congestion, and banks and exchanges set their own charges.
 *   fixed: network or bank fee per transfer, in US$
 *   pct:   conversion spread to get into the asset (on-ramp), as a fraction of the amount
 *   mins:  typical time until the issuer can confirm the payment
 *   max:   practical per-payment ceiling, if any
 */
export interface RailInfo {
  key: Rail; name: string; asset: string; group: "bank" | "crypto";
  fixed: number; pct: number; mins: number; time: string; max?: number; note: string;
}

export const RAILS: RailInfo[] = [
  { key: "bank_local", name: "Transferencia local (ACH)", asset: "RD$ / US$", group: "bank", fixed: 1, pct: 0, mins: 240, time: "Mismo día hábil",
    note: "Sin conversión si paga desde un banco dominicano." },
  { key: "bank_intl", name: "Transferencia internacional (SWIFT)", asset: "US$", group: "bank", fixed: 35, pct: 0.005, mins: 2880, time: "1 a 3 días hábiles",
    note: "Más cargos de bancos intermediarios." },
  { key: "usdc_solana", name: "USDC en Solana", asset: "USDC", group: "crypto", fixed: 0.01, pct: 0.002, mins: 0.5, time: "Segundos",
    note: "Dólar digital: sin volatilidad. Comisión de red de centavos." },
  { key: "usdc_polygon", name: "USDC en Polygon", asset: "USDC", group: "crypto", fixed: 0.05, pct: 0.002, mins: 1, time: "~1 minuto",
    note: "Dólar digital: sin volatilidad. Comisión de red de centavos." },
  { key: "usdt_trc20", name: "USDT en Tron (TRC-20)", asset: "USDT", group: "crypto", fixed: 1.5, pct: 0.002, mins: 2, time: "1 a 3 minutos",
    note: "Muy usado en la región. Comisión de red de 1 a 3 US$." },
  { key: "lightning", name: "Bitcoin Lightning", asset: "BTC", group: "crypto", fixed: 0.01, pct: 0.005, mins: 0.1, time: "Segundos", max: 5000,
    note: "Ideal para montos pequeños. El precio de BTC varía." },
  { key: "btc", name: "Bitcoin (on-chain)", asset: "BTC", group: "crypto", fixed: 2, pct: 0.005, mins: 30, time: "10 a 60 minutos",
    note: "La comisión sube con la congestión. El precio de BTC varía." },
];
export const rail = (k: Rail) => RAILS.find((r) => r.key === k)!;
export const NETWORKS = RAILS.filter((r) => r.group === "crypto").map((r) => ({ key: r.key as Network, name: r.name, asset: r.asset }));

/** Estimated cost in US$ of moving `usd` over a rail. holdsCrypto: the payer already holds the asset (no on-ramp spread). */
export const railCost = (r: RailInfo, usd: number, holdsCrypto = false) =>
  r.fixed + (r.group === "crypto" && holdsCrypto ? 0 : r.pct * usd);

export type Ranked = RailInfo & { cost: number; fits: boolean };

/**
 * Rank rails for an amount: cheapest first, then fastest. The recommended route is the
 * fastest one that costs about the same as the cheapest (within US$5 or 0.05% of the amount,
 * whichever is larger): cheapest always, and fastest when speed is nearly free.
 * Rails whose ceiling is below the amount are listed but not recommended.
 */
export function rankRails(usd: number, allowed: Rail[], holdsCrypto = false) {
  const list: Ranked[] = RAILS.filter((r) => allowed.includes(r.key))
    .map((r) => ({ ...r, cost: railCost(r, usd, holdsCrypto), fits: !r.max || usd <= r.max }))
    .sort((a, b) => Number(b.fits) - Number(a.fits) || a.cost - b.cost || a.mins - b.mins);
  const ok = list.filter((r) => r.fits);
  const cheapest = ok[0];
  const fastest = [...ok].sort((a, b) => a.mins - b.mins || a.cost - b.cost)[0];
  const slack = Math.max(5, usd * 0.0005);
  const best = cheapest && ok.filter((r) => r.cost <= cheapest.cost + slack).sort((a, b) => a.mins - b.mins || a.cost - b.cost)[0];
  return { list, best, cheapest, fastest };
}

/** Demo deposit details per rail. Deliberately not valid addresses: no real funds can be sent in the demo. */
export const DEMO_DEPOSIT: Record<Rail, string> = {
  bank_local: "Banco del emisor · cuenta DEMO-0000",
  bank_intl: "SWIFT DEMOXXXX · cuenta DEMO-0000",
  usdc_solana: "DEMO-solana-no-enviar-fondos",
  usdc_polygon: "DEMO-polygon-no-enviar-fondos",
  usdt_trc20: "DEMO-tron-no-enviar-fondos",
  lightning: "DEMO-lnbc-no-pagar",
  btc: "DEMO-bc1-no-enviar-fondos",
};

/** BTC/USD reference price. Tries CoinGecko from the browser; falls back to a fixed reference if blocked. */
export const BTC_FALLBACK = 90000;
export async function btcPrice(): Promise<{ usd: number; live: boolean }> {
  try {
    const r = await fetch("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd", { cache: "no-store" });
    const j = await r.json();
    const usd = Number(j?.bitcoin?.usd);
    if (usd > 0) return { usd, live: true };
  } catch {}
  return { usd: BTC_FALLBACK, live: false };
}

/** Amount in the rail's asset for a US$ amount. */
export function inAsset(r: RailInfo, usd: number, btcUsd: number) {
  if (r.asset === "BTC") return `${(usd / btcUsd).toFixed(8)} BTC`;
  if (r.group === "crypto") return `${usd.toLocaleString("es-DO", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${r.asset}`;
  return null;
}
