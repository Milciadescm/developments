"use client";

import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { useApp } from "@/lib/store";
import type { ReqKind, ReqStatus, Request } from "@/lib/types";
import { Modal, Stagger, errMsg, item } from "../Modal";
import { Tracker, type Step } from "../Tracker";
import { Pill } from "./Shared";

export const KIND: Record<ReqKind, string> = { financing: "Financiamiento", farm: "Alta de finca", other: "Otra solicitud" };
const ACT: Record<string, string> = {
  submitted: "Enviada", resubmit: "Reenviada", pre_approve: "Pre-aprobada", approve: "Aprobada",
  deny: "Denegada", changes: "Cambios pedidos", disburse: "Desembolsada", withdraw: "Retirada",
};
type Action = "withdraw" | "resubmit" | "pre_approve" | "changes" | "deny" | "approve" | "disburse";
const BTN: Record<Action, [string, string]> = {
  withdraw: ["Retirar", "ghost"], resubmit: ["Reenviar", ""], pre_approve: ["Pre-aprobar", ""],
  changes: ["Pedir cambios", "ghost"], deny: ["Denegar", "ghost"], approve: ["Aprobar", "gold"], disburse: ["Desembolsar", "gold"],
};

function reqSteps(r: Request): Step[] {
  const order: ReqStatus[] = ["submitted", "pre_approved", "approved", "disbursed"];
  const lvl = r.status === "changes" ? 0 : Math.max(0, order.indexOf(r.status));
  const s: Step[] = [
    { label: r.status === "changes" ? "Cambios pedidos" : "Enviada", note: "Solicitante", done: r.status !== "changes" },
    { label: "Pre-aprobada", note: "Administración", done: lvl >= 1 },
    { label: "Aprobada", note: r.kind === "financing" ? "Banco" : "Administración", done: lvl >= 2 },
  ];
  if (r.kind === "financing") s.push({ label: "Desembolsada", note: "Banco", done: lvl >= 3 });
  return s;
}

/** Actions the signed-in user may take; mirrors cp_decide_request on the server. */
function actionsFor(r: Request, me: { id: string; role: string }): Action[] {
  const a: Action[] = [];
  const admin = me.role === "admin", bank = me.role === "bank";
  if (r.requester === me.id) {
    if (r.status === "changes") a.push("resubmit");
    if (["submitted", "changes", "pre_approved"].includes(r.status)) a.push("withdraw");
  }
  if (admin && r.status === "submitted") a.push("pre_approve");
  if (admin && ["submitted", "pre_approved"].includes(r.status)) a.push("changes", "deny");
  if (bank && r.kind === "financing" && r.status === "pre_approved") a.push("deny");
  if (r.status === "pre_approved" && ((r.kind === "financing" && (bank || admin)) || (r.kind !== "financing" && admin))) a.push("approve");
  if ((bank || admin) && r.kind === "financing" && r.status === "approved") a.push("disburse");
  return a;
}

const OPEN: ReqStatus[] = ["submitted", "pre_approved", "changes", "approved"];

