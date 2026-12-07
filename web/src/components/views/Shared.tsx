"use client";

import { motion, useReducedMotion } from "motion/react";
import { useState } from "react";
import { npm } from "@/lib/calc";
import { CURS, mLong, mShort } from "@/lib/money";
import { useApp } from "@/lib/store";
import type { Currency, Project } from "@/lib/types";
import { BankForm } from "../BankForm";
import { Modal, Stagger, errMsg, item } from "../Modal";

export const ST: Record<string, [string, string]> = {
  reported: ["En verificación", "warn"], verified: ["Verificado", "ok"], returned: ["Devuelto", "bad"],
  submitted: ["Enviado", "warn"], review: ["En revisión", "warn"], changes: ["Cambios pedidos", "bad"],
  open: ["Abierto", "ok"], funded: ["Financiado", "ok"],
  pending: ["Programado", "warn"], sent: ["Transferido", "ok"], cashed: ["Acreditado", "ok"],
  pending_payment: ["Esperando pago", "warn"], payment_sent: ["Pago en confirmación", "warn"], issued: ["Emitido", "ok"], cancelled: ["Cancelado", "bad"],
  pre_approved: ["Pre-aprobada", "warn"], approved: ["Aprobada", "ok"], denied: ["Denegada", "bad"], disbursed: ["Desembolsada", "ok"], withdrawn: ["Retirada", ""],
};
export const Pill = ({ s }: { s: string }) => <span className={`pill ${ST[s]?.[1] ?? ""}`}>{ST[s]?.[0] ?? s}</span>;

