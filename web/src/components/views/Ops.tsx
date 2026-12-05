"use client";

import { motion } from "motion/react";
import Link from "next/link";
import { useState } from "react";
import { estYield, npm } from "@/lib/calc";
import { mLong, thisMonth } from "@/lib/money";
import { rail } from "@/lib/rails";
import { useApp } from "@/lib/store";
import type { Farm, Profile, Rail, Role } from "@/lib/types";
import { accountLine } from "../BankForm";
import { Modal, Stagger, errMsg, item } from "../Modal";
import { Purchases } from "./Admin";
import { NewRequest, RequestList } from "./Requests";
import { Pill } from "./Shared";

export const ROLE_LABEL: Record<Role, string> = {
  inv: "Inversionista", coop: "Cooperativa", prod: "Productor", bank: "Banco", admin: "Administración",
};

/** Last 12 verified months of a farm: revenue, net, investors' part and the producer's margin. */
function farmYear(f: Farm, data: ReturnType<typeof useApp>["data"]) {
  const co = data.companies.find((c) => c.id === f.company_id)!;
  const sold = data.sold[f.id]?.sold ?? 0;
  const cy = data.cycles.filter((c) => c.farm_id === f.id && c.status === "verified").slice(-12);
  const rev = cy.reduce((a, c) => a + c.revenue, 0);
  const net = cy.reduce((a, c) => a + c.revenue - c.cost, 0);
  const inv = cy.reduce((a, c) => a + Math.max(0, npm(c, f)) * sold * co.share, 0);
  return { co, sold, rev, net, inv, margin: net - inv };
}

/** Report a monthly cycle for a farm the user may report on. */
function ReportCycle({ farms, open, onClose }: { farms: Farm[]; open: boolean; onClose: () => void }) {
  const { fmt, sb, refresh, toast } = useApp();
  const [err, setErr] = useState<string | null>(null);
  async function report(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const { error } = await sb.rpc("cp_report_cycle", {
      p_farm: fd.get("farm"), p_month: fd.get("month") + "-01", p_units: +fd.get("units")!,
      p_revenue: fmt.toUSD(+fd.get("rev")!), p_cost: fmt.toUSD(+fd.get("cost")!), p_note: fd.get("note") || null,
    });
    if (error) { setErr(errMsg(error)); return; }
    onClose(); toast("Ciclo reportado. Administración lo verificará."); await refresh();
  }
  return (
    <Modal open={open} onClose={onClose} title="Reportar ciclo mensual">
      <form className="form" onSubmit={report}>
        <label className="full">Finca<select name="farm">{farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}</select></label>
        <label>Mes<input name="month" type="month" required max={thisMonth()} defaultValue={thisMonth()} /></label>
        <label>Producción (unidades)<input name="units" type="number" min={0} required /></label>
        <label>Ingresos ({fmt.sym})<input name="rev" type="number" min={0} required /></label>
        <label>Costos ({fmt.sym})<input name="cost" type="number" min={0} required /></label>
        <label className="full">Nota<input name="note" placeholder="Clima, plagas, precio de venta…" /></label>
        {err && <p className="err full" role="alert">{err}</p>}
        <div className="acts full"><button className="btn ghost" type="button" onClick={onClose}>Cancelar</button><button className="btn">Reportar</button></div>
      </form>
    </Modal>
  );
}

