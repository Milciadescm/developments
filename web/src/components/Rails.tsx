"use client";

import { motion } from "motion/react";
import { useEffect, useState } from "react";
import { BTC_FALLBACK, DEMO_DEPOSIT, btcPrice, inAsset, rail, rankRails } from "@/lib/rails";
import { useApp } from "@/lib/store";
import type { Certificate, Company, Rail } from "@/lib/types";
import { errMsg } from "./Modal";

export const allowedRails = (c: Company): Rail[] => [
  ...(c.methods.local ? ["bank_local" as Rail] : []),
  ...(c.methods.intl ? ["bank_intl" as Rail] : []),
  ...(c.methods.crypto ? (["usdc_solana", "usdc_polygon", "usdt_trc20", "lightning", "btc"] as Rail[]) : []),
];

const money = (n: number) => n < 1 ? `US$${n.toFixed(2)}` : `US$${n.toLocaleString("es-DO", { maximumFractionDigits: 0 })}`;

/** Compare payment rails for an amount and pick one. Highlights the recommended (fast and cheap) route. */
export function RailPicker({ usd, allowed, value, onChange }: {
  usd: number; allowed: Rail[]; value: Rail | null; onChange: (r: Rail | null) => void;
}) {
  const [holds, setHolds] = useState(false);
  const { list, best, cheapest, fastest } = rankRails(usd, allowed, holds);
  useEffect(() => { if (!value && best) onChange(best.key); }, [value, best, onChange]);
  return (
    <div style={{ display: "grid", gap: 10 }}>
      {best && (
        <motion.div className="reco" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
          <b>Ruta recomendada: {best.name}</b>
          <span className="muted small">Costo est. {money(best.cost)} · {best.time.toLowerCase()}. {best.note}</span>
        </motion.div>
      )}
      <div className="checks"><label>
        <input type="checkbox" checked={holds} onChange={(e) => { setHolds(e.target.checked); onChange(null); }} />
        Ya tengo USDC, USDT o BTC (sin costo de conversión)
      </label></div>
      <div className="rails" role="radiogroup" aria-label="Forma de pago">
        {list.map((r) => (
          <label key={r.key} className={`rail${value === r.key ? " on" : ""}${r.fits ? "" : " off"}`}>
            <input type="radio" name="rail" checked={value === r.key} disabled={!r.fits} onChange={() => onChange(r.key)} />
            <span className="rn"><b>{r.name}</b>
              <span className="tags">
                {best?.key === r.key && <i className="tag gold">Recomendada</i>}
                {cheapest?.key === r.key && <i className="tag">Más barata</i>}
                {fastest?.key === r.key && <i className="tag">Más rápida</i>}
                {!r.fits && <i className="tag bad">Hasta {money(r.max!)}</i>}
              </span>
            </span>
            <span className="rc"><b>{money(r.cost)}</b><span className="muted small">{r.time}</span></span>
          </label>
        ))}
      </div>
      <p className="note" style={{ textAlign: "left" }}>Costos y tiempos estimados para comparar, no son cotizaciones. Incluyen comisión de red o banco y, si no tiene cripto, el costo típico de comprarla en un exchange.</p>
    </div>
  );
}

/** How to pay a purchase on its rail, and the "Ya pagué" step. Demo: deposit details are placeholders. */
export function PayNow({ cert, onDone }: { cert: Certificate; onDone?: () => void }) {
  const { fmt, sb, refresh, toast } = useApp();
  const r = rail(cert.pay_rail ?? "bank_local");
  const usd = cert.m2 * cert.price_m2;
  const [btc, setBtc] = useState({ usd: BTC_FALLBACK, live: false });
  const [tx, setTx] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { if (r.asset === "BTC") btcPrice().then(setBtc); }, [r.asset]);
  const amt = inAsset(r, usd, btc.usd);
  async function paid() {
    setBusy(true); setErr(null);
    const { error } = await sb.rpc("cp_mark_paid", { p_cert: cert.id, p_tx: tx });
    setBusy(false);
    if (error) { setErr(errMsg(error)); return; }
    toast("Pago informado. El banco lo confirmará."); await refresh(); onDone?.();
  }
  return (
    <div style={{ display: "grid", gap: 12 }}>
      <div className="calc">
        <span>Forma de pago</span><b>{r.name}</b>
        <span>Monto</span><b>{fmt.M(usd)}</b>
        {amt && <><span>En {r.asset}</span><b>{amt}</b></>}
        {r.asset === "BTC" && <><span>Precio BTC</span><b>US${btc.usd.toLocaleString("es-DO")} {btc.live ? "(en vivo)" : "(referencia)"}</b></>}
        <span>Referencia</span><b>{cert.reference}</b>
        <span>{r.group === "crypto" ? "Dirección" : "Destino"}</span><b style={{ fontFamily: "ui-monospace, monospace", wordBreak: "break-all" }}>{DEMO_DEPOSIT[r.key]}</b>
      </div>
      <p className="note demo-note" style={{ textAlign: "left" }}>DEMO: no envíe dinero. Los datos de pago son de prueba y no reciben fondos.</p>
      {cert.status === "pending_payment" && <>
        <label>{r.group === "crypto" ? "Hash de la transacción" : "Número de comprobante"} (opcional)
          <input value={tx} onChange={(e) => setTx(e.target.value)} autoComplete="off" spellCheck={false}
            placeholder={r.group === "crypto" ? "0x… / firma / txid" : "Comprobante del banco"} /></label>
        {err && <p className="err" role="alert">{err}</p>}
        <div className="acts"><button className="btn gold" type="button" disabled={busy} onClick={paid}>{busy ? "Enviando…" : "Ya pagué"}</button></div>
      </>}
    </div>
  );
}
