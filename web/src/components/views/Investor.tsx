"use client";

import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { estYield, monthBars, upcoming, type UpItem } from "@/lib/calc";
import { mLong } from "@/lib/money";
import { useApp } from "@/lib/store";
import { rail } from "@/lib/rails";
import { METHOD_LABEL, type Certificate, type Farm, type Rail } from "@/lib/types";
import { BalanceCard } from "../BalanceCard";
import { BankForm, accountLine } from "../BankForm";
import { PayNow, RailPicker, allowedRails } from "../Rails";
import { EarningsChart } from "../EarningsChart";
import { Modal, Stagger, errMsg, item } from "../Modal";
import { Tracker, type Step } from "../Tracker";
import { Accounts, Hello } from "./Card";

export function useInvestor() {
  const { data } = useApp();
  return useMemo(() => {
    const mine = data.certs.filter((c) => c.owner === data.me.id);
    const certs = mine.filter((c) => c.status === "issued");
    const pending = mine.filter((c) => c.status === "pending_payment" || c.status === "payment_sent");
    const payouts = data.payouts.filter((p) => p.owner === data.me.id);
    const up = upcoming(certs, payouts, data.cycles, data.farms, data.companies);
    const capital = certs.reduce((a, c) => a + c.m2 * c.price_m2, 0);
    const upT = up.reduce((a, u) => a + u.amount, 0);
    const paid = payouts.filter((p) => p.status !== "pending").reduce((a, p) => a + p.amount, 0);
    return { certs, pending, payouts, up, capital, upT, paid, bars: monthBars(payouts, up) };
  }, [data]);
}

/** Steps of a purchase, from request to first deposit. */
function purchaseSteps(c: Certificate, f: Farm, data: ReturnType<typeof useApp>["data"], fmt: ReturnType<typeof useApp>["fmt"]): Step[] {
  const issued = c.status === "issued";
  const sent = issued || c.status === "payment_sent";
  const r = rail(c.pay_rail ?? "bank_local");
  const firstCycle = issued && data.cycles.some((y) => y.farm_id === f.id && y.status === "verified" && y.month > c.purchased_month);
  const firstPay = data.payouts.some((p) => p.certificate_id === c.id && p.status !== "pending");
  return [
    { label: "Solicitud enviada", note: new Date(c.created_at).toLocaleDateString("es-DO"), done: true },
    { label: "Pago enviado", note: sent ? (c.tx_ref ? `${r.name} · ${c.tx_ref.slice(0, 10)}…` : r.name) : `Envíe ${fmt.M(c.m2 * c.price_m2)} por ${r.name}`, done: sent },
    { label: "Certificado emitido", note: issued ? "Pago confirmado por el banco" : "El banco confirma el pago", done: issued },
    { label: "Primer ciclo verificado", note: issued ? `Ciclos desde ${mLong(c.purchased_month)}` : "Tras la emisión", done: firstCycle },
    { label: "Primer pago recibido", note: "Mes siguiente al ciclo", done: firstPay },
  ];
}

/** Steps of the next payout, from the farm's report to the deposit. */
function payoutSteps(u: UpItem): Step[] {
  const lvl = u.kind === "reported" ? 1 : u.kind === "verified" ? 2 : 3;
  return [
    { label: "Ciclo reportado", note: "Cooperativa", done: lvl >= 1 },
    { label: "Verificado", note: "Administración", done: lvl >= 2 },
    { label: "Distribuido", note: "Monto fijado", done: lvl >= 3 },
    { label: "Depositado", note: `${mLong(u.month + "-15")}`, done: false },
  ];
}