export function ProducerHome() {
  const { data, fmt } = useApp();
  const [rep, setRep] = useState(false);
  const [req, setReq] = useState(false);
  const farms = data.farms.filter((f) => f.producer_id === data.me.id);
  const y = farms.map((f) => ({ f, ...farmYear(f, data) }));
  const sum = (k: "rev" | "net" | "inv" | "margin") => y.reduce((a, r) => a + r[k], 0);
  const returned = data.cycles.filter((c) => c.status === "returned" && farms.some((f) => f.id === c.farm_id));
  return (
    <>
      <div className="sechead"><div><h1>Productor</h1><p className="muted">{data.me.full_name} · {data.companies.find((c) => c.id === data.me.company_id)?.name}</p></div>
        <div className="acts">
          <button className="btn ghost" type="button" onClick={() => setReq(true)}>Nueva solicitud</button>
          {farms.length > 0 && <button className="btn" type="button" onClick={() => setRep(true)}>Reportar ciclo</button>}
        </div></div>
      <Stagger className="kpis">
        <motion.div variants={item} className="kpi"><b>{farms.length}</b><span>fincas a su cargo</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(sum("rev"))}</b><span>ingresos verificados, 12 meses</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(sum("inv"))}</b><span>parte de inversionistas</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(sum("margin"))}</b><span>su margen, 12 meses</span></motion.div>
      </Stagger>
      {returned.length > 0 && (
        <section className="sec card"><h2>Ciclos devueltos</h2>
          <p className="muted small">Administración devolvió {returned.length} ciclo(s). Corrija y vuelva a reportar: {returned.map((c) => `${data.farms.find((f) => f.id === c.farm_id)?.name} ${mLong(c.month)}`).join(", ")}.</p></section>
      )}
      <section className="sec">
        <div className="sechead"><h2>Mis fincas</h2></div>
        {farms.length === 0 && <p className="card empty">Aún no tiene fincas asignadas. Envíe una solicitud de alta de finca.</p>}
        <Stagger className="grid">
          {y.map(({ f, sold, margin }) => {
            const p = data.products.find((x) => x.key === f.product);
            const last = data.cycles.filter((c) => c.farm_id === f.id).slice(-1)[0];
            return (
              <motion.div variants={item} key={f.id} className="card lot" whileHover={{ y: -4 }}>
                <h3>{p?.emoji} {f.name}</h3>
                <p className="muted small">{f.location}</p>
                <div className="meter" aria-label={`Vendido ${fmt.pct(sold / f.area_m2)}`}>
                  <motion.i initial={{ width: 0 }} animate={{ width: `${(sold / f.area_m2) * 100}%` }} transition={{ duration: 1 }} /></div>
                <dl>
                  <dt>Vendido a inversionistas</dt><dd>{fmt.pct(sold / f.area_m2)}</dd>
                  <dt>Último ciclo</dt><dd>{last ? <>{mLong(last.month)} <Pill s={last.status} /></> : "—"}</dd>
                  <dt>Su margen 12 m</dt><dd>{fmt.M(margin)}</dd>
                </dl>
                <Link className="btn ghost" href={`/app/fincas/${f.id}`}>Ver finca</Link>
              </motion.div>
            );
          })}
        </Stagger>
      </section>
      <section className="sec"><div className="sechead"><h2>Mis solicitudes</h2><Link href="/app/solicitudes" className="muted small">Ver todas</Link></div>
        <RequestList filter={(r) => r.requester === data.me.id} empty="Sin solicitudes. Pida financiamiento o el alta de una finca." /></section>
      <ReportCycle farms={farms} open={rep} onClose={() => setRep(false)} />
      <NewRequest open={req} onClose={() => setReq(false)} />
    </>
  );
}

