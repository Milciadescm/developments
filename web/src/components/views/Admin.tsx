"use client";

import { motion } from "motion/react";
import { useState } from "react";
import { npm } from "@/lib/calc";
import { mLong } from "@/lib/money";
import { useApp } from "@/lib/store";
import { rail } from "@/lib/rails";
import { type Company, type Method, type Mods } from "@/lib/types";
import Link from "next/link";
import { accountLine } from "../BankForm";
import { Stagger, errMsg, item } from "../Modal";
import { Pill } from "./Shared";

export function AdminHome() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const live = (k: keyof Mods) => (cid: string) => data.companies.find((c) => c.id === cid)?.mods[k];
  const queue = data.cycles.filter((c) => c.status === "reported")
    .filter((c) => live("cycles")(data.farms.find((f) => f.id === c.farm_id)!.company_id));
  const projs = data.projects.filter((p) => ["submitted", "review"].includes(p.status) && live("projects")(p.company_id));
  const capital = data.certs.filter((c) => c.status === "issued").reduce((a, c) => a + c.m2 * c.price_m2, 0);
  const pending = data.payouts.filter((p) => p.status === "pending").reduce((a, p) => a + p.amount, 0);
  const in60 = new Date(Date.now() + 60 * 864e5).toISOString().slice(0, 10);
  const expiring = data.permits.filter((p) => p.expires_on && p.expires_on < in60).length;
  const reqs = data.requests.filter((r) => r.status === "submitted" || (r.status === "pre_approved" && r.kind !== "financing")).length;
  const kyc = data.people.filter((p) => p.kyc_status === "pending").length;

  const run = async (fn: () => PromiseLike<{ error: unknown }>, ok: string) => {
    const { error } = await fn();
    if (error) toast(errMsg(error)); else { toast(ok); await refresh(); }
  };
  return (
    <>
      <div className="sechead"><h1>Administración</h1><p className="muted">Verificación de ciclos, proyectos y pagos de todas las empresas.</p></div>
      <Stagger className="kpis">
        <motion.div variants={item} className="kpi"><b>{fmt.M(capital)}</b><span>capital en certificados</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(pending)}</b><span>pagos programados</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{queue.length}</b><span>ciclos por verificar</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{expiring}</b><span>permisos vencidos o por vencer</span></motion.div>
      </Stagger>
      {(reqs > 0 || kyc > 0) && (
        <div className="acts sec" style={{ justifyContent: "flex-start" }}>
          {reqs > 0 && <Link className="btn" href="/app/solicitudes">{reqs} solicitud(es) por decidir</Link>}
          {kyc > 0 && <Link className="btn ghost" href="/app/usuarios">{kyc} identidad(es) por verificar</Link>}
        </div>
      )}
      <Purchases />
      <section className="sec card scroll">
        <h2 style={{ marginBottom: 10 }}>Ciclos por verificar</h2>
        {queue.length === 0 ? <p className="empty">Nada pendiente.</p> : (
          <table className="stack">
            <thead><tr><th>Finca</th><th>Mes</th><th className="n">Ingresos</th><th className="n">Costos</th><th className="n">Neto / m²</th><th /></tr></thead>
            <tbody>
              {queue.map((c) => {
                const f = data.farms.find((x) => x.id === c.farm_id)!;
                return (
                  <motion.tr key={c.id} layout exit={{ opacity: 0 }}>
                    <td data-l="Finca">{f.name}<br /><span className="muted small">{data.companies.find((x) => x.id === f.company_id)?.name}</span></td>
                    <td data-l="Mes" style={{ textTransform: "capitalize" }}>{mLong(c.month)}</td>
                    <td data-l="Ingresos" className="n">{fmt.M(c.revenue)}</td>
                    <td data-l="Costos" className="n">{fmt.M(c.cost)}</td>
                    <td data-l="Neto / m²" className="n">{fmt.unit(npm(c, f))}</td>
                    <td><div className="acts">
                      <button className="btn sm ghost" type="button" onClick={() => run(() => sb.rpc("cp_review_cycle", { p_cycle: c.id, p_ok: false }), "Ciclo devuelto")}>Devolver</button>
                      <button className="btn sm" type="button" onClick={() => run(() => sb.rpc("cp_review_cycle", { p_cycle: c.id, p_ok: true }), "Ciclo verificado")}>Verificar</button>
                    </div></td>
                  </motion.tr>
                );
              })}
            </tbody>
          </table>
        )}
      </section>
      <section className="sec">
        <div className="sechead"><h2>Proyectos por decidir</h2></div>
        {projs.length === 0 && <p className="card empty">Nada pendiente.</p>}
        <Stagger className="grid">
          {projs.map((p) => {
            const ok = Object.values(p.permits).every(Boolean);
            return (
              <motion.div variants={item} key={p.id} className="card lot">
                <div className="ptitle"><span className="muted small">{data.companies.find((c) => c.id === p.company_id)?.name}</span><Pill s={p.status} /></div>
                <h3>{p.title}</h3>
                <dl>
                  <dt>Meta</dt><dd>{fmt.M(p.goal)}</dd>
                  {Object.entries(p.permits).map(([k, v]) => <FragmentKV key={k} k={k} v={v ? "Sí" : "Falta"} />)}
                </dl>
                <div className="acts">
                  {p.status === "submitted" && <button className="btn sm ghost" type="button" onClick={() => run(() => sb.rpc("cp_review_project", { p_project: p.id, p_status: "review" }), "En revisión")}>Revisar</button>}
                  <button className="btn sm ghost" type="button" onClick={() => run(() => sb.rpc("cp_review_project", { p_project: p.id, p_status: "changes" }), "Cambios pedidos")}>Pedir cambios</button>
                  <button className="btn sm" type="button" disabled={!ok} title={ok ? "" : "Faltan permisos"} onClick={() => run(() => sb.rpc("cp_review_project", { p_project: p.id, p_status: "open" }), "Proyecto abierto a inversionistas")}>Aprobar</button>
                </div>
              </motion.div>
            );
          })}
        </Stagger>
      </section>
    </>
  );
}
const FragmentKV = ({ k, v }: { k: string; v: string }) => <><dt style={{ textTransform: "capitalize" }}>Permiso {k}</dt><dd>{v}</dd></>;