export function InvestorHome() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const cancel = async (id: string) => {
    const { error } = await sb.rpc("cp_cancel_purchase", { p_cert: id });
    if (error) toast(errMsg(error)); else { toast("Solicitud cancelada"); await refresh(); }
  };
  const v = useInvestor();
  const m2 = v.certs.reduce((a, c) => a + c.m2, 0);
  const next = [...v.up].sort((a, b) => (a.month < b.month ? -1 : 1))[0];
  const nextTotal = next ? v.up.filter((u) => u.month === next.month).reduce((a, u) => a + u.amount, 0) : 0;
  const empty = v.certs.length === 0;
  const dest = data.bank ? accountLine(data.bank) : null;
  const [paying, setPaying] = useState<Certificate | null>(null);
  return (
    <>
      <Hello />
      <BalanceCard label="Saldo actual" usd={v.capital + v.upT} format={fmt.M}
        alt={empty ? "Aún no tiene certificados" : dest ? `Pagos a ${dest}` : "Agregue su cuenta de cobro en Perfil"}
        rows={[["Capital en certificados", fmt.M(v.capital)], ["Pagos próximos", fmt.M(v.upT)], ["Cobrado a la fecha", fmt.M(v.paid)]]}
        actions={[{ href: "/app/invertir", label: empty ? "Comprar mi primer certificado" : "Invertir", gold: true }, { href: "/app/estado", label: "Estado de cuenta" }]} />
      <Accounts capital={v.capital} upcoming={v.upT} nextLabel={next ? `Próximo: ${mLong(next.month + "-15")}` : null} />

      {v.pending.length > 0 && (
        <section className="sec">
          <div className="sechead"><h2>Compras en proceso</h2></div>
          <Stagger className="grid" >
            {v.pending.map((c) => {
              const f = data.farms.find((x) => x.id === c.farm_id)!;
              return (
                <motion.div variants={item} key={c.id} className="card" style={{ gridColumn: "1/-1" }}>
                  <div className="ptitle"><h3>{f.name} · {fmt.num(c.m2)} m²</h3><span className={`pill ${c.status === "payment_sent" ? "ok" : "warn"}`}>{c.status === "payment_sent" ? "Pago en confirmación" : "Esperando pago"}</span></div>
                  <Tracker steps={purchaseSteps(c, f, data, fmt)} />
                  <div className="acts" style={{ marginTop: 12 }}>
                    {c.status === "pending_payment" && <>
                      <button className="btn sm ghost" type="button" onClick={() => cancel(c.id)}>Cancelar solicitud</button>
                      <button className="btn sm" type="button" onClick={() => setPaying(c)}>Cómo pagar / Ya pagué</button>
                    </>}
                  </div>
                </motion.div>
              );
            })}
          </Stagger>
          <Modal open={!!paying} onClose={() => setPaying(null)} title="Pagar su compra">
            {paying && <PayNow cert={paying} onDone={() => setPaying(null)} />}
          </Modal>
        </section>
      )}

      {empty ? (
        <section className="sec card">
          <h2>Cómo funciona</h2>
          <p className="muted" style={{ margin: "6px 0 16px" }}>Su saldo empieza en cero. Crece cuando compra metros cuadrados de producción.</p>
          <div className="howto">
            <div><b>Elija una finca</b><span className="muted small">Piña, carne o leche. Vea sus ciclos verificados.</span></div>
            <div><b>Defina los m²</b><span className="muted small">Desde 5.000 m². Precio fijo por m².</span></div>
            <div><b>Pague</b><span className="muted small">Por banco o cripto (USDC, USDT, BTC). Le mostramos la ruta más rápida y barata.</span></div>
            <div><b>Cobre cada mes</b><span className="muted small">En su banco, local o internacional, o en su billetera cripto.</span></div>
          </div>
          <div className="acts" style={{ justifyContent: "flex-start", marginTop: 18 }}>
            <Link className="btn gold" href="/app/invertir">Ver fincas</Link>
            {!data.bank && <Link className="btn ghost" href="/app/perfil">Agregar cuenta de cobro</Link>}
          </div>
        </section>
      ) : (
        <>
          <Stagger className="kpis">
            <motion.div variants={item} className="kpi"><b>{fmt.num(m2)} m²</b><span>en producción</span></motion.div>
            <motion.div variants={item} className="kpi"><b>{v.certs.length}</b><span>certificados</span></motion.div>
            <motion.div variants={item} className="kpi"><b>{fmt.M(v.paid)}</b><span>cobrado</span></motion.div>
          </Stagger>
          {next && (
            <section className="sec card">
              <div className="ptitle"><h2>Próximo pago</h2><b>{fmt.M(nextTotal)}</b></div>
              <p className="muted small">{next.farm.name} · {dest ? `a ${dest}` : "agregue su cuenta de cobro en Perfil"}</p>
              <Tracker steps={payoutSteps(next)} />
            </section>
          )}
          {v.payouts.length + v.up.length > 0
            ? <section className="sec"><EarningsChart bars={v.bars} payouts={v.payouts} up={v.up} farms={data.farms} cycles={data.cycles} fmt={fmt} /></section>
            : <section className="sec card"><h2>Resumen de pagos</h2><p className="muted" style={{ marginTop: 6 }}>Su primer pago llega el mes siguiente al primer ciclo verificado después de la emisión de su certificado. Aquí verá cada pago, pagado y próximo.</p></section>}
          <section className="sec">
            <div className="sechead"><h2>Mis certificados</h2></div>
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
                      <dt>Referencia</dt><dd>{c.reference ?? "—"}</dd>
                      <dt>Rendimiento est.</dt><dd>{fmt.pct(estYield(f, co, data.cycles))} anual</dd>
                    </dl>
                    <Tracker compact steps={purchaseSteps(c, f, data, fmt)} />
                  </motion.div>
                );
              })}
            </Stagger>
          </section>
        </>
      )}
    </>
  );
}