/** Custodian bank: incoming payments to confirm, payout batches and financing decisions. */
export function BankHome() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const [busy, setBusy] = useState<Rail | null>(null);
  const custody = data.certs.filter((c) => c.status === "issued").reduce((a, c) => a + c.m2 * c.price_m2, 0);
  const incoming = data.certs.filter((c) => c.status === "pending_payment" || c.status === "payment_sent");
  const due = data.payouts.filter((p) => p.status === "pending");
  const fin = data.requests.filter((r) => r.kind === "financing");
  const lent = fin.filter((r) => r.status === "disbursed").reduce((a, r) => a + (r.amount ?? 0), 0);
  // Payout batches by destination rail. Bank accounts go by ACH or SWIFT; wallets by their network.
  const batches = new Map<Rail, { n: number; usd: number; ids: string[] }>();
  for (const p of due) {
    const b = data.banks.find((x) => x.owner === p.owner);
    const k: Rail = !b ? "bank_local" : b.kind === "crypto" ? b.network! : b.kind === "intl" ? "bank_intl" : "bank_local";
    const cur = batches.get(k) ?? { n: 0, usd: 0, ids: [] };
    batches.set(k, { n: cur.n + 1, usd: cur.usd + p.amount, ids: [...cur.ids, p.id] });
  }
  async function sendBatch(k: Rail, ids: string[]) {
    setBusy(k);
    const res = await Promise.all(ids.map((id) => sb.rpc("cp_set_payout_status", { p_payout: id, p_status: "sent" })));
    setBusy(null);
    const bad = res.filter((r) => r.error).length;
    toast(bad ? `${ids.length - bad} de ${ids.length} pagos marcados; revise los demás en Pagos` : `Lote de ${ids.length} pagos marcado como transferido`);
    await refresh();
  }
  return (
    <>
      <div className="sechead"><div><h1>Banco custodio</h1><p className="muted">Recibe los pagos de compra, ejecuta los pagos mensuales y decide financiamientos.</p></div></div>
      <Stagger className="kpis">
        <motion.div variants={item} className="kpi"><b>{fmt.M(custody)}</b><span>en custodia (certificados)</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{incoming.length}</b><span>pagos por confirmar</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(due.reduce((a, p) => a + p.amount, 0))}</b><span>pagos mensuales por ejecutar</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(lent)}</b><span>financiamiento desembolsado</span></motion.div>
      </Stagger>
      <Purchases />
      <section className="sec card scroll">
        <div className="ptitle"><h2>Lotes de pago del mes</h2><Link className="btn sm ghost" href="/app/pagos">Ver pagos</Link></div>
        {batches.size === 0 ? <p className="empty">No hay pagos programados.</p> : (
          <table className="stack" style={{ marginTop: 10 }}>
            <thead><tr><th>Ruta</th><th className="n">Pagos</th><th className="n">Total</th><th className="n">Costo est. del lote</th><th>Tiempo</th><th /></tr></thead>
            <tbody>{[...batches].map(([k, b]) => {
              const r = rail(k);
              const cost = r.fixed * b.n; // already in the asset: no conversion spread
              return (
                <tr key={k}><td data-l="Ruta">{r.name}</td><td data-l="Pagos" className="n">{b.n}</td><td data-l="Total" className="n">{fmt.M(b.usd)}</td>
                  <td data-l="Costo" className="n">US${cost.toFixed(2)}</td><td data-l="Tiempo">{r.time}</td>
                  <td><button className="btn sm" type="button" disabled={busy === k} onClick={() => sendBatch(k, b.ids)}>{busy === k ? "Marcando…" : "Marcar lote transferido"}</button></td></tr>
              );
            })}</tbody>
          </table>
        )}
        <p className="note" style={{ textAlign: "left", marginTop: 10 }}>Estimado. Pagar en USDC desde la tesorería en USDC evita conversión: centavos por pago y liquidación en segundos.</p>
      </section>
      <section className="sec"><div className="sechead"><h2>Financiamientos</h2></div>
        <RequestList filter={(r) => r.kind === "financing"} empty="No hay financiamientos pre-aprobados." /></section>
    </>
  );
}

const KYC = { pending: ["Pendiente", "warn"], verified: ["Verificado", "ok"], rejected: ["Rechazado", "bad"] } as const;

