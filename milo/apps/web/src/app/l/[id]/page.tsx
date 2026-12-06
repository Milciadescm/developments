'use client';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';
import Icon from '@/components/Icon';
import Photo from '@/components/Photo';
import { backend, plain } from '@/lib/data';
import { facts, KIND_LABEL, money, monthlyCost, unit } from '@/lib/format';
import { useSession } from '@/lib/session';
import { activePromos, launchPrice, promoLabel } from '@/lib/promos';
import type { Listing, LoiFinancing } from '@/lib/types';

const isSale = (l: Listing) => l.kind === 'sale' || l.kind === 'commercial_sale' || l.kind === 'project';

export default function ListingPage() {
  const { id } = useParams<{ id: string }>();
  const [l, setL] = useState<Listing | null | undefined>(undefined);
  useEffect(() => { backend.listing(id).then(setL).catch(() => setL(null)); }, [id]);
  if (l === undefined) return <p className="wrap sub">Cargando…</p>;
  if (!l) return <div className="wrap"><h1>Este anuncio ya no está disponible</h1><p className="sub">Puede que se haya vendido o pausado. <Link href="/">Volver a buscar</Link></p></div>;
  return <Detail l={l} />;
}

function Detail({ l }: { l: Listing }) {
  const { favs, toggleFav } = useSession(), fav = favs.includes(l.id), sale = isSale(l);
  const asked = launchPrice(l) ?? l.price;
  const cost = sale ? monthlyCost(l.currency === 'DOP' ? asked / 63 : asked) : null; // estimate in US$, ~RD$63 per dollar
  const photos = l.photos.length ? l.photos : Array(5).fill('');
  return (
    <div className="detail-wrap">
      <div className="hero" style={{ position: 'relative' }}>
        <Photo seed={l.id} src={l.photos[0]} height={300} label={l.title}>
          <Link href="/" className="gl" aria-label="Volver a la búsqueda" style={{ position: 'absolute', top: 14, left: 14, width: 44, height: 44, borderRadius: 22, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--ink)' }}><Icon name="back" /></Link>
          <button className="heart gl" style={{ top: 14, right: 14, width: 44, height: 44, borderRadius: 22 }} aria-pressed={fav} aria-label="Guardar" onClick={() => toggleFav(l.id)}><Icon name="heart" color={fav ? '#E8492A' : '#121A2B'} fill={fav ? '#E8492A' : 'none'} /></button>
          {l.demo && <span className="gl small" style={{ position: 'absolute', left: 14, bottom: 22, padding: '5px 10px', borderRadius: 12, fontWeight: 600 }}>Ejemplo ilustrativo</span>}
        </Photo>
      </div>
      <div className="mosaic">{photos.slice(0, 5).map((p, i) => <Photo key={i} seed={l.id + i} src={p || undefined} height="100%" label={l.title} />)}</div>

      <div className="cols">
        <div className="detail">
          <div style={{ padding: '18px 16px 22px', display: 'grid', gap: 10 }}>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <span className="pill red"><span style={{ width: 8, height: 8, borderRadius: 4, background: 'var(--red)' }} />{KIND_LABEL[l.kind]}</span>
              {l.titleVerified && <span className="pill green">✓ Título verificado por Milo</span>}
              {l.badge && <span className="pill">{l.badge}</span>}
              {activePromos(l).map(p => <span key={p.code} className="pill promo">{promoLabel(p, l)}</span>)}
            </div>
            {launchPrice(l) && <span className="strike" style={{ fontSize: 18 }}>{money(l.price, l.currency)}</span>}
            <div style={{ fontFamily: 'var(--display)', fontWeight: 700, fontSize: 38, lineHeight: 1, overflowWrap: 'anywhere' }}>{money(launchPrice(l) ?? l.price, l.currency)}<span className="sub" style={{ fontSize: 16, fontFamily: 'var(--font)' }}>{unit(l.period)}</span></div>
            {l.area && sale && <span className="sub">{money(asked / l.area, l.currency)}/m²</span>}
            <div style={{ fontSize: 17 }}>{facts(l)}</div>
            <h1 style={{ fontSize: 22, fontFamily: 'var(--font)', fontWeight: 600 }}>{l.title}</h1>
            <span className="sub">{l.sector}, {l.city} · ubicación aproximada</span>
            {cost && <a href="#costo" className="btn soft" style={{ justifyContent: 'space-between', color: 'var(--ink)' }}><span>Pago est.: <b>{money(cost.total)}/mes</b></span><span style={{ color: 'var(--blue)' }}>Ver desglose</span></a>}
          </div>

          {l.description && <section><h2>Descripción</h2><p style={{ margin: 0 }}>{l.description}</p></section>}
          <section><h2>Detalles</h2>{[
            ['Tipo', String(l.attributes.type || KIND_LABEL[l.kind])], ['Habitaciones', l.beds], ['Baños', l.baths], ['Área', l.area ? l.area.toLocaleString('en-US') + ' m²' : null],
            ['Parqueos', l.parking], ['Estado del título', l.titleVerified ? 'Verificado en el Registro de Títulos' : 'En verificación'],
          ].filter(r => r[1] != null && r[1] !== '').map(r => <div className="row" key={String(r[0])}><span className="sub" style={{ fontSize: 15 }}>{r[0]}</span><b>{String(r[1])}</b></div>)}</section>

          {l.value ? <section><h2>Valor Estimado Milo</h2>
            <div className="met"><span className="l">Valor estimado</span><span className="v">{money(l.value)}</span><span className="n">{l.price > l.value ? ((l.price / l.value - 1) * 100).toFixed(1) + '% sobre' : ((1 - l.price / l.value) * 100).toFixed(1) + '% bajo'} el precio pedido. No es una tasación.</span></div>
          </section> : null}

          {cost && <section id="costo"><h2>Costo mensual estimado</h2>
            {[['Hipoteca (80%, 10.5%, 20 años)', cost.loan], ['IPI', cost.ipi], ['Mantenimiento', cost.maintenance], ['Seguro', cost.insurance]].map(r =>
              <div className="row" key={String(r[0])}><span className="sub" style={{ fontSize: 15 }}>{r[0]}</span><b className="num">{money(Number(r[1]))}</b></div>)}
            <div className="row"><b>Total</b><b className="num">{money(cost.total)}/mes</b></div>
            <p className="sub small">Estimado. El IPI se calcula sobre el valor que excede la exención vigente. No es una oferta de crédito.</p>
          </section>}

          <section id="visita"><h2>Agenda una visita</h2><Tour l={l} /></section>
          <section id="mensaje"><h2>Escribe al anunciante</h2><Message l={l} /></section>
          {sale && <section id="carta"><h2>Carta de intención</h2><Loi l={l} /></section>}
          <section><p className="sub small" style={{ margin: 0 }}>Milo no vende inmuebles directamente: primero la debida diligencia (título, impuestos, cargas y gravámenes); tu agente cierra ante notario. Caveat emptor: verifica siempre con tu abogado.</p></section>
        </div>

        <aside className="aside">
          <b style={{ fontFamily: 'var(--display)', fontSize: 30 }}>{money(launchPrice(l) ?? l.price, l.currency)}<span className="sub" style={{ fontSize: 15 }}>{unit(l.period)}</span></b>
          <span className="sub" style={{ marginTop: -8 }}>{facts(l)}</span>
          <a className="btn block" href="#visita">Agendar visita</a>
          <a className="btn ghost block" href="#mensaje">Escribir</a>
          {sale && <a className="btn soft block" href="#carta">Enviar carta de intención</a>}
          {cost && <span className="sub">Pago estimado {money(cost.total)}/mes</span>}
        </aside>
      </div>

      <div className="actionbar gl">
        <span style={{ flex: 1, display: 'grid', lineHeight: 1.2 }}><b style={{ fontSize: 17 }}>{money(launchPrice(l) ?? l.price, l.currency)}{unit(l.period)}</b><span className="sub small">{facts(l)}</span></span>
        <a className="btn" href="#visita">Agendar visita</a>
      </div>
    </div>
  );
}

function useAction() {
  const [busy, setBusy] = useState(false), [err, setErr] = useState(''), [done, setDone] = useState(false);
  const run = async (f: () => Promise<void>) => {
    setBusy(true); setErr('');
    try { await f(); setDone(true); }
    catch (e) { const m = plain(e); if (/Entra a tu cuenta/.test(m)) location.href = '/entrar?next=' + encodeURIComponent(location.pathname); else setErr(m); }
    setBusy(false);
  };
  return { busy, err, done, run };
}

function Tour({ l }: { l: Listing }) {
  const days = Array.from({ length: 6 }, (_, i) => { const d = new Date(); d.setDate(d.getDate() + i + 1); return d; });
  const [day, setDay] = useState(0), [slots, setSlots] = useState<number[]>([]), [video, setVideo] = useState(false), a = useAction();
  const HOURS = [9, 11, 14, 16, 18];
  if (a.done) return <div className="okbox"><b>Solicitud enviada.</b> El anunciante confirma uno de tus horarios por el chat de Milo.</div>;
  return <div style={{ display: 'grid', gap: 10 }}>
    <div style={{ display: 'flex', gap: 8, overflowX: 'auto' }}>{days.map((d, i) =>
      <button key={i} className="chip" aria-pressed={day === i} onClick={() => { setDay(i); setSlots([]); }} style={{ flexDirection: 'column', minHeight: 58, lineHeight: 1.1 }}>
        <span className="small">{d.toLocaleDateString('es-DO', { weekday: 'short' })}</span><span>{d.getDate()}</span></button>)}</div>
    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>{HOURS.map(h =>
      <button key={h} className="chip" aria-pressed={slots.includes(h)} onClick={() => setSlots(slots.includes(h) ? slots.filter(x => x !== h) : slots.length < 3 ? [...slots, h] : slots)}>{h > 12 ? h - 12 : h}:00 {h < 12 ? 'a. m.' : 'p. m.'}</button>)}</div>
    <label style={{ display: 'flex', gap: 10, alignItems: 'center', minHeight: 44 }}><input type="checkbox" checked={video} onChange={e => setVideo(e.target.checked)} style={{ width: 22, height: 22 }} />Visita por video</label>
    {a.err && <p className="err">{a.err}</p>}
    <button className="btn ghost" disabled={!slots.length || a.busy} onClick={() => a.run(() => backend.requestTour(l.id, slots.map(h => { const d = new Date(days[day]); d.setHours(h, 0, 0, 0); return d; }), video))}>
      {slots.length ? `Solicitar ${slots.length} ${slots.length === 1 ? 'horario' : 'horarios'}` : 'Elige hasta 3 horarios'}</button>
  </div>;
}

function Message({ l }: { l: Listing }) {
  const [msg, setMsg] = useState(`Hola, me interesa "${l.title}". ¿Sigue disponible?`), [ok, setOk] = useState(false), a = useAction();
  if (a.done) return <div className="okbox"><b>Mensaje enviado.</b> Lo verás en tus conversaciones de Milo.</div>;
  return <div style={{ display: 'grid', gap: 10 }}>
    <label className="field">Tu mensaje<textarea value={msg} onChange={e => setMsg(e.target.value)} /></label>
    <label style={{ display: 'flex', gap: 10, alignItems: 'flex-start', fontSize: 13 }}><input type="checkbox" checked={ok} onChange={e => setOk(e.target.checked)} style={{ width: 22, height: 22, flex: 'none', margin: 0 }} />
      Acepto el acuerdo de intermediación de Milo: si compro o alquilo este inmueble, pago la comisión indicada en el anuncio. La introducción queda protegida por 12 meses.</label>
    {a.err && <p className="err">{a.err}</p>}
    <button className="btn" disabled={!ok || !msg.trim() || a.busy} onClick={() => a.run(() => backend.inquire(l.id, msg))}>Enviar mensaje</button>
    <p className="sub small" style={{ margin: 0 }}>Tu teléfono y correo no se comparten: todo va por el chat de Milo (Ley 172-13).</p>
  </div>;
}

function Loi({ l }: { l: Listing }) {
  const [price, setPrice] = useState(String(Math.round(l.price * 0.95))), [fin, setFin] = useState<LoiFinancing>('bank_mortgage');
  const [dd, setDd] = useState(30), [earn, setEarn] = useState(10), [cond, setCond] = useState(''), a = useAction();
  if (a.done) return <div className="okbox"><b>Carta de intención enviada.</b> No es vinculante; el vendedor puede aceptar, rechazar o contraofertar.</div>;
  return <div style={{ display: 'grid', gap: 12 }}>
    <p className="sub" style={{ margin: 0 }}>Expresas tu interés de buena fe (bona fide) con precio y condiciones. No es una compra: la debida diligencia viene primero.</p>
    <label className="field">Precio ofrecido (US$)<input inputMode="decimal" value={price} onChange={e => setPrice(e.target.value.replace(/[^\d.]/g, ''))} /></label>
    <div className="field">Cómo pagarías<div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>{([['cash', 'Contado'], ['bank_mortgage', 'Hipoteca bancaria'], ['private_loan', 'Préstamo privado']] as const).map(([k, n]) =>
      <button key={k} className="chip" aria-pressed={fin === k} onClick={() => setFin(k)}>{n}</button>)}</div></div>
    <div className="field">Debida diligencia<div style={{ display: 'flex', gap: 8 }}>{[15, 30, 45].map(d => <button key={d} className="chip" aria-pressed={dd === d} onClick={() => setDd(d)}>{d} días</button>)}</div></div>
    <div className="field">Arras al firmar la promesa<div style={{ display: 'flex', gap: 8 }}>{[5, 10, 20].map(d => <button key={d} className="chip" aria-pressed={earn === d} onClick={() => setEarn(d)}>{d}%</button>)}</div></div>
    <label className="field">Condiciones (opcional)<input value={cond} onChange={e => setCond(e.target.value)} placeholder="Sujeto a tasación y aprobación del banco" /></label>
    {a.err && <p className="err">{a.err}</p>}
    <button className="btn soft" disabled={!(+price > 0) || a.busy} onClick={() => a.run(() => backend.letterOfIntent(l.id, +price, fin, dd, earn, cond))}>Enviar carta de intención</button>
  </div>;
}