/** Requests with progress, history and the decisions the user can take. */
export function RequestList({ filter, empty = "No hay solicitudes." }: { filter?: (r: Request) => boolean; empty?: string }) {
  const { data, fmt, sb, refresh, toast } = useApp();
  const [tab, setTab] = useState<"open" | "closed">("open");
  const [note, setNote] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const all = data.requests.filter(filter ?? (() => true));
  const rows = all.filter((r) => (tab === "open") === OPEN.includes(r.status));
  const who = (id: string | null) => data.people.find((p) => p.id === id)?.full_name ?? (id === data.me.id ? data.me.full_name : "—");
  async function act(r: Request, a: Action) {
    const n = note[r.id]?.trim() ?? "";
    if ((a === "deny" || a === "changes") && !n) { toast("Escriba el motivo en la nota"); return; }
    setBusy(r.id + a);
    const { error } = await sb.rpc("cp_decide_request", { p_req: r.id, p_action: a, p_note: n || null });
    setBusy(null);
    if (error) toast(errMsg(error)); else { toast(`Solicitud: ${ACT[a].toLowerCase()}`); setNote({ ...note, [r.id]: "" }); await refresh(); }
  }
  return (
    <>
      <div className="seg" role="group" aria-label="Estado" style={{ marginBottom: 14 }}>
        <button type="button" aria-pressed={tab === "open"} onClick={() => setTab("open")}>En curso ({all.filter((r) => OPEN.includes(r.status)).length})</button>
        <button type="button" aria-pressed={tab === "closed"} onClick={() => setTab("closed")}>Cerradas ({all.filter((r) => !OPEN.includes(r.status)).length})</button>
      </div>
      {rows.length === 0 && <p className="card empty">{empty}</p>}
      <Stagger className="grid">
        <AnimatePresence>
          {rows.map((r) => {
            const f = data.farms.find((x) => x.id === r.farm_id);
            const co = data.companies.find((x) => x.id === r.company_id);
            const ev = data.events.filter((e) => e.request_id === r.id);
            const acts = actionsFor(r, data.me);
            const needsNote = acts.some((a) => a === "deny" || a === "changes" || a === "approve" || a === "pre_approve");
            return (
              <motion.div variants={item} key={r.id} layout className="card" style={{ gridColumn: "1/-1" }}>
                <div className="ptitle"><span className="muted small">{KIND[r.kind]} · {co?.name ?? "—"}{f ? ` · ${f.name}` : ""}</span><Pill s={r.status} /></div>
                <h3 style={{ margin: "4px 0 8px" }}>{r.title}</h3>
                <dl className="kv">
                  <dt>Solicitante</dt><dd>{who(r.requester)}</dd>
                  {r.amount != null && <><dt>Monto</dt><dd>{fmt.M(r.amount)}</dd></>}
                  {r.term_months != null && <><dt>Plazo</dt><dd>{r.term_months} meses</dd></>}
                  {r.kind === "farm" && r.details.area_m2 != null && <><dt>Área</dt><dd>{fmt.num(Number(r.details.area_m2))} m²</dd></>}
                  <dt>Enviada</dt><dd>{new Date(r.created_at).toLocaleDateString("es-DO")}</dd>
                </dl>
                {r.purpose && <p className="muted small" style={{ margin: "8px 0" }}>{r.purpose}</p>}
                {!["denied", "withdrawn"].includes(r.status) && <Tracker compact steps={reqSteps(r)} />}
                <details className="hist">
                  <summary>Historial ({ev.length})</summary>
                  <ol>{ev.map((e) => (
                    <li key={e.id}><b>{ACT[e.action] ?? e.action}</b> · {who(e.actor)} · <span className="muted small">{new Date(e.at).toLocaleString("es-DO", { dateStyle: "medium", timeStyle: "short" })}</span>
                      {e.note && <div className="muted small">“{e.note}”</div>}</li>
                  ))}</ol>
                </details>
                {acts.length > 0 && (
                  <div style={{ display: "grid", gap: 8, marginTop: 10 }}>
                    {needsNote && <input placeholder="Nota (obligatoria para denegar o pedir cambios)" value={note[r.id] ?? ""}
                      onChange={(e) => setNote({ ...note, [r.id]: e.target.value })} aria-label="Nota" />}
                    <div className="acts">
                      {acts.map((a) => (
                        <button key={a} type="button" className={`btn sm ${BTN[a][1]}`} disabled={busy === r.id + a} onClick={() => act(r, a)}>{BTN[a][0]}</button>
                      ))}
                    </div>
                  </div>
                )}
              </motion.div>
            );
          })}
        </AnimatePresence>
      </Stagger>
    </>
  );
}