/** Administración: everyone's role, company and identity check (KYC). */
export function Users() {
  const { data, sb, refresh, toast } = useApp();
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const rows = data.people.filter((p) => (!role || p.role === role) &&
    (!q || `${p.full_name} ${p.email}`.toLowerCase().includes(q.toLowerCase())));
  async function save(p: Profile, patch: Partial<Profile>) {
    const next = { ...p, ...patch };
    if ((next.role === "coop" || next.role === "prod") && !next.company_id) patch.company_id = data.companies[0]?.id;
    if (next.role !== "coop" && next.role !== "prod" && patch.role) patch.company_id = null;
    const { error } = await sb.from("cp_profiles").update(patch).eq("id", p.id);
    if (error) toast(errMsg(error)); else { toast("Usuario actualizado"); await refresh(); }
  }
  return (
    <>
      <div className="sechead"><div><h1>Usuarios</h1><p className="muted">Rol, cooperativa y verificación de identidad. Solo Administración puede cambiarlos.</p></div></div>
      <div className="filters">
        <input placeholder="Buscar nombre o correo" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Buscar" />
        <select value={role} onChange={(e) => setRole(e.target.value)} aria-label="Rol"><option value="">Todos los roles</option>
          {(Object.keys(ROLE_LABEL) as Role[]).map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}</select>
      </div>
      <div className="card scroll">
        <table className="stack">
          <thead><tr><th>Usuario</th><th>Rol</th><th>Cooperativa</th><th>Identidad</th><th>Cuenta de cobro</th><th className="n">Certificados</th></tr></thead>
          <tbody>{rows.map((p) => {
            const b = data.banks.find((x) => x.owner === p.id);
            const certs = data.certs.filter((c) => c.owner === p.id && c.status === "issued");
            const self = p.id === data.me.id;
            return (
              <tr key={p.id}>
                <td data-l="Usuario"><b>{p.full_name ?? "—"}</b><br /><span className="muted small">{p.email ?? ""}</span></td>
                <td data-l="Rol"><select value={p.role} disabled={self} onChange={(e) => save(p, { role: e.target.value as Role })} aria-label="Rol">
                  {(Object.keys(ROLE_LABEL) as Role[]).map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}</select></td>
                <td data-l="Cooperativa">{p.role === "coop" || p.role === "prod" ? (
                  <select value={p.company_id ?? ""} onChange={(e) => save(p, { company_id: e.target.value })} aria-label="Cooperativa">
                    {data.companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>) : <span className="muted">—</span>}</td>
                <td data-l="Identidad"><select value={p.kyc_status} onChange={(e) => save(p, { kyc_status: e.target.value as Profile["kyc_status"] })}
                  className={`pill ${KYC[p.kyc_status][1]}`} aria-label="Verificación">
                  {(Object.keys(KYC) as Profile["kyc_status"][]).map((k) => <option key={k} value={k}>{KYC[k][0]}</option>)}</select></td>
                <td data-l="Cuenta">{b ? accountLine(b) : <span className="muted">Sin cuenta</span>}</td>
                <td data-l="Certificados" className="n">{certs.length}</td>
              </tr>
            );
          })}</tbody>
        </table>
      </div>
    </>
  );
}

const AUD: Record<string, string> = {
  purchase_request: "Solicitó compra", purchase_paid: "Informó pago", purchase_confirm: "Confirmó pago y emitió certificado",
  purchase_cancel: "Canceló compra", report: "Reportó ciclo", verify: "Verificó ciclo", return: "Devolvió ciclo",
  distribute: "Distribuyó ciclo", payout_sent: "Transfirió pago", payout_cashed: "Pago acreditado", payout_pending: "Pago reprogramado",
  request_submit: "Envió solicitud", request_pre_approve: "Pre-aprobó solicitud", request_approve: "Aprobó solicitud",
  request_deny: "Denegó solicitud", request_changes: "Pidió cambios", request_disburse: "Desembolsó", request_withdraw: "Retiró solicitud",
  request_resubmit: "Reenvió solicitud",
};

/** Activity log: everything for the bank and Administración; own actions for everyone else. */
export function Activity() {
  const { data } = useApp();
  const [who, setWho] = useState("");
  const rows = data.audit.filter((a) => !who || a.actor === who);
  const name = (id: string | null) => data.people.find((p) => p.id === id)?.full_name ?? (id ? "Usuario" : "Sistema");
  const all = data.me.role === "admin" || data.me.role === "bank";
  return (
    <>
      <div className="sechead"><div><h1>Actividad</h1><p className="muted">{all ? "Registro de cada acción en la plataforma." : "Sus acciones registradas."} No se puede editar ni borrar.</p></div></div>
      {all && <div className="filters"><select value={who} onChange={(e) => setWho(e.target.value)} aria-label="Persona"><option value="">Todas las personas</option>
        {data.people.map((p) => <option key={p.id} value={p.id}>{p.full_name}</option>)}</select></div>}
      <div className="card">
        {rows.length === 0 ? <p className="empty">Sin actividad registrada.</p> : (
          <ol className="feed">{rows.map((a) => (
            <motion.li key={a.id} initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }}>
              <span className="dot" aria-hidden />
              <div><b>{AUD[a.action] ?? a.action}</b>{all && <> · {name(a.actor)}</>}
                <div className="muted small">{new Date(a.at).toLocaleString("es-DO", { dateStyle: "medium", timeStyle: "short" })} · {a.entity}</div></div>
            </motion.li>
          ))}</ol>
        )}
      </div>
    </>
  );
}