/** Every farm's monthly cycles: production, revenue, cost, net per m². */
export function Cycles() {
  const { data, fmt } = useApp();
  const reduce = useReducedMotion();
  const farms = data.farms.filter((f) => data.companies.find((c) => c.id === f.company_id)?.mods.cycles);
  const [fid, setFid] = useState(farms[0]?.id);
  const f = farms.find((x) => x.id === fid);
  if (!f) return <p className="card empty">No hay fincas con ciclos publicados.</p>;
  const p = data.products.find((x) => x.key === f.product);
  const cy = data.cycles.filter((c) => c.farm_id === f.id);
  const max = Math.max(...cy.map((c) => Math.abs(npm(c, f))), 1e-9);
  return (
    <>
      <div className="sechead"><h1>Ciclos mensuales</h1>
        <select value={fid} onChange={(e) => setFid(e.target.value)} style={{ maxWidth: 320 }} aria-label="Finca">
          {farms.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
        </select>
      </div>
      <div className="card">
        <h3>Margen neto por m² · {p?.emoji} {p?.name}</h3>
        <div style={{ display: "flex", alignItems: "flex-end", gap: 6, height: 160, marginTop: 16 }}>
          {cy.map((c, i) => (
            <div key={c.id} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", gap: 6, height: "100%", justifyContent: "flex-end" }}>
              <motion.div className={`bar${c.status !== "verified" ? " up" : ""}`} title={`${mLong(c.month)}: ${fmt.unit(npm(c, f))}/m²`}
                style={{ width: "100%", height: `${(Math.max(0, npm(c, f)) / max) * 100}%`, transformOrigin: "bottom" }}
                initial={reduce ? false : { scaleY: 0 }} animate={{ scaleY: 1 }} transition={{ type: "spring", stiffness: 140, damping: 15, delay: i * 0.035 }}>
                <i className={c.status === "verified" ? "d" : "u"} style={{ flex: 1 }} />
              </motion.div>
              <span className="small muted">{mShort(c.month)}</span>
            </div>
          ))}
        </div>
      </div>
      <div className="card sec scroll">
        <table className="stack">
          <thead><tr><th>Mes</th><th className="n">Producción</th><th className="n">Ingresos</th><th className="n">Costos</th><th className="n">Neto / m²</th><th>Estado</th></tr></thead>
          <tbody>
            {[...cy].reverse().map((c) => (
              <tr key={c.id}>
                <td data-l="Mes" style={{ textTransform: "capitalize" }}>{mLong(c.month)}</td>
                <td data-l="Producción" className="n">{fmt.num(c.units)} {p?.unit}</td>
                <td data-l="Ingresos" className="n">{fmt.M(c.revenue)}</td>
                <td data-l="Costos" className="n">{fmt.M(c.cost)}</td>
                <td data-l="Neto / m²" className="n">{fmt.unit(npm(c, f))}</td>
                <td data-l="Estado"><Pill s={c.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

const PERMITS = { ambiental: "Viabilidad ambiental", suelo: "Uso de suelo", agua: "Concesión de agua" } as const;

export function Projects() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const me = data.me;
  const [pledge, setPledge] = useState<Project | null>(null);
  const [amt, setAmt] = useState(0);
  const [form, setForm] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const comps = data.companies.filter((c) => c.mods.projects);
  const list = data.projects.filter((p) => comps.some((c) => c.id === p.company_id))
    .filter((p) => me.role !== "inv" || ["open", "funded"].includes(p.status));
  const mine = me.role === "coop" ? data.companies.find((c) => c.id === me.company_id) : null;

  async function doPledge() {
    if (!pledge) return;
    const { error } = await sb.rpc("cp_pledge", { p_project: pledge.id, p_amount: fmt.toUSD(amt) });
    if (error) { setErr(errMsg(error)); return; }
    toast(`Apoyo registrado: ${fmt.M(fmt.toUSD(amt))}`); setPledge(null); await refresh();
  }
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const permits = Object.fromEntries(Object.keys(PERMITS).map((k) => [k, fd.get(k) === "on"]));
    const { error } = await sb.from("cp_projects").insert({
      company_id: me.company_id, title: fd.get("title"), product: fd.get("product"), area_m2: +fd.get("area")!,
      goal: fmt.toUSD(+fd.get("goal")!), summary: fd.get("summary"), permits, submitted_by: me.id,
    });
    if (error) { setErr(errMsg(error)); return; }
    toast("Proyecto enviado a Administración"); setForm(false); await refresh();
  }
  async function resubmit(p: Project) {
    const { error } = await sb.from("cp_projects").update({ status: "submitted" }).eq("id", p.id);
    if (error) toast(errMsg(error)); else { toast("Proyecto reenviado"); await refresh(); }
  }
  return (
    <>
      <div className="sechead"><h1>Proyectos</h1>
        {mine && <button className="btn" type="button" onClick={() => { setForm(true); setErr(null); }}>Nuevo proyecto</button>}
      </div>
      <Stagger className="grid">
        {list.map((p) => {
          const co = data.companies.find((c) => c.id === p.company_id)!;
          const r = data.raised[p.id]?.raised ?? 0;
          const pr = data.products.find((x) => x.key === p.product);
          const mineP = data.myPledges.filter((x) => x.project_id === p.id).reduce((a, x) => a + Number(x.amount), 0);
          return (
            <motion.div variants={item} key={p.id} className="card lot" whileHover={{ y: -4 }}>
              <div className="ptitle"><span className="muted small">{pr?.emoji} {co.name}</span><Pill s={p.status} /></div>
              <h3>{p.title}</h3>
              {p.summary && <p className="muted small">{p.summary}</p>}
              <div className="meter"><motion.i initial={{ width: 0 }} animate={{ width: `${Math.min(100, (r / p.goal) * 100)}%` }} transition={{ duration: 1 }} /></div>
              <dl>
                <dt>Recaudado</dt><dd>{fmt.M(r)} de {fmt.M(p.goal)}</dd>
                <dt>Área</dt><dd>{fmt.num(p.area_m2)} m²</dd>
                <dt>Permisos</dt><dd>{Object.values(p.permits).filter(Boolean).length} de {Object.keys(p.permits).length}</dd>
                {mineP > 0 && <><dt>Mi apoyo</dt><dd>{fmt.M(mineP)}</dd></>}
              </dl>
              {me.role === "inv" && p.status === "open" && (
                <button className="btn gold" type="button" onClick={() => { setPledge(p); setAmt(Math.round(fmt.conv(50000))); setErr(null); }}>Apoyar</button>
              )}
              {me.role === "coop" && p.company_id === me.company_id && p.status === "changes" && (
                <button className="btn ghost" type="button" onClick={() => resubmit(p)}>Reenviar</button>
              )}
            </motion.div>
          );
        })}
      </Stagger>
      {list.length === 0 && <p className="card empty">No hay proyectos abiertos.</p>}
      <Modal open={!!pledge} onClose={() => setPledge(null)} title={pledge?.title ?? ""}>
        <div style={{ display: "grid", gap: 14 }}>
          <label>Monto en {CURS[fmt.cur].n}<input type="number" min={1} value={amt} onChange={(e) => setAmt(+e.target.value)} /></label>
          <div className="calc"><span>Equivale a</span><b>{fmt.M(fmt.toUSD(amt))}</b></div>
          {err && <p className="err" role="alert">{err}</p>}
          <div className="acts"><button className="btn ghost" type="button" onClick={() => setPledge(null)}>Cancelar</button>
            <button className="btn gold" type="button" disabled={amt <= 0} onClick={doPledge}>Confirmar apoyo</button></div>
        </div>
      </Modal>
      <Modal open={form} onClose={() => setForm(false)} title="Nuevo proyecto">
        <form className="form" onSubmit={submit}>
          <label className="full">Título<input name="title" required /></label>
          <label>Producto<select name="product">{mine?.prods.map((k) => <option key={k} value={k}>{data.products.find((x) => x.key === k)?.name ?? k}</option>)}</select></label>
          <label>Área (m²)<input name="area" type="number" min={1} required /></label>
          <label className="full">Meta ({CURS[fmt.cur].s})<input name="goal" type="number" min={1} required /></label>
          <label className="full">Resumen<textarea name="summary" /></label>
          <div className="checks full">{Object.entries(PERMITS).map(([k, l]) => <label key={k}><input type="checkbox" name={k} />{l}</label>)}</div>
          {err && <p className="err full" role="alert">{err}</p>}
          <div className="acts full"><button className="btn">Enviar</button></div>
        </form>
      </Modal>
    </>
  );
}

export function Permits() {
  const { data, sb, refresh, toast } = useApp();
  const [form, setForm] = useState(false);
  const today = new Date().toISOString().slice(0, 10);
  const in60 = new Date(Date.now() + 60 * 864e5).toISOString().slice(0, 10);
  const companies = data.me.role === "admin" ? data.companies : data.companies.filter((c) => c.id === data.me.company_id);
  async function add(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const { error } = await sb.from("cp_permits").insert({
      company_id: fd.get("company"), farm_id: fd.get("farm") || null, kind: fd.get("kind"),
      number: fd.get("number"), issuer: fd.get("issuer"), expires_on: fd.get("exp") || null,
    });
    if (error) toast(errMsg(error)); else { setForm(false); toast("Permiso registrado"); await refresh(); }
  }
  return (
    <>
      <div className="sechead"><h1>Permisos</h1><button className="btn" type="button" onClick={() => setForm(true)}>Registrar permiso</button></div>
      <div className="card scroll">
        <table className="stack">
          <thead><tr><th>Permiso</th><th>Empresa / finca</th><th>Número</th><th>Vence</th><th>Estado</th></tr></thead>
          <tbody>
            {data.permits.map((p) => {
              const st = !p.expires_on ? ["Sin fecha", ""] : p.expires_on < today ? ["Vencido", "bad"] : p.expires_on < in60 ? ["Vence pronto", "warn"] : ["Vigente", "ok"];
              return (
                <tr key={p.id}>
                  <td data-l="Permiso">{p.kind}<br /><span className="muted small">{p.issuer}</span></td>
                  <td data-l="Empresa">{data.companies.find((c) => c.id === p.company_id)?.name} · {data.farms.find((f) => f.id === p.farm_id)?.name ?? "General"}</td>
                  <td data-l="Número">{p.number}</td>
                  <td data-l="Vence">{p.expires_on}</td>
                  <td data-l="Estado"><span className={`pill ${st[1]}`}>{st[0]}</span></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <Modal open={form} onClose={() => setForm(false)} title="Registrar permiso">
        <form className="form" onSubmit={add}>
          <label>Empresa<select name="company">{companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
          <label>Finca<select name="farm"><option value="">General</option>{data.farms.filter((f) => companies.some((c) => c.id === f.company_id)).map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}</select></label>
          <label className="full">Tipo de permiso<input name="kind" required /></label>
          <label>Número<input name="number" /></label>
          <label>Emisor<input name="issuer" /></label>
          <label>Vence<input name="exp" type="date" /></label>
          <div className="acts full"><button className="btn">Guardar</button></div>
        </form>
      </Modal>
    </>
  );
}

export function ProfileView() {
  const { data, sb, refresh, toast, rates, setRates, brand, setBrand, setCurrency } = useApp();
  const me = data.me;
  async function save(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    await sb.from("cp_profiles").update({ full_name: fd.get("name") }).eq("id", me.id);
    toast("Perfil actualizado"); await refresh();
  }
  return (
    <>
      <div className="sechead"><h1>Perfil</h1><span className="muted">{data.email} · {me.role === "inv" && <><a href="/app/estado">Estado de cuenta</a> · </>}<a href="/app/seguridad">Seguridad</a> · <a href="/app/actividad">Ver mi actividad</a></span></div>
      <form className="card form" onSubmit={save}>
        <label className="full">Nombre<input name="name" defaultValue={me.full_name ?? ""} /></label>
        <div className="acts full"><button className="btn">Guardar</button></div>
      </form>
      {(me.role === "inv" || me.role === "prod") && (
        <section className="card sec">
          <h2 style={{ marginBottom: 6 }}>Cuenta de cobro</h2>
          <p className="muted small" style={{ marginBottom: 14 }}>Los pagos se depositan aquí: banco local o internacional, o billetera cripto.</p>
          <BankForm />
        </section>
      )}
      <div className="card sec form">
        <label>Moneda<select value={me.currency} onChange={(e) => setCurrency(e.target.value as Currency)}>
          {(Object.keys(CURS) as Currency[]).map((c) => <option key={c} value={c}>{CURS[c].n}</option>)}</select></label>
        <label>RD$ por US$<input type="number" step="0.01" value={rates.DOP} onChange={(e) => setRates({ ...rates, DOP: +e.target.value })} /></label>
        <label>₡ por US$<input type="number" step="0.01" value={rates.CRC} onChange={(e) => setRates({ ...rates, CRC: +e.target.value })} /></label>
        <div className="full">
          <span className="small" style={{ fontWeight: 600 }}>Paleta</span>
          <div className="seg" role="group" style={{ marginTop: 6 }}>
            <button type="button" aria-pressed={brand === "gy"} onClick={() => setBrand("gy")}>Verde y oro</button>
            <button type="button" aria-pressed={brand === "inv"} onClick={() => setBrand("inv")}>Inversa</button>
          </div>
        </div>
        <p className="note full" style={{ textAlign: "left" }}>Tasas de referencia editables. Los montos se guardan en US$.</p>
      </div>
      <p className="note sec">Certificados emitidos por una sociedad en Panamá (S.A. en constitución). Los rendimientos son estimados y no están garantizados.</p>
    </>
  );
}
