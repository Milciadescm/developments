"use client";

import { motion } from "motion/react";
import { useState } from "react";
import { npm } from "@/lib/calc";
import { CURS, addM, mLong, thisMonth } from "@/lib/money";
import { useApp } from "@/lib/store";
import { Modal, Stagger, errMsg, item } from "../Modal";
import { Pill } from "./Shared";

export function CoopHome() {
  const { data, fmt, sb, refresh, toast } = useApp();
  const co = data.companies.find((c) => c.id === data.me.company_id)!;
  const farms = data.farms.filter((f) => f.company_id === co.id);
  const cycles = data.cycles.filter((c) => farms.some((f) => f.id === c.farm_id));
  const [open, setOpen] = useState(false);
  const [farmForm, setFarmForm] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const sold = farms.reduce((a, f) => a + (data.sold[f.id]?.sold ?? 0), 0);
  const raised = farms.reduce((a, f) => a + (data.sold[f.id]?.sold ?? 0) * f.price_m2, 0);
  const pend = cycles.filter((c) => c.status === "reported").length;
  const toDist = cycles.filter((c) => c.status === "verified" && !c.distributed);

  async function report(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const { error } = await sb.rpc("cp_report_cycle", {
      p_farm: fd.get("farm"), p_month: fd.get("month") + "-01", p_units: +fd.get("units")!,
      p_revenue: fmt.toUSD(+fd.get("rev")!), p_cost: fmt.toUSD(+fd.get("cost")!), p_note: fd.get("note") || null,
    });
    if (error) { setErr(errMsg(error)); return; }
    setOpen(false); toast("Ciclo reportado. Administración lo verificará."); await refresh();
  }
  async function distribute(id: string) {
    const { data: n, error } = await sb.rpc("cp_distribute", { p_cycle: id });
    if (error) toast(errMsg(error)); else { toast(`${n} pagos programados`); await refresh(); }
  }
  async function addFarm(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const { error } = await sb.from("cp_farms").insert({
      company_id: co.id, name: fd.get("name"), location: fd.get("loc"), product: fd.get("product"),
      area_m2: +fd.get("area")!, price_m2: fmt.toUSD(+fd.get("price")!), yield_m2: +fd.get("yield")!,
      unit_price: fmt.toUSD(+fd.get("uprice")!), unit_cost: fmt.toUSD(+fd.get("ucost")!),
    });
    if (error) { setErr(errMsg(error)); return; }
    setFarmForm(false); toast("Finca agregada"); await refresh();
  }
  return (
    <>
      <div className="sechead"><h1>{co.name}</h1>
        <div className="acts">
          {co.mods.invest && <button className="btn ghost" type="button" onClick={() => { setFarmForm(true); setErr(null); }}>Agregar finca</button>}
          {co.mods.cycles && <button className="btn" type="button" onClick={() => { setOpen(true); setErr(null); }}>Reportar ciclo</button>}
        </div>
      </div>
      <Stagger className="kpis">
        <motion.div variants={item} className="kpi"><b>{farms.length}</b><span>fincas</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.num(sold)} m²</b><span>en certificados</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{fmt.M(raised)}</b><span>capital captado</span></motion.div>
        <motion.div variants={item} className="kpi"><b>{pend}</b><span>ciclos en verificación</span></motion.div>
      </Stagger>
      {toDist.length > 0 && (
        <section className="sec card">
          <h2>Listos para distribuir</h2>
          {toDist.map((c) => {
            const f = farms.find((x) => x.id === c.farm_id)!;
            return (
              <div className="li" key={c.id} style={{ alignItems: "center" }}>
                <span><b>{f.name}</b> · <span style={{ textTransform: "capitalize" }}>{mLong(c.month)}</span> · neto {fmt.unit(npm(c, f))}/m²</span>
                <button className="btn sm gold" type="button" onClick={() => distribute(c.id)}>Distribuir</button>
              </div>
            );
          })}
        </section>
      )}
      <section className="sec card scroll">
        <h2 style={{ marginBottom: 10 }}>Ciclos recientes</h2>
        <table className="stack">
          <thead><tr><th>Finca</th><th>Mes</th><th className="n">Ingresos</th><th className="n">Costos</th><th className="n">Neto / m²</th><th>Estado</th></tr></thead>
          <tbody>
            {[...cycles].sort((a, b) => (a.month < b.month ? 1 : -1)).slice(0, 12).map((c) => {
              const f = farms.find((x) => x.id === c.farm_id)!;
              return (
                <tr key={c.id}>
                  <td data-l="Finca">{f.name}</td>
                  <td data-l="Mes" style={{ textTransform: "capitalize" }}>{mLong(c.month)}</td>
                  <td data-l="Ingresos" className="n">{fmt.M(c.revenue)}</td>
                  <td data-l="Costos" className="n">{fmt.M(c.cost)}</td>
                  <td data-l="Neto / m²" className="n">{fmt.unit(npm(c, f))}</td>
                  <td data-l="Estado"><Pill s={c.status} />{c.distributed && <span className="muted small"> · distribuido</span>}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
      <Modal open={open} onClose={() => setOpen(false)} title="Reportar ciclo mensual">
        <form className="form" onSubmit={report}>
          <label className="full">Finca<select name="farm">{farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}</select></label>
          <label>Mes<input name="month" type="month" defaultValue={addM(thisMonth(), -1)} max={thisMonth()} required /></label>
          <label>Producción (unidades)<input name="units" type="number" min={0} required /></label>
          <label>Ingresos ({CURS[fmt.cur].s})<input name="rev" type="number" min={0} required /></label>
          <label>Costos ({CURS[fmt.cur].s})<input name="cost" type="number" min={0} required /></label>
          <label className="full">Nota<textarea name="note" placeholder="Facturas, boletas de pesaje, recibos de entrega" /></label>
          {err && <p className="err full" role="alert">{err}</p>}
          <div className="acts full"><button className="btn">Enviar a verificación</button></div>
        </form>
      </Modal>
      <Modal open={farmForm} onClose={() => setFarmForm(false)} title="Agregar finca">
        <form className="form" onSubmit={addFarm}>
          <label className="full">Nombre<input name="name" required /></label>
          <label>Ubicación<input name="loc" /></label>
          <label>Producto<select name="product">{co.prods.map((k) => <option key={k} value={k}>{data.products.find((p) => p.key === k)?.name ?? k}</option>)}</select></label>
          <label>Área (m²)<input name="area" type="number" min={1} required /></label>
          <label>Precio por m² ({CURS[fmt.cur].s})<input name="price" type="number" step="0.01" min={0.01} required /></label>
          <label>Rendimiento por m² al mes<input name="yield" type="number" step="0.0001" min={0} required /></label>
          <label>Precio por unidad ({CURS[fmt.cur].s})<input name="uprice" type="number" step="0.01" min={0} required /></label>
          <label>Costo por unidad ({CURS[fmt.cur].s})<input name="ucost" type="number" step="0.01" min={0} required /></label>
          {err && <p className="err full" role="alert">{err}</p>}
          <div className="acts full"><button className="btn">Guardar</button></div>
        </form>
      </Modal>
    </>
  );
}