/** New request: financing, a new farm, or anything else. Producers and cooperatives. */
export function NewRequest({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { data, fmt, sb, refresh, toast } = useApp();
  const [kind, setKind] = useState<ReqKind>("financing");
  const [err, setErr] = useState<string | null>(null);
  const farms = data.farms.filter((f) => f.producer_id === data.me.id || (data.me.role === "coop" && f.company_id === data.me.company_id));
  const co = data.companies.find((c) => c.id === data.me.company_id);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const g = (k: string) => String(fd.get(k) ?? "").trim();
    const details = kind === "farm" ? {
      location: g("loc"), product: g("product"), area_m2: +g("area"), price_m2: fmt.toUSD(+g("price")),
      yield_m2: +g("yield") || 0, unit_price: fmt.toUSD(+g("uprice") || 0), unit_cost: fmt.toUSD(+g("ucost") || 0),
    } : {};
    const { error } = await sb.rpc("cp_submit_request", {
      p_kind: kind, p_title: g("title"), p_farm: kind === "farm" ? null : g("farm") || null,
      p_amount: kind === "financing" ? fmt.toUSD(+g("amount")) : null, p_term: kind === "financing" ? +g("term") : null,
      p_purpose: g("purpose") || null, p_details: details,
    });
    if (error) { setErr(errMsg(error)); return; }
    toast("Solicitud enviada. Administración la revisará."); onClose(); await refresh();
  }
  return (
    <Modal open={open} onClose={onClose} title="Nueva solicitud">
      <form className="form" onSubmit={submit} key={kind}>
        <label className="full">Tipo<select value={kind} onChange={(e) => setKind(e.target.value as ReqKind)}>
          {(Object.keys(KIND) as ReqKind[]).map((k) => <option key={k} value={k}>{KIND[k]}</option>)}</select></label>
        <label className="full">{kind === "farm" ? "Nombre de la finca" : "Título"}<input name="title" required /></label>
        {kind !== "farm" && <label className="full">Finca<select name="farm" defaultValue={farms[0]?.id ?? ""}>
          <option value="">Ninguna en particular</option>{farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}</select></label>}
        {kind === "financing" && <>
          <label>Monto ({fmt.sym})<input name="amount" type="number" min={1} required /></label>
          <label>Plazo (meses)<input name="term" type="number" min={1} max={120} defaultValue={12} required /></label>
        </>}
        {kind === "farm" && <>
          <label>Ubicación<input name="loc" required /></label>
          <label>Producto<select name="product">{data.products.filter((p) => !co || co.prods.includes(p.key)).map((p) => <option key={p.key} value={p.key}>{p.emoji} {p.name}</option>)}</select></label>
          <label>Área (m²)<input name="area" type="number" min={1} required /></label>
          <label>Precio por m² ({fmt.sym})<input name="price" type="number" step="0.01" min={0.01} required /></label>
          <label>Rendimiento por m²/mes<input name="yield" type="number" step="0.0001" min={0} /></label>
          <label>Precio por unidad ({fmt.sym})<input name="uprice" type="number" step="0.01" min={0} /></label>
          <label>Costo por unidad ({fmt.sym})<input name="ucost" type="number" step="0.01" min={0} /></label>
        </>}
        <label className="full">{kind === "financing" ? "Uso de los fondos" : "Descripción"}<textarea name="purpose" rows={3} required /></label>
        {err && <p className="err full" role="alert">{err}</p>}
        <div className="acts full"><button className="btn ghost" type="button" onClick={onClose}>Cancelar</button><button className="btn">Enviar solicitud</button></div>
        <p className="note full" style={{ textAlign: "left" }}>Ruta: Administración pre-aprueba; {kind === "financing" ? "el banco aprueba y desembolsa" : "Administración aprueba"}. Verá cada paso aquí.</p>
      </form>
    </Modal>
  );
}

export function RequestsPage() {
  const { data } = useApp();
  const [open, setOpen] = useState(false);
  const canSubmit = data.me.role === "prod" || data.me.role === "coop";
  const sub = { admin: "Pre-apruebe, apruebe, deniegue o pida cambios. Cada decisión queda registrada.",
    bank: "Financiamientos pre-aprobados por Administración: apruebe, deniegue o desembolse.",
    prod: "Sus solicitudes y en qué paso van.", coop: "Solicitudes de su cooperativa y sus productores.", inv: "" }[data.me.role];
  return (
    <>
      <div className="sechead"><div><h1>Solicitudes</h1><p className="muted">{sub}</p></div>
        {canSubmit && <button className="btn" type="button" onClick={() => setOpen(true)}>Nueva solicitud</button>}</div>
      <RequestList empty={canSubmit ? "Aún no hay solicitudes. Envíe la primera." : "Nada por decidir."} />
      {canSubmit && <NewRequest open={open} onClose={() => setOpen(false)} />}
    </>
  );
}
