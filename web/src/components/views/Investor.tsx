"use client";

import { motion } from "motion/react";
import { useMemo, useState } from "react";
import { estYield, monthBars, upcoming } from "@/lib/calc";
import { useApp } from "@/lib/store";
import type { Farm } from "@/lib/types";
import { BalanceCard } from "../BalanceCard";
import { EarningsChart } from "../EarningsChart";
import { Modal, Stagger, errMsg, item } from "../Modal";

const METHOD = { remitly: "Remitly", cheque: "Cheque", transfer: "Transferencia" } as const;

export function useInvestor() {
  const { data } = useApp();
  return useMemo(() => {
    const certs = data.certs.filter((c) => c.owner === data.me.id);
    const payouts = data.payouts.filter((p) => p.owner === data.me.id);
    const up = upcoming(certs, payouts, data.cycles, data.farms, data.companies);
    const capital = certs.reduce((a, c) => a + c.m2 * c.price_m2, 0);
    const upT = up.reduce((a, u) => a + u.amount, 0);
    const paid = payouts.filter((p) => p.status !== "pending").reduce((a, p) => a + p.amount, 0);
    return { certs, payouts, up, capital, upT, paid, bars: monthBars(payouts, up) };
  }, [data]);
}

export function InvestorHome() {
  const { data, fmt } = useApp();
  const v = useInvestor();
  const m2 = v.certs.reduce((a, c) => a + c.m2, 0);
  const next = v.up.filter((u) => u.kind === "pending").sort((a, b) => (a.month < b.month ? -1 : 1))[0];
  return (
    <>
      <BalanceCard label="Saldo actual" usd={v.capital + v.upT} format={fmt.M}
        alt={`Cobro por ${METHOD[data.me.payout_method ?? "cheque"]}${next ? ` · próximo pago ${fmt.M(next.amount)}` : ""}`}
        rows={[["Capital en certificados", fmt.M(v.capital)], ["Pagos próximos", fmt.M(v.upT)], ["Cobrado a la fecha", fmt.M(v.paid)]]}
        actions={[{ href: "/app/invertir", label: "Invertir", gold: true }, { href: "/app/ciclos", label: "Ver ciclos" }]} />
      <Stagger className="kpis">
        <motion.div variants={item} className="kpi"><b>{fmt.num(m2)} m²</b><span>en producción</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{v.certs.length}</b><span>certificados</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(v.paid)}</b><span>cobrado</span></motion.div>
      </Stagger>
      <section className="sec"><EarningsChart bars={v.bars} payouts={v.payouts} up={v.up} farms={data.farms} cycles={data.cycles} fmt={fmt} /></section>
      <section className="sec">
        <div className="sechead"><h2>Mis certificados</h2></div>
        {v.certs.length === 0 && <p className="card empty">Aún no tiene certificados. Elija una finca en Invertir.</p>}
        <Stagger className="grid">
          {v.certs.map((c) => {
            const f = data.farms.find((x) => x.id === c.farm_id)!;
            const co = data.companies.find((x) => x.id === f.company_id)!;
            const p = data.products.find((x) => x.key === f.product);
            return (
              <motion.div variants={item} key={c.id} className="card lot" whileHover={{ y: -4 }}>
                <h3>{p?.emoji} {f.name}</h3>
                <dl>
                  <dt>Cooperativa</dt><dd>{co.name}</dd>
                  <dt>Área</dt><dd>{fmt.num(c.m2)} m²</dd>
                  <dt>Capital</dt><dd>{fmt.M(c.m2 * c.price_m2)}</dd>
                  <dt>Desde</dt><dd>{c.purchased_month.slice(0, 7)}</dd>
                  <dt>Rendimiento est.</dt><dd>{fmt.pct(estYield(f, co, data.cycles))} anual</dd>
                </dl>
              </motion.div>
            );
          })}
        </Stagger>
      </section>
    </>
  );
}