export function Ledger() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const [co, setCo] = useState("");
  const [st, setSt] = useState("");
  const [me, setMe] = useState("");
  const rows = data.payouts.map((p) => {
    const cy = data.cycles.find((c) => c.id === p.cycle_id)!;
    const f = data.farms.find((x) => x.id === cy.farm_id)!;
    return { p, f, cy, company: data.companies.find((c) => c.id === f.company_id)! };
  }).filter((r) => (!co || r.company.id === co) && (!st || r.p.status === st) && (!me || r.p.method === me))
    .sort((a, b) => (a.p.pay_month < b.p.pay_month ? 1 : -1));
  const total = rows.reduce((a, r) => a + r.p.amount, 0);
  const csv = () => {
    const head = "fecha_pago,empresa,finca,ciclo,titular,banco,pais,cuenta,swift,red,moneda,monto_usd,tipo,estado\n";
    const q = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const body = rows.map((r) => { const b = data.banks.find((x) => x.owner === r.p.owner);
      return [r.p.pay_month, r.company.name, r.f.name, r.cy.month, b?.holder, b?.bank, b?.country, b?.account_number, b?.swift, b?.network, b?.currency, r.p.amount.toFixed(2), r.p.method, r.p.status].map(q).join(","); }).join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([head + body], { type: "text/csv" }));
    a.download = "pagos-coopropina.csv"; a.click();
  };
  const set = async (id: string, s: string) => {
    const { error } = await sb.rpc("cp_set_payout_status", { p_payout: id, p_status: s });
    if (error) toast(errMsg(error)); else { toast("Pago actualizado"); await refresh(); }
  };
  return (
    <>
      <div className="sechead"><h1>Pagos</h1><button className="btn ghost" type="button" onClick={csv}>Exportar CSV</button></div>
      <div className="filters">
        <select value={co} onChange={(e) => setCo(e.target.value)} aria-label="Empresa"><option value="">Todas las empresas</option>{data.companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
        <select value={st} onChange={(e) => setSt(e.target.value)} aria-label="Estado"><option value="">Todos los estados</option><option value="pending">Programado</option><option value="sent">Enviado</option><option value="cashed">Cobrado</option></select>
        <select value={me} onChange={(e) => setMe(e.target.value)} aria-label="Método"><option value="">Todos los métodos</option><option value="local">Transferencia local</option><option value="intl">Transferencia internacional</option><option value="crypto">Cripto</option></select>
      </div>
      <div className="card scroll">
        <p style={{ marginBottom: 10 }}><b>{rows.length}</b> pagos · <b>{fmt.M(total)}</b></p>
        <table className="stack">
          <thead><tr><th>Pago</th><th>Empresa / finca</th><th>Ciclo</th><th className="n">Monto</th><th>Destino</th><th>Estado</th><th /></tr></thead>
          <tbody>
            {rows.length === 0 && <tr><td colSpan={7} className="empty">Aún no hay pagos. Aparecen cuando una cooperativa distribuye un ciclo verificado.</td></tr>}
            {rows.map(({ p, f, cy, company }) => (
              <tr key={p.id}>
                <td data-l="Pago">{p.pay_month.slice(0, 7)}</td>
                <td data-l="Empresa">{company.name} · {f.name}</td>
                <td data-l="Ciclo" style={{ textTransform: "capitalize" }}>{mLong(cy.month)}</td>
                <td data-l="Monto" className="n">{fmt.M(p.amount)}</td>
                <td data-l="Destino">{(() => { const b = data.banks.find((x) => x.owner === p.owner); const who = data.people.find((x) => x.id === p.owner)?.full_name ?? "—";
                  return <>{who}<br /><span className="muted small">{b ? accountLine(b) : "Sin cuenta de cobro"}</span></>; })()}</td>
                <td data-l="Estado"><Pill s={p.status} /></td>
                <td>{p.status === "pending" && <button className="btn sm" type="button" onClick={() => set(p.id, "sent")}>Transferido</button>}
                  {p.status === "sent" && <button className="btn sm ghost" type="button" onClick={() => set(p.id, "cashed")}>Acreditado</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

const MODS: [keyof Mods, string][] = [["invest", "Venta de certificados"], ["cycles", "Ciclos mensuales"], ["projects", "Proyectos"], ["permits", "Permisos"], ["members", "Miembros"]];
const METH: [Method, string][] = [["local", "Transferencia local"], ["intl", "Transferencia internacional"], ["crypto", "Cripto (USDC, USDT, BTC)"]];

/** Per-company configuration: modules, payment methods, parameters, products. */
export function Config() {
  const { data, sb, refresh, toast } = useApp();
  const [sel, setSel] = useState(data.companies[0]?.id);
  const co = data.companies.find((c) => c.id === sel);
  const save = async (patch: Partial<Company>) => {
    const { error } = await sb.from("cp_companies").update(patch).eq("id", sel);
    if (error) toast(errMsg(error)); else { toast("Configuración guardada"); await refresh(); }
  };
  const addCompany = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const name = String(fd.get("name"));
    const id = name.toLowerCase().normalize("NFD").replace(/[^a-z0-9]/g, "").slice(0, 12);
    const { error } = await sb.from("cp_companies").insert({ id, name });
    if (error) toast(errMsg(error)); else { e.currentTarget.reset(); setSel(id); toast("Empresa agregada"); await refresh(); }
  };
  const addProduct = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const name = String(fd.get("name"));
    const key = name.toLowerCase().normalize("NFD").replace(/[^a-z]/g, "").slice(0, 12);
    const { error } = await sb.from("cp_products").upsert({ key, name, unit: fd.get("unit"), emoji: fd.get("emoji") || "🌱" });
    if (error) { toast(errMsg(error)); return; }
    if (co && !co.prods.includes(key)) await save({ prods: [...co.prods, key] }); else await refresh();
  };
  if (!co) return null;
  return (
    <>
      <div className="sechead"><h1>Configuración por empresa</h1>
        <select value={sel} onChange={(e) => setSel(e.target.value)} style={{ maxWidth: 300 }} aria-label="Empresa">
          {data.companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </div>
      <div className="two">
        <div className="card">
          <h2>{co.name}</h2>
          <h3 className="sec" style={{ marginTop: 20 }}>Módulos</h3>
          <div className="checks">{MODS.map(([k, l]) => (
            <label key={k}><input type="checkbox" checked={co.mods[k]} onChange={(e) => save({ mods: { ...co.mods, [k]: e.target.checked } })} />{l}</label>
          ))}</div>
          <h3 style={{ marginTop: 20 }}>Métodos de pago</h3>
          <div className="checks">{METH.map(([k, l]) => (
            <label key={k}><input type="checkbox" checked={!!co.methods[k]}
              disabled={!!co.methods[k] && Object.values(co.methods).filter(Boolean).length === 1}
              onChange={(e) => save({ methods: { ...co.methods, [k]: e.target.checked } })} />{l}</label>
          ))}</div>
          <h3 style={{ marginTop: 20 }}>Productos</h3>
          <div className="checks">{data.products.map((p) => {
            const used = data.farms.some((f) => f.company_id === co.id && f.product === p.key);
            return (
              <label key={p.key}><input type="checkbox" checked={co.prods.includes(p.key)} disabled={used && co.prods.includes(p.key)}
                onChange={(e) => save({ prods: e.target.checked ? [...co.prods, p.key] : co.prods.filter((x) => x !== p.key) })} />{p.emoji} {p.name}</label>
            );
          })}</div>
          <form className="form" style={{ marginTop: 12 }} onSubmit={addProduct}>
            <label>Nuevo producto<input name="name" placeholder="Café" required /></label>
            <label>Unidad<input name="unit" placeholder="kg" required /></label>
            <label>Ícono<input name="emoji" placeholder="☕" /></label>
            <div className="acts full"><button className="btn sm ghost">Agregar producto</button></div>
          </form>
        </div>
        <div style={{ display: "grid", gap: 18 }}>
          <form className="card form" key={co.id} onSubmit={(e) => {
            e.preventDefault(); const fd = new FormData(e.currentTarget);
            save({ share: +fd.get("share")! / 100, wht: +fd.get("wht")! / 100, min_m2: +fd.get("min")! });
          }}>
            <h3 className="full">Parámetros</h3>
            <label>Participación del inversionista (%)<input name="share" type="number" step="0.1" min={0} max={100} defaultValue={co.share * 100} /></label>
            <label>Retención (%)<input name="wht" type="number" step="0.1" min={0} max={100} defaultValue={co.wht * 100} /></label>
            <label className="full">Mínimo m² por certificado<input name="min" type="number" min={1} defaultValue={co.min_m2} /></label>
            <div className="acts full"><button className="btn">Guardar</button></div>
          </form>
          <form className="card form" onSubmit={addCompany}>
            <h3 className="full">Nueva empresa</h3>
            <label className="full">Nombre<input name="name" required /></label>
            <p className="note full" style={{ textAlign: "left" }}>Empieza con todos los módulos activos.</p>
            <div className="acts full"><button className="btn ghost">Agregar empresa</button></div>
          </form>
        </div>
      </div>
    </>
  );
}

/** Purchases waiting for payment or for confirmation. Confirming issues the certificate (bank or Administración). */
export function Purchases() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const rows = data.certs.filter((c) => c.status === "pending_payment" || c.status === "payment_sent")
    .sort((a, b) => (a.status === b.status ? 0 : a.status === "payment_sent" ? -1 : 1));
  const run = async (fn: string, id: string, ok: string) => {
    const { error } = await sb.rpc(fn, { p_cert: id });
    if (error) toast(errMsg(error)); else { toast(ok); await refresh(); }
  };
  return (
    <section className="sec card scroll">
      <h2 style={{ marginBottom: 10 }}>Pagos de compra por confirmar</h2>
      {rows.length === 0 ? <p className="empty">Nada pendiente.</p> : (
        <table className="stack">
          <thead><tr><th>Referencia</th><th>Inversionista</th><th>Finca</th><th className="n">Monto</th><th>Pago</th><th /></tr></thead>
          <tbody>
            {rows.map((c) => {
              const f = data.farms.find((x) => x.id === c.farm_id)!;
              return (
                <motion.tr key={c.id} layout>
                  <td data-l="Referencia"><b>{c.reference}</b><br /><span className="muted small">{new Date(c.created_at).toLocaleDateString("es-DO")}</span></td>
                  <td data-l="Inversionista">{data.people.find((p) => p.id === c.owner)?.full_name ?? "—"}</td>
                  <td data-l="Finca">{f.name}</td>
                  <td data-l="Monto" className="n">{fmt.M(c.m2 * c.price_m2)}<br /><span className="muted small">{fmt.num(c.m2)} m²</span></td>
                  <td data-l="Pago"><Pill s={c.status} /><br /><span className="muted small">{rail(c.pay_rail ?? "bank_local").name}{c.tx_ref ? ` · ${c.tx_ref.slice(0, 12)}…` : ""}</span></td>
                  <td><div className="acts">
                    <button className="btn sm ghost" type="button" onClick={() => run("cp_cancel_purchase", c.id, "Compra cancelada")}>Cancelar</button>
                    <button className="btn sm" type="button" onClick={() => run("cp_confirm_purchase", c.id, "Pago confirmado. Certificado emitido.")}>Confirmar pago</button>
                  </div></td>
                </motion.tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}
