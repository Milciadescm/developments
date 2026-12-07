'use client';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import Gallery from '@/components/Gallery';
import Icon from '@/components/Icon';
import { backend, listingStats, plain, track } from '@/lib/data';
import { shareListing } from '@/lib/share';
import { facts, isLand, KIND_LABEL, landText, money, monthlyCost, perM2, TAREA_M2, unit } from '@/lib/format';
import LandUnitToggle from '@/components/LandUnitToggle';
import { useLandUnit } from '@/lib/landUnit';
import { useSession } from '@/lib/session';
import { activePromos, launchPrice, promoLabel } from '@/lib/promos';
import type { Listing, ListingStats, LoiFinancing } from '@/lib/types';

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
  const asked = launchPrice(l) ?? l.price, lu = useLandUnit();
  const land = /finca|solar|terreno/i.test(String(l.attributes.type || ''));
  const cost = sale && !land ? monthlyCost(l.currency === 'DOP' ? asked / 63 : asked) : null; // estimate in US$, ~RD$63 per dollar
  const href = '/l/' + l.id, share = () => shareListing(l.id, l.title, href);
  const [stats, setStats] = useState<ListingStats | null>(null), [pinned, setPinned] = useState(false), top = useRef<HTMLDivElement>(null);
  useEffect(() => { track(l.id, 'view'); listingStats(l.id).then(setStats).catch(() => {}); }, [l.id]);
  // The compact bar slides in once the photos scroll away (Airbnb's sticky section bar).
  useEffect(() => {
    const el = top.current; if (!el) return;
    const io = new IntersectionObserver(([e]) => setPinned(!e.isIntersecting), { rootMargin: '-64px 0px 0px 0px' });
    io.observe(el); return () => io.disconnect();
  }, []);
  const saveBtn = (cls: string, label = true) => <button className={cls} aria-pressed={fav} aria-label={fav ? 'Quitar de guardados' : 'Guardar'} onClick={() => toggleFav(l.id)}>
    <span className="heart-ic"><Icon name="heart" size={18} color={fav ? '#E8492A' : 'currentColor'} fill={fav ? '#E8492A' : 'none'} /></span>{label && (fav ? 'Guardado' : 'Guardar')}</button>;
  const shareBtn = (cls: string, label = true) => <button className={cls} aria-label="Compartir" onClick={share}><Icon name="share" size={18} />{label && 'Compartir'}</button>;
  return (
    <div className="detail-wrap">
      <nav className={'dnav gl' + (pinned ? ' on' : '')} aria-label="Secciones del anuncio" aria-hidden={!pinned}>
        <Link href="/" className="dnav-ic" aria-label="Volver a la búsqueda" tabIndex={pinned ? 0 : -1}><Icon name="back" size={20} /></Link>
        <span className="dnav-title">{l.title}</span>
        <span className="dnav-links">{[['fotos', 'Fotos'], ['detalles', 'Detalles'], ...(cost ? [['costo', 'Costo mensual']] : []), ['visita', 'Visita'], ['mensaje', 'Mensaje']].map(([k, n]) =>
          <a key={k} href={'#' + k} tabIndex={pinned ? 0 : -1}>{n}</a>)}</span>
        <span className="dnav-sp" />
        <b className="dnav-price">{money(asked, l.currency)}<span className="sub" style={{ fontWeight: 500 }}>{unit(l.period)}</span></b>
        {shareBtn('dnav-ic', false)}{saveBtn('dnav-ic', false)}
        <a className="btn dnav-cta" href="#visita" tabIndex={pinned ? 0 : -1}>Agendar visita</a>
      </nav>

      <div className="dhead">
        <Link href="/" className="sub" style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}><Icon name="back" size={18} /> Búsqueda</Link>
        <span style={{ flex: 1 }} />
        {shareBtn('textbtn')}{saveBtn('textbtn')}
      </div>
      <div ref={top}>
        <Gallery l={l}>
          <Link href="/" className="gl gal-fab" aria-label="Volver a la búsqueda" style={{ left: 14 }}><Icon name="back" /></Link>
          <span className="gal-fabs">{shareBtn('gl gal-fab', false)}{saveBtn('gl gal-fab heart', false)}</span>
          {l.demo && <span className="gl small gal-note">Ejemplo ilustrativo</span>}
        </Gallery>
      </div>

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
            {l.area && sale && <span className="sub">{isLand(l.area) && lu === 'tareas' ? money(asked / l.area * TAREA_M2, l.currency) + '/tarea · ' : isLand(l.area) ? money(asked / l.area * 10000, l.currency) + '/ha · ' : ''}{perM2(asked / l.area, l.currency)}/m²</span>}
            <div style={{ fontSize: 17, display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>{facts(l, lu)}{l.area && isLand(l.area) ? <LandUnitToggle /> : null}</div>
            <h1 style={{ fontSize: 22, fontFamily: 'var(--font)', fontWeight: 600 }}>{l.title}</h1>
            <span className="sub">{l.sector}, {l.city} · ubicación aproximada</span>
            {stats && stats.views > 0 && <span className="sub small statline"><Icon name="eye" size={15} /> {stats.views.toLocaleString('es-DO')} {stats.views === 1 ? 'vista' : 'vistas'}
              {stats.saves > 0 && <> · <Icon name="heart" size={14} /> {stats.saves} {stats.saves === 1 ? 'guardado' : 'guardados'}</>}</span>}
            {cost && <a href="#costo" className="btn soft" style={{ justifyContent: 'space-between', color: 'var(--ink)' }}><span>Pago est.: <b>{money(cost.total)}/mes</b></span><span style={{ color: 'var(--blue)' }}>Ver desglose</span></a>}
          </div>

          {l.highlights?.length ? <section><h2>Lo más destacado</h2><ul className="highlights">{l.highlights.map(h =>
            <li key={h}><span className="hl-dot"><Icon name="check" size={14} color="var(--green)" stroke={3} /></span>{h}</li>)}</ul></section> : null}
          {l.description && <section><h2>Descripción</h2>{l.description.split('\n\n').map((para, i) => <p key={i} style={{ margin: i ? '12px 0 0' : 0 }}>{para}</p>)}</section>}
          <section id="detalles"><h2>Detalles</h2>{[
            ['Tipo', String(l.attributes.type || KIND_LABEL[l.kind])], ['Habitaciones', l.beds], ['Baños', l.baths], ['Área', l.area ? l.area.toLocaleString('en-US') + ' m²' : null],
            ['Parqueos', l.parking], ...(l.area && isLand(l.area) ? [[lu === 'ha' ? 'Hectáreas' : 'Tareas', landText(l.area, lu)], ['Acres', (l.area / 4046.86).toLocaleString('es-DO', { maximumFractionDigits: 1 })]] : []),
            ['Estado del título', l.titleVerified ? 'Verificado en el Registro de Títulos' : 'En verificación'],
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
          <span className="sub" style={{ marginTop: -8 }}>{facts(l, lu)}</span>
          <a className="btn block" href="#visita">Agendar visita</a>
          <a className="btn ghost block" href="#mensaje">Escribir</a>
          {sale && <a className="btn soft block" href="#carta">Enviar carta de intención</a>}
          {cost && <span className="sub">Pago estimado {money(cost.total)}/mes</span>}
        </aside>
      </div>

      <div className="actionbar gl">
        <span style={{ flex: 1, display: 'grid', lineHeight: 1.2 }}><b style={{ fontSize: 17 }}>{money(launchPrice(l) ?? l.price, l.currency)}{unit(l.period)}</b><span className="sub small">{facts(l, lu)}</span></span>
        <a className="btn" href="#visita">Agendar visita</a>
      </div>
    </div>
  );
}

function useAction(id: string) {
  const [busy, setBusy] = useState(false), [err, setErr] = useState(''), [done, setDone] = useState(false);
  const run = async (f: () => Promise<void>) => {
    setBusy(true); setErr('');
    try { await f(); setDone(true); track(id, 'contact'); }
    catch (e) { const m = plain(e); if (/Entra a tu cuenta/.test(m)) location.href = '/entrar?next=' + encodeURIComponent(location.pathname); else setErr(m); }
    setBusy(false);
  };
  return { busy, err, done, run };
}

function Tour({ l }: { l: Listing }) {
  const days = Array.from({ length: 6 }, (_, i) => { const d = new Date(); d.setDate(d.getDate() + i + 1); return d; });
  const [day, setDay] = useState(0), [slots, setSlots] = useState<number[]>([]), [video, setVideo] = useState(false), a = useAction(l.id);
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
  const [msg, setMsg] = useState(`Hola, me interesa "${l.title}". ¿Sigue disponible?`), [ok, setOk] = useState(false), a = useAction(l.id);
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
  const [dd, setDd] = useState(30), [earn, setEarn] = useState(10), [cond, setCond] = useState(''), a = useAction(l.id);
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
