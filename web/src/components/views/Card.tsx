"use client";

import { motion } from "motion/react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { mLong } from "@/lib/money";
import { useApp } from "@/lib/store";
import { accountLine } from "../BankForm";
import { Stagger, item } from "../Modal";
import { VisaCard, last4 } from "../VisaCard";

/** Demo-only settings kept in this browser. A live card program keeps them at the issuer. */
function useLocal<T extends object>(key: string, init: T) {
  const [v, setV] = useState<T>(init);
  useEffect(() => { try { const s = localStorage.getItem(key); if (s) setV({ ...init, ...JSON.parse(s) }); } catch {} }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  const set = (p: Partial<T>) => setV((o) => { const n = { ...o, ...p }; try { localStorage.setItem(key, JSON.stringify(n)); } catch {} return n; });
  return [v, set] as const;
}
export const CARD_KEY = "coopropina-card-demo";
export const CARD0 = { frozen: false, online: true, atm: true, intl: false, limit: 1500, payouts: false, wallet: false };
export const SEC_KEY = "coopropina-security-demo";
export const SEC0 = { twofa: false, alerts: true, device: true };

const Ico = ({ d }: { d: string }) => <svg viewBox="0 0 24 24" aria-hidden><path d={d} /></svg>;
const IC = {
  plus: "M12 5v14M5 12h14",
  doc: "M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h6",
  card: "M3 6h18v12H3zM3 10h18M7 15h4",
  shield: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z M9 12l2 2 4-4",
};

/** Bank-app style greeting and quick actions, above the balance. */
export function Hello() {
  const { data } = useApp();
  const h = new Date().getHours();
  const hi = h < 12 ? "Buenos días" : h < 19 ? "Buenas tardes" : "Buenas noches";
  const first = (data.me.full_name ?? "").split(" ")[0];
  return (
    <>
      <div className="hello"><h1>{hi}{first ? `, ${first}` : ""}</h1></div>
      <nav className="qa" aria-label="Acciones rápidas">
        <Link href="/app/invertir"><i><Ico d={IC.plus} /></i>Invertir</Link>
        <Link href="/app/estado"><i><Ico d={IC.doc} /></i>Estado</Link>
        <Link href="/app/tarjeta"><i><Ico d={IC.card} /></i>Tarjeta</Link>
        <Link href="/app/seguridad"><i><Ico d={IC.shield} /></i>Seguridad</Link>
      </nav>
    </>
  );
}

/** Accounts list and alerts, below the balance. */
export function Accounts({ capital, upcoming, nextLabel }: { capital: number; upcoming: number; nextLabel: string | null }) {
  const { data, fmt } = useApp();
  const [card] = useLocal(CARD_KEY, CARD0);
  const pend = data.certs.filter((c) => c.owner === data.me.id && c.status === "pending_payment").length;
  return (
    <>
      <section className="sec">
        <div className="sechead"><h2>Mis cuentas</h2></div>
        <Stagger className="accts">
          <motion.div variants={item}><Link className="acct" href="/app/estado">
            <span className="ic">CP</span><span><b>Certificados de producción</b><span className="muted small">Capital invertido</span></span>
            <span className="amt">{fmt.M(capital)}</span><span className="chev">›</span></Link></motion.div>
          <motion.div variants={item}><Link className="acct" href="/app/estado">
            <span className="ic gold">$</span><span><b>Pagos por cobrar</b><span className="muted small">{nextLabel ?? "Sin pagos programados"}</span></span>
            <span className="amt">{fmt.M(upcoming)}</span><span className="chev">›</span></Link></motion.div>
          <motion.div variants={item}><Link className="acct" href="/app/tarjeta">
            <span className="ic ink">{last4(data.me.id)}</span><span><b>Tarjeta de débito Visa</b><span className="muted small">{card.frozen ? "Congelada · concepto" : "Concepto · próximamente"}</span></span>
            <span className="amt">{fmt.M(0)}</span><span className="chev">›</span></Link></motion.div>
          <motion.div variants={item}><Link className="acct" href="/app/perfil">
            <span className="ic ink">⇄</span><span><b>Cuenta de cobro</b><span className="muted small">{data.bank ? accountLine(data.bank) : "Agregue dónde recibir sus pagos"}</span></span>
            <span className="amt" /><span className="chev">›</span></Link></motion.div>
        </Stagger>
      </section>
      {(pend > 0 || data.me.kyc_status !== "verified") && (
        <section className="sec" style={{ display: "grid", gap: 8 }}>
          {pend > 0 && <div className="alertc"><span className="dot" /><div><b>{pend} compra(s) esperando su pago</b><div className="muted small">Pague por banco o cripto e infórmelo con “Ya pagué”.</div></div></div>}
          {data.me.kyc_status !== "verified" && <Link href="/app/seguridad" className="alertc" style={{ textDecoration: "none", color: "inherit" }}><span className="dot" /><div><b>Verifique su identidad</b><div className="muted small">Necesaria para emitir certificados a su nombre y recibir pagos.</div></div></Link>}
        </section>
      )}
    </>
  );
}

export function CardPage() {
  const { data, fmt } = useApp();
  const [c, set] = useLocal(CARD_KEY, CARD0);
  const sw = (k: keyof typeof CARD0, title: string, note: string) => (
    <label><span>{title}<small>{note}</small></span>
      <input type="checkbox" className="sw" checked={!!c[k]} onChange={(e) => set({ [k]: e.target.checked })} /></label>
  );
  const payouts = data.payouts.filter((p) => p.owner === data.me.id).sort((a, b) => (a.pay_month < b.pay_month ? 1 : -1)).slice(0, 3);
  return (
    <>
      <div className="sechead"><div><h1>Tarjeta</h1><p className="muted">Débito Visa Coopropiña: sus pagos mensuales, listos para usar.</p></div></div>
      <VisaCard name={data.me.full_name ?? "Titular"} id={data.me.id} frozen={c.frozen} />
      <p className="note" style={{ marginTop: 10 }}>Toque la tarjeta para girarla. Concepto: aún no se emite.</p>
      <nav className="qa" aria-label="Acciones de tarjeta">
        <button type="button" onClick={() => set({ frozen: !c.frozen })}><i><Ico d="M12 2v20M4 6l16 12M20 6L4 18" /></i>{c.frozen ? "Descongelar" : "Congelar"}</button>
        <button type="button" onClick={() => set({ wallet: !c.wallet })}><i><Ico d="M3 7h18v12H3zM16 13h2M3 7l3-3h12l3 3" /></i>{c.wallet ? "En billetera" : "A billetera"}</button>
        <Link href="/app/estado"><i><Ico d={IC.doc} /></i>Movimientos</Link>
        <Link href="/app/seguridad"><i><Ico d={IC.shield} /></i>Seguridad</Link>
      </nav>
      <section className="sec">
        <div className="sechead"><h2>Controles</h2></div>
        <div className="ctl">
          {sw("payouts", "Recibir mis pagos en la tarjeta", "Cada pago mensual se acredita al instante, sin esperar al banco.")}
          {sw("online", "Compras en línea", "Comercios por internet.")}
          {sw("atm", "Retiros en cajero", "Red de cajeros en el país.")}
          {sw("intl", "Uso internacional", "Compras y retiros fuera del país.")}
          <div className="row"><span>Límite diario<small>{fmt.M(c.limit)} por día</small></span>
            <input type="range" min={100} max={10000} step={100} value={c.limit} onChange={(e) => set({ limit: +e.target.value })} aria-label="Límite diario" style={{ width: 150 }} /></div>
        </div>
      </section>
      <section className="sec">
        <div className="sechead"><h2>Lo que llegaría a su tarjeta</h2></div>
        {payouts.length === 0 ? <p className="card empty">Sus pagos mensuales aparecerán aquí.</p> : (
          <div className="accts">{payouts.map((p) => (
            <div key={p.id} className="acct"><span className="ic gold">+</span>
              <span><b>Pago mensual</b><span className="muted small">{mLong(p.pay_month)}</span></span>
              <span className="amt" style={{ color: "var(--ok)" }}>+{fmt.M(p.amount)}</span><span /></div>
          ))}</div>
        )}
      </section>
      <section className="sec card">
        <h2>Cómo funcionaría</h2>
        <ol className="muted" style={{ margin: "10px 0 0", paddingLeft: 20, display: "grid", gap: 6 }}>
          <li>Un banco emisor aliado abre una cuenta de débito a su nombre, enlazada a Coopropiña.</li>
          <li>Cada pago mensual se acredita a esa cuenta al momento de distribuirse.</li>
          <li>Usa la tarjeta física o virtual donde se acepte la red, o transfiere a su banco.</li>
        </ol>
        <p className="note" style={{ textAlign: "left", marginTop: 12 }}>Requiere contrato con banco emisor y programa de la red de tarjetas, cumplimiento KYC/AML y PCI. Los ajustes de esta pantalla se guardan solo en este navegador.</p>
      </section>
    </>
  );
}

export function SecurityPage() {
  const { data } = useApp();
  const [s, set] = useLocal(SEC_KEY, SEC0);
  const items: [string, string, boolean, React.ReactNode][] = [
    ["Identidad verificada", data.me.kyc_status === "verified" ? "Verificada por Administración" : data.me.kyc_status === "rejected" ? "Rechazada: contacte a Administración" : "Pendiente: Administración revisa su documento", data.me.kyc_status === "verified", null],
    ["Verificación en dos pasos", "Código por SMS o app de autenticación al entrar", s.twofa, <input key="t" type="checkbox" className="sw" checked={s.twofa} onChange={(e) => set({ twofa: e.target.checked })} aria-label="Verificación en dos pasos" />],
    ["Alertas de movimientos", "Aviso por cada compra, pago y cambio de cuenta", s.alerts, <input key="a" type="checkbox" className="sw" checked={s.alerts} onChange={(e) => set({ alerts: e.target.checked })} aria-label="Alertas" />],
    ["Cuenta de cobro registrada", data.bank ? accountLine(data.bank) : "Agregue dónde recibir sus pagos", !!data.bank, data.bank ? null : <Link key="b" className="btn sm ghost" href="/app/perfil">Agregar</Link>],
    ["Dispositivo de confianza", "Este navegador", s.device, <input key="d" type="checkbox" className="sw" checked={s.device} onChange={(e) => set({ device: e.target.checked })} aria-label="Dispositivo de confianza" />],
  ];
  const done = items.filter((i) => i[2]).length;
  const pct = Math.round((done / items.length) * 100);
  return (
    <>
      <div className="sechead"><div><h1>Seguridad</h1><p className="muted">Proteja su cuenta y su dinero.</p></div></div>
      <section className="card sscore">
        <div className="ring" style={{ "--v": pct } as React.CSSProperties}><b>{done}/{items.length}</b></div>
        <div><h2>{pct === 100 ? "Su cuenta está protegida" : "Complete su protección"}</h2>
          <p className="muted small" style={{ marginTop: 4 }}>{pct === 100 ? "Todo en orden." : `Le faltan ${items.length - done} paso(s).`}</p></div>
      </section>
      <section className="sec ctl">
        {items.map(([t, n, ok, ctl]) => (
          <div key={t} className={`check${ok ? " ok" : ""}`}><span className="st">{ok ? "✓" : ""}</span><span><b>{t}</b><small className="muted" style={{ display: "block" }}>{n}</small></span>{ctl}</div>
        ))}
      </section>
      <section className="sec card">
        <h2>Si algo no se ve bien</h2>
        <p className="muted" style={{ marginTop: 6 }}>Congele su tarjeta y revise su actividad. Coopropiña nunca le pedirá su contraseña ni códigos por teléfono, correo o chat.</p>
        <div className="acts" style={{ justifyContent: "flex-start", marginTop: 12 }}>
          <Link className="btn" href="/app/tarjeta">Congelar tarjeta</Link>
          <Link className="btn ghost" href="/app/actividad">Ver mi actividad</Link>
        </div>
        <p className="note" style={{ textAlign: "left", marginTop: 12 }}>Demostración: la verificación en dos pasos y las alertas se guardan solo en este navegador; la identidad sí viene de su perfil.</p>
      </section>
    </>
  );
}