export function Invest() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const [sel, setSel] = useState<Farm | null>(null);
  const [m2, setM2] = useState(5000);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const farms = data.farms.filter((f) => data.companies.find((c) => c.id === f.company_id)?.mods.invest);
  const co = sel && data.companies.find((c) => c.id === sel.company_id)!;
  const left = sel ? sel.area_m2 - (data.sold[sel.id]?.sold ?? 0) : 0;
  async function buy() {
    if (!sel) return;
    setBusy(true); setErr(null);
    const { error } = await sb.rpc("cp_buy", { p_farm: sel.id, p_m2: m2 });
    setBusy(false);
    if (error) { setErr(errMsg(error)); return; }
    setSel(null); toast(`Certificado emitido: ${fmt.num(m2)} m² en ${sel.name}`); await refresh();
  }
  return (
    <>
      <div className="sechead"><h1>Invertir</h1><p className="muted">Compre metros cuadrados de producción. Cobra desde el mes siguiente a la compra.</p></div>
      <Stagger className="grid">
        {farms.map((f) => {
          const c = data.companies.find((x) => x.id === f.company_id)!;
          const p = data.products.find((x) => x.key === f.product);
          const sold = data.sold[f.id]?.sold ?? 0;
          return (
            <motion.div variants={item} key={f.id} className="card lot" whileHover={{ y: -4, rotateX: 2 }}>
              <h3>{p?.emoji} {f.name}</h3>
              <p className="muted small">{c.name} · {f.location}</p>
              <div className="meter" aria-label={`Vendido ${fmt.pct(sold / f.area_m2)}`}>
                <motion.i initial={{ width: 0 }} animate={{ width: `${(sold / f.area_m2) * 100}%` }} transition={{ duration: 1, ease: "easeOut" }} />
              </div>
              <dl>
                <dt>Producto</dt><dd>{p?.name}</dd>
                <dt>Área total</dt><dd>{fmt.num(f.area_m2)} m²</dd>
                <dt>Disponible</dt><dd>{fmt.num(f.area_m2 - sold)} m²</dd>
                <dt>Precio por m²</dt><dd>{fmt.unit(f.price_m2)}</dd>
                <dt>Rendimiento est.</dt><dd>{fmt.pct(estYield(f, c, data.cycles))} anual</dd>
              </dl>
              <button className="btn" type="button" onClick={() => { setSel(f); setM2(Math.max(c.min_m2, 50000)); setErr(null); }}>Comprar m²</button>
            </motion.div>
          );
        })}
      </Stagger>
      <Modal open={!!sel} onClose={() => setSel(null)} title={sel ? `Certificado · ${sel.name}` : ""}>
        {sel && co && (
          <div style={{ display: "grid", gap: 14 }}>
            <label>Metros cuadrados (mínimo {fmt.num(co.min_m2)})
              <input type="number" min={co.min_m2} max={left} step={1000} value={m2} onChange={(e) => setM2(+e.target.value)} />
            </label>
            <div className="calc">
              <span>Precio</span><b>{fmt.M(m2 * sel.price_m2)}</b>
              <span>Rendimiento anual est.</span><b>{fmt.M(m2 * sel.price_m2 * estYield(sel, co, data.cycles))}</b>
              <span>Participación inversionista</span><b>{fmt.pct(co.share)}</b>
              <span>Retención</span><b>{fmt.pct(co.wht)}</b>
            </div>
            <p className="note">Estimado a partir de los últimos 3 ciclos verificados. No es una garantía.</p>
            {err && <p className="err" role="alert">{err}</p>}
            <div className="acts">
              <button className="btn ghost" type="button" onClick={() => setSel(null)}>Cancelar</button>
              <button className="btn gold" type="button" disabled={busy || m2 < co.min_m2 || m2 > left} onClick={buy}>{busy ? "Emitiendo…" : "Confirmar compra"}</button>
            </div>
          </div>
        )}
      </Modal>
    </>
  );
}