const STEPS = ["Metros", "Cuenta de cobro", "Forma de pago", "Revisar", "Pagar"];

export function Invest() {
  const { data, fmt, sb, refresh } = useApp();
  const [sel, setSel] = useState<Farm | null>(null);
  const [step, setStep] = useState(0);
  const [m2, setM2] = useState(5000);
  const [ok, setOk] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<Certificate | null>(null);
  const [payRail, setPayRail] = useState<Rail | null>(null);
  const farms = data.farms.filter((f) => data.companies.find((c) => c.id === f.company_id)?.mods.invest);
  const co = sel && data.companies.find((c) => c.id === sel.company_id)!;
  const left = sel ? sel.area_m2 - (data.sold[sel.id]?.sold ?? 0) : 0;
  const open = (f: Farm, c: { min_m2: number }) => { setSel(f); setStep(0); setOk(false); setDone(null); setErr(null); setPayRail(null); setM2(Math.max(c.min_m2, 50000)); };
  async function buy() {
    if (!sel) return;
    setBusy(true); setErr(null);
    const { data: r, error } = await sb.rpc("cp_buy", { p_farm: sel.id, p_m2: m2, p_rail: payRail ?? "bank_local" });
    setBusy(false);
    if (error) { setErr(errMsg(error)); return; }
    setDone({ ...(r as Certificate), m2: Number((r as Certificate).m2), price_m2: Number((r as Certificate).price_m2) });
    setStep(4); refresh();
  }
  return (
    <>
      <div className="sechead"><h1>Invertir</h1><p className="muted">Compre metros cuadrados de producción. Cobra desde el mes siguiente a la emisión.</p></div>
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
              <div className="acts"><Link className="btn ghost" href={`/app/fincas/${f.id}`}>Ver finca</Link>
                <button className="btn" type="button" onClick={() => open(f, c)}>Comprar m²</button></div>
            </motion.div>
          );
        })}
      </Stagger>

      <Modal open={!!sel} onClose={() => setSel(null)} title={sel ? `Comprar en ${sel.name}` : ""}>
        {sel && co && (
          <>
            <div className="wiz-head" aria-label={`Paso ${step + 1} de ${STEPS.length}: ${STEPS[step]}`}>
              {STEPS.map((s, i) => <i key={s} className={i <= step ? "on" : ""} title={s} />)}
            </div>
            <p className="muted small" style={{ marginBottom: 12 }}>Paso {step + 1} de {STEPS.length} · {STEPS[step]}</p>
            <AnimatePresence mode="wait">
              <motion.div key={step} initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -30 }} transition={{ duration: 0.25 }}
                style={{ display: "grid", gap: 14 }}>
                {step === 0 && <>
                  <label>Metros cuadrados (mínimo {fmt.num(co.min_m2)}, disponibles {fmt.num(left)})
                    <input type="number" min={co.min_m2} max={left} step={1000} value={m2} onChange={(e) => setM2(+e.target.value)} />
                  </label>
                  <div className="calc">
                    <span>Precio</span><b>{fmt.M(m2 * sel.price_m2)}</b>
                    <span>Rendimiento anual est.</span><b>{fmt.M(m2 * sel.price_m2 * estYield(sel, co, data.cycles))}</b>
                  </div>
                  <div className="acts"><button className="btn" type="button" disabled={m2 < co.min_m2 || m2 > left} onClick={() => setStep(1)}>Continuar</button></div>
                </>}
                {step === 1 && (data.bank ? <>
                  <div className="bankline"><span className="ico">{data.bank.kind === "crypto" ? "₿" : "🏦"}</span><div><b>{accountLine(data.bank)}</b>
                    <div className="muted small">{METHOD_LABEL[data.bank.kind]} · {data.bank.holder} · {data.bank.currency}</div></div></div>
                  <p className="muted small">Aquí recibirá sus pagos mensuales. Puede cambiarla en Perfil.</p>
                  <div className="acts"><button className="btn ghost" type="button" onClick={() => setStep(0)}>Atrás</button>
                    <button className="btn" type="button" onClick={() => setStep(2)}>Usar esta cuenta</button></div>
                </> : <BankForm submitLabel="Guardar y continuar" onSaved={() => setStep(2)}
                  extra={<button className="btn ghost" type="button" onClick={() => setStep(0)}>Atrás</button>} />)}
                {step === 2 && <>
                  <RailPicker usd={m2 * sel.price_m2} allowed={allowedRails(co)} value={payRail} onChange={setPayRail} />
                  <div className="acts"><button className="btn ghost" type="button" onClick={() => setStep(1)}>Atrás</button>
                    <button className="btn" type="button" disabled={!payRail} onClick={() => setStep(3)}>Continuar</button></div>
                </>}
                {step === 3 && <>
                  <div className="calc">
                    <span>Finca</span><b>{sel.name}</b>
                    <span>Área</span><b>{fmt.num(m2)} m²</b>
                    <span>Precio por m²</span><b>{fmt.unit(sel.price_m2)}</b>
                    <span>Total a pagar</span><b>{fmt.M(m2 * sel.price_m2)}</b>
                    <span>Forma de pago</span><b>{payRail ? rail(payRail).name : "—"}</b>
                    <span>Participación / retención</span><b>{fmt.pct(co.share)} / {fmt.pct(co.wht)}</b>
                    <span>Cobros a</span><b>{data.bank ? accountLine(data.bank) : "—"}</b>
                  </div>
                  <div className="checks"><label><input type="checkbox" checked={ok} onChange={(e) => setOk(e.target.checked)} />
                    Entiendo que el rendimiento es estimado, no garantizado, y que el certificado se emite cuando el banco confirma el pago.</label></div>
                  {err && <p className="err" role="alert">{err}</p>}
                  <div className="acts"><button className="btn ghost" type="button" onClick={() => setStep(2)}>Atrás</button>
                    <button className="btn gold" type="button" disabled={!ok || busy} onClick={buy}>{busy ? "Enviando…" : "Enviar solicitud"}</button></div>
                </>}
                {step === 4 && done && <>
                  <p>Su solicitud quedó registrada. Pague con estos datos e infórmenos; el banco custodio confirma y emite su certificado.</p>
                  <PayNow cert={done} onDone={() => setSel(null)} />
                  <Tracker compact steps={purchaseSteps(done, sel, data, fmt)} />
                  <div className="acts"><Link className="btn ghost" href="/app" onClick={() => setSel(null)}>Pagar después</Link></div>
                </>}
              </motion.div>
            </AnimatePresence>
          </>
        )}
      </Modal>
    </>
  );
}