/** Due diligence on one farm: who runs it, how much is sold, its cycles, permits and requests. */
export function FarmDetail({ id }: { id: string }) {
  const { data, fmt } = useApp();
  const f = data.farms.find((x) => x.id === id);
  if (!f) return <p className="card empty">Finca no encontrada.</p>;
  const { co, sold, rev, net, inv } = farmYear(f, data);
  const p = data.products.find((x) => x.key === f.product);
  const holders = data.sold[f.id]?.holders ?? 0;
  const prod = data.people.find((x) => x.id === f.producer_id);
  const cycles = data.cycles.filter((c) => c.farm_id === f.id).slice(-12).reverse();
  const permits = data.permits.filter((x) => x.farm_id === f.id || (x.farm_id === null && x.company_id === f.company_id));
  const reqs = data.requests.filter((r) => r.farm_id === f.id);
  const today = new Date().toISOString().slice(0, 10);
  return (
    <>
      <div className="sechead"><div><h1>{p?.emoji} {f.name}</h1><p className="muted">{co.name} · {f.location}</p></div>
        {data.me.role === "inv" && <Link className="btn gold" href="/app/invertir">Comprar m²</Link>}</div>
      <Stagger className="kpis">
        <motion.div variants={item} className="kpi"><b>{fmt.pct(sold / f.area_m2)}</b><span>vendido · {holders} inversionistas</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(rev)}</b><span>ingresos 12 meses</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(net)}</b><span>neto 12 meses</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.pct(estYield(f, co, data.cycles))}</b><span>rendimiento anual est.</span></motion.div>
      </Stagger>
      <div className="two sec">
        <div className="card lot">
          <h2>Ficha</h2>
          <dl>
            <dt>Producto</dt><dd>{p?.name}</dd>
            <dt>Área</dt><dd>{fmt.num(f.area_m2)} m²</dd>
            <dt>Disponible</dt><dd>{fmt.num(f.area_m2 - sold)} m²</dd>
            <dt>Precio por m²</dt><dd>{fmt.unit(f.price_m2)}</dd>
            <dt>Participación inversionista</dt><dd>{fmt.pct(co.share)}</dd>
            <dt>Pagado a inversionistas, 12 m</dt><dd>{fmt.M(inv)}</dd>
            <dt>Productor</dt><dd>{prod?.full_name ?? (f.producer_id ? "Asignado" : "Cooperativa")}</dd>
            <dt>Certificaciones</dt><dd>{f.certifications ?? "—"}</dd>
          </dl>
          {f.description && <p className="muted small" style={{ marginTop: 10 }}>{f.description}</p>}
        </div>
        <div className="card">
          <h2>Permisos</h2>
          {permits.length === 0 ? <p className="empty">Sin permisos registrados.</p> : (
            <ul className="plain">{permits.map((x) => (
              <li key={x.id}><b>{x.kind}</b> <span className={`pill ${!x.expires_on ? "" : x.expires_on < today ? "bad" : "ok"}`}>{!x.expires_on ? "Sin vencimiento" : x.expires_on < today ? "Vencido" : `Vence ${x.expires_on}`}</span>
                <div className="muted small">{x.issuer} · {x.number}</div></li>
            ))}</ul>
          )}
        </div>
      </div>
      <section className="sec card scroll">
        <h2 style={{ marginBottom: 10 }}>Ciclos</h2>
        <table className="stack">
          <thead><tr><th>Mes</th><th className="n">Producción</th><th className="n">Ingresos</th><th className="n">Costos</th><th className="n">Neto / m²</th><th>Estado</th></tr></thead>
          <tbody>{cycles.map((c) => (
            <tr key={c.id}><td data-l="Mes" style={{ textTransform: "capitalize" }}>{mLong(c.month)}</td><td data-l="Producción" className="n">{fmt.num(c.units)} {p?.unit}</td>
              <td data-l="Ingresos" className="n">{fmt.M(c.revenue)}</td><td data-l="Costos" className="n">{fmt.M(c.cost)}</td>
              <td data-l="Neto / m²" className="n">{fmt.unit(npm(c, f))}</td><td data-l="Estado"><Pill s={c.status} /></td></tr>
          ))}</tbody>
        </table>
      </section>
      {reqs.length > 0 && data.me.role !== "inv" && (
        <section className="sec"><div className="sechead"><h2>Solicitudes de esta finca</h2></div>
          <RequestList filter={(r) => r.farm_id === f.id} /></section>
      )}
    </>
  );
}


/** Investor account statement: purchases and payouts, with totals and CSV. */
export function Statement() {
  const { data, fmt } = useApp();
  const me = data.me.id;
  const farm = (id: string) => data.farms.find((f) => f.id === id);
  const rows = [
    ...data.certs.filter((c) => c.owner === me && c.status !== "cancelled").map((c) => ({
      date: (c.issued_at ?? c.created_at).slice(0, 10), what: `Compra ${c.reference ?? ""} · ${fmt.num(c.m2)} m²`,
      farm: farm(c.farm_id)?.name ?? "—", usd: -(c.m2 * c.price_m2), st: c.status, via: rail(c.pay_rail ?? "bank_local").name,
    })),
    ...data.payouts.filter((p) => p.owner === me).map((p) => {
      const cy = data.cycles.find((y) => y.id === p.cycle_id);
      return { date: p.pay_month, what: `Pago del ciclo ${cy ? mLong(cy.month) : ""}`, farm: farm(cy?.farm_id ?? "")?.name ?? "—",
        usd: p.amount, st: p.status, via: p.method === "crypto" ? "Billetera cripto" : p.method === "intl" ? "Banco internacional" : "Banco local" };
    }),
  ].sort((a, b) => (a.date < b.date ? 1 : -1));
  const invested = rows.filter((r) => r.usd < 0 && r.st === "issued").reduce((a, r) => a - r.usd, 0);
  const paid = rows.filter((r) => r.usd > 0 && r.st !== "pending").reduce((a, r) => a + r.usd, 0);
  const due = rows.filter((r) => r.usd > 0 && r.st === "pending").reduce((a, r) => a + r.usd, 0);
  const csv = () => {
    const q = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const body = rows.map((r) => [r.date, r.what, r.farm, r.usd.toFixed(2), r.st, r.via].map(q).join(",")).join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["fecha,concepto,finca,monto_usd,estado,via\n" + body], { type: "text/csv" }));
    a.download = "estado-de-cuenta-coopropina.csv"; a.click();
  };
  return (
    <>
      <div className="sechead"><div><h1>Estado de cuenta</h1><p className="muted">Compras y pagos recibidos. Montos guardados en US$, mostrados en {fmt.sym}.</p></div>
        <button className="btn ghost" type="button" onClick={csv} disabled={rows.length === 0}>Descargar CSV</button></div>
      <Stagger className="kpis">
        <motion.div variants={item} className="kpi"><b>{fmt.M(invested)}</b><span>invertido</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(paid)}</b><span>cobrado</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(due)}</b><span>programado</span></motion.div>
      </Stagger>
      <div className="card scroll sec">
        <table className="stack">
          <thead><tr><th>Fecha</th><th>Concepto</th><th>Finca</th><th>Vía</th><th className="n">Monto</th><th>Estado</th></tr></thead>
          <tbody>
            {rows.length === 0 && <tr><td colSpan={6} className="empty">Aún no hay movimientos. Aparecen al comprar su primer certificado.</td></tr>}
            {rows.map((r, i) => (
              <tr key={i}><td data-l="Fecha">{r.date}</td><td data-l="Concepto">{r.what}</td><td data-l="Finca">{r.farm}</td><td data-l="Vía">{r.via}</td>
                <td data-l="Monto" className="n" style={{ color: r.usd > 0 ? "var(--ok)" : undefined }}>{r.usd > 0 ? "+" : "−"}{fmt.M(Math.abs(r.usd))}</td>
                <td data-l="Estado"><Pill s={r.st} /></td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="note sec">Documento informativo, no es un comprobante fiscal. Los pagos tienen la retención indicada por cada cooperativa.</p>
    </>
  );
}

/** Cooperative: its producers, the farms each one runs, and who reports each farm. */
export function Producers() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const co = data.companies.find((c) => c.id === data.me.company_id);
  if (!co) return <p className="card empty">Sin acceso.</p>;
  const farms = data.farms.filter((f) => f.company_id === co.id);
  const prods = data.people.filter((p) => p.role === "prod" && p.company_id === co.id);
  const assign = async (f: Farm, id: string) => {
    const { error } = await sb.from("cp_farms").update({ producer_id: id || null }).eq("id", f.id);
    if (error) toast(errMsg(error)); else { toast(id ? "Productor asignado" : "Finca a cargo de la cooperativa"); await refresh(); }
  };
  return (
    <>
      <div className="sechead"><div><h1>Productores</h1><p className="muted">Quién lleva cada finca de {co.name}. El productor asignado reporta sus ciclos y ve su margen.</p></div></div>
      <Stagger className="grid">
        {prods.length === 0 && <p className="card empty" style={{ gridColumn: "1/-1" }}>No hay productores en {co.name}. Administración asigna el rol en Usuarios.</p>}
        {prods.map((p) => {
          const mine = farms.filter((f) => f.producer_id === p.id);
          const open = data.requests.filter((r) => r.requester === p.id && ["submitted", "pre_approved", "changes", "approved"].includes(r.status)).length;
          return (
            <motion.div variants={item} key={p.id} className="card lot">
              <h3>{p.full_name}</h3>
              <p className="muted small">{p.email}</p>
              <dl>
                <dt>Fincas</dt><dd>{mine.map((f) => f.name).join(", ") || "—"}</dd>
                <dt>Área</dt><dd>{fmt.num(mine.reduce((a, f) => a + f.area_m2, 0))} m²</dd>
                <dt>Solicitudes en curso</dt><dd>{open}</dd>
                <dt>Identidad</dt><dd><span className={`pill ${p.kyc_status === "verified" ? "ok" : "warn"}`}>{p.kyc_status === "verified" ? "Verificada" : "Pendiente"}</span></dd>
              </dl>
            </motion.div>
          );
        })}
      </Stagger>
      <section className="sec card scroll">
        <h2 style={{ marginBottom: 10 }}>Asignación de fincas</h2>
        <table className="stack">
          <thead><tr><th>Finca</th><th>Ubicación</th><th>Productor</th></tr></thead>
          <tbody>{farms.map((f) => (
            <tr key={f.id}><td data-l="Finca"><Link href={`/app/fincas/${f.id}`}>{f.name}</Link></td><td data-l="Ubicación">{f.location}</td>
              <td data-l="Productor"><select value={f.producer_id ?? ""} onChange={(e) => assign(f, e.target.value)} aria-label={`Productor de ${f.name}`}>
                <option value="">La cooperativa</option>{prods.map((p) => <option key={p.id} value={p.id}>{p.full_name}</option>)}</select></td></tr>
          ))}</tbody>
        </table>
      </section>
    </>
  );
}
