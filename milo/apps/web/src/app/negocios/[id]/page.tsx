'use client';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';
import Icon from '@/components/Icon';
import Photo from '@/components/Photo';
import { backend, plain, track } from '@/lib/data';
import { money, payment, pnl, short, thousands } from '@/lib/format';
import { useSession } from '@/lib/session';
import { activePromos, launchPrice, promoLabel } from '@/lib/promos';
import type { FinancialYear, Listing, Teaser } from '@/lib/types';

const LINES: [string, (y: FinancialYear, c: ReturnType<typeof pnl>) => number, '' | 'b' | 'h'][] = [
  ['Ingresos', y => y.revenue, 'b'], ['Costo de ventas', y => -y.cogs, ''], ['Utilidad bruta', (y, c) => c.grossProfit, 'b'], ['Nómina', y => -y.payroll, ''],
  ['Alquiler del local', y => -y.rent, ''], ['Luz, agua y gas', y => -y.utilities, ''], ['Mercadeo', y => -y.marketing, ''], ['Otros gastos', y => -y.otherOpex, ''],
  ['Salario del dueño', y => -y.ownerComp, ''], ['EBITDA', (y, c) => c.ebitda, 'b'], ['+ Salario del dueño', y => y.ownerComp, ''], ['+ Ajustes no recurrentes', y => y.addbacks, ''],
  ['Flujo del dueño (SDE)', (y, c) => c.sde, 'h'], ['Depreciación', y => -y.depreciation, ''], ['Intereses', y => -y.interest, ''], ['ISR (impuesto sobre la renta)', y => -y.incomeTax, ''],
  ['Utilidad neta', (y, c) => c.netIncome, 'b'],
];

export default function BusinessPage() {
  const { id } = useParams<{ id: string }>(), { user, favs, toggleFav } = useSession();
  const [l, setL] = useState<Listing | null | undefined>(undefined), [t, setT] = useState<Teaser | null>(null), [fin, setFin] = useState<FinancialYear[] | null>(null);
  const [err, setErr] = useState(''), [busy, setBusy] = useState(false), [loi, setLoi] = useState(false), [broker, setBroker] = useState(false), [down, setDown] = useState(1);

  useEffect(() => {
    backend.listing(id).then(setL).catch(() => setL(null));
    backend.teaser(id).then(setT).catch(() => setT(null));
  }, [id]);
  useEffect(() => { backend.financials(id).then(setFin).catch(() => setFin(null)); }, [id, user]);
  useEffect(() => { track(id, 'view'); }, [id]);

  if (l === undefined) return <p className="wrap sub">Cargando…</p>;
  if (!l) return <div className="wrap"><h1>Este negocio ya no está disponible</h1><p className="sub"><Link href="/?m=business">Ver otros negocios</Link></p></div>;

  const a = l.attributes as Record<string, unknown>, locked = !fin;
  const sign = async () => {
    if (!user) { location.href = '/entrar?next=' + encodeURIComponent(location.pathname); return; }
    setBusy(true); setErr('');
    try { await backend.signNda(id); setFin(await backend.financials(id)); } catch (e) { setErr(plain(e)); }
    setBusy(false);
  };
  const sendLoi = async () => {
    setBusy(true); setErr('');
    try { await backend.letterOfIntent(id, l.price, 'cash', 30, 10, 'Sujeto a debida diligencia financiera y cesión del contrato de alquiler'); setLoi(true); } catch (e) { setErr(plain(e)); }
    setBusy(false);
  };

  const years = fin || [];
  const shown = years.length ? years.slice(-3) : [2023, 2024, 2025].map(y => ({ year: y } as FinancialYear));
  const sfin = Number(a.seller_financing_pct || 0), dp = [0.6, 0.8, 1][down];
  const seller = sfin ? l.price * Math.min(1 - dp, sfin / 100) : 0, cash = l.price - seller, pay = payment(seller, 8, 36), cf = t?.cashFlow || 0;
  const premises = a.real_estate === 'owned' ? 'Propio, entra en la venta' : a.real_estate === 'leased' ? `Alquilado · ${a.lease_years_left} años restantes` : 'Sin local';
  const fav = favs.includes(l.id);
  const terms: [string, string][] = [['Local', premises], ['Inventario', 'Incluido en el precio'], ['Financiamiento del vendedor', sfin ? `Hasta ${sfin}% · 3 años` : 'No, solo contado o banco'],
    ['Entrenamiento', `${a.training_weeks ?? '—'} semanas con el dueño`], ['No competencia', '3 años en la provincia'], ['Motivo de la venta', String(a.reason_for_sale ?? '—')],
    ['Empleados', `${a.employees ?? '—'}`], ['Debida diligencia', '30 días tras la carta de intención']];
  const rev = t ? (years.length ? years.map(y => y.revenue) : [t.revenue]) : [];
  const max = Math.max(1, ...rev);

  const action = locked ? <button className="btn block" disabled={busy} onClick={sign}>Firmar NDA y ver finanzas</button>
    : loi ? <button className="btn ok block" disabled>Carta de intención enviada</button>
      : <button className="btn block" disabled={busy} onClick={sendLoi}>Enviar carta de intención</button>;

  return (
    <div className="detail-wrap">
      <div className="hero" style={{ position: 'relative' }}>
        <Photo seed={l.id} src={l.photos[0]} height={260} business label={l.title}>
          <Link href="/?m=business" className="gl" aria-label="Volver a negocios" style={{ position: 'absolute', top: 14, left: 14, width: 44, height: 44, borderRadius: 22, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--ink)' }}><Icon name="back" /></Link>
          <button className="heart gl" style={{ top: 14, right: 14, width: 44, height: 44, borderRadius: 22 }} aria-pressed={fav} aria-label="Guardar" onClick={() => toggleFav(l.id)}><Icon name="heart" color={fav ? '#E8492A' : '#121A2B'} fill={fav ? '#E8492A' : 'none'} /></button>
          {l.demo && <span className="gl small" style={{ position: 'absolute', left: 14, bottom: 14, padding: '5px 10px', borderRadius: 12, fontWeight: 600 }}>Ejemplo ilustrativo</span>}
        </Photo>
      </div>
      <div className="mosaic">{['Fachada', 'Salón', 'Operación', 'Equipos', 'Entorno'].map((n, i) =>
        <Photo key={n} seed={l.id} src={l.photos[i]} height="100%" business style={{ opacity: 1 - i * 0.07 }}><span className="pill" style={{ position: 'absolute', left: 12, bottom: 12, background: 'rgba(255,255,255,.9)', color: 'var(--ink)' }}>{n}</span></Photo>)}</div>

      <div className="cols">
        <div className="detail">
          <div style={{ padding: '18px 16px 22px', display: 'grid', gap: 12 }}>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}><span className="pill amber">Negocio en venta · {String(a.business_sector || '')}</span>{t && t.yearsReported > 0 && <span className="pill green">✓ Finanzas cotejadas con IR-2</span>}{activePromos(l).map(p => <span key={p.code} className="pill promo">{promoLabel(p, l)}</span>)}</div>
            <h1 style={{ fontSize: 30 }}>{l.title}</h1>
            <span className="sub">{l.sector}, {l.city} · desde {String(a.established_year ?? '—')} · {String(a.employees ?? '—')} empleados</span>
            <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>{launchPrice(l) && <span className="strike" style={{ fontSize: 20 }}>{money(l.price)}</span>}<b style={{ fontFamily: 'var(--display)', fontSize: 34 }}>{money(launchPrice(l) ?? l.price)}</b><span className="sub">precio pedido</span></div>
            {t ? <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 8 }}>
              {[['Ingresos ' + t.fiscalYear, short(t.revenue), t.growthPct != null ? (t.growthPct >= 0 ? '+' : '') + t.growthPct + '% vs. año anterior' : ''],
                ['Flujo del dueño', short(t.cashFlow), Math.round((t.cashFlow / t.revenue) * 100) + '% de las ventas'],
                ['EBITDA', short(t.ebitda), 'Antes de intereses e impuestos'],
                ['Múltiplo', t.priceToCashFlow ? t.priceToCashFlow.toFixed(2) + '×' : '—', 'Precio ÷ flujo · ' + (t.priceToRevenue?.toFixed(2) ?? '—') + '× ventas']].map(m =>
                <div className="met" key={m[0]}><span className="l">{m[0]}</span><span className="v">{m[1]}</span><span className="n">{m[2]}</span></div>)}
            </div> : <p className="sub">El vendedor aún no publica el resumen financiero.</p>}
            <span className="sub small">Flujo del dueño (SDE): lo que gana quien opera el negocio, antes de su salario, intereses, impuestos y depreciación.</span>
          </div>

          {years.length > 0 && <section><h2>Ventas y flujo del dueño</h2>
            <div role="img" aria-label={'Ingresos por año: ' + years.map(y => y.year + ' ' + thousands(y.revenue) + ' mil').join(', ')}
              style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'flex-end', height: 190, borderBottom: '1px solid var(--line)', paddingBottom: 8 }}>
              {years.map(y => { const s = pnl(y).sde; return <div key={y.year} style={{ display: 'grid', justifyItems: 'center', gap: 6 }}>
                <div style={{ display: 'flex', gap: 5, alignItems: 'flex-end', height: 160 }}>
                  {[[y.revenue, '#C9D6F7', 'var(--ink-2)'], [s, 'var(--blue)', 'var(--blue-d)']].map(([v, c, tc], i) =>
                    <div key={i} style={{ display: 'grid', justifyItems: 'center', gap: 3 }}><span className="small" style={{ fontWeight: 600, color: String(tc) }}>{thousands(+v)}</span>
                      <span style={{ display: 'block', width: 48, borderRadius: '6px 6px 2px 2px', background: String(c), height: Math.round((+v / max) * 130) }} /></div>)}
                </div><span className="sub">{y.year}</span></div>; })}
            </div>
            <p className="sub small">Miles de US$ · <span style={{ color: '#9DB0E8' }}>■</span> Ingresos · <span style={{ color: 'var(--blue)' }}>■</span> Flujo del dueño</p>
          </section>}

          <section><h2>Estado de resultados</h2>
            <div className="card" style={{ position: 'relative', overflow: 'hidden' }}>
              <div className={locked ? 'locked' : ''} aria-hidden={locked}>
                <div className="pl" style={{ fontWeight: 600, color: 'var(--mute)', background: '#F3F5FA' }}><span>US$ miles</span>{shown.map(y => <span key={y.year}>{y.year}</span>)}</div>
                {LINES.map(([n, f, k]) => <div key={n} className={'pl ' + k}><span>{n}</span>{shown.map(y => <span key={y.year}>{locked ? '000' : thousands(f(y, pnl(y)))}</span>)}</div>)}
              </div>
              {locked && <div className="gl" style={{ position: 'absolute', left: '50%', top: 70, transform: 'translateX(-50%)', width: 'min(420px, 92%)', padding: 20, borderRadius: 22, display: 'grid', gap: 10, textAlign: 'center' }}>
                <span style={{ justifySelf: 'center' }}><Icon name="lock" size={26} color="var(--blue)" /></span>
                <b style={{ fontSize: 17 }}>Firma el acuerdo de confidencialidad</b>
                <span className="sub">Verás 3 años de ingresos y gastos, los ajustes, el nombre comercial y la dirección. El vendedor sabe quién firmó.</span>
                <button className="btn" disabled={busy} onClick={sign}>Firmar NDA</button>
              </div>}
            </div>
            {err && <p className="err" style={{ marginTop: 10 }}>{err}</p>}
          </section>

          <section><h2>Términos de la venta</h2>{terms.map(([k, v]) => <div className="row" key={k}><span className="sub" style={{ fontSize: 15 }}>{k}</span><b style={{ textAlign: 'right' }}>{v}</b></div>)}</section>

          <section className="mobile-only"><h2>Cómo se paga</h2><Struct /></section>

          <section><h2>Lo que verifica Milo</h2>
            {[['Ventas declaradas a la DGII', 'IR-2 e IT-1 cuadran con los estados financieros'], ['Nómina en la TSS', 'Empleados reportados el último mes'], ['RNC y registro mercantil', 'Vigentes en la Cámara de Comercio'],
              [a.real_estate === 'owned' ? 'Título del inmueble' : 'Contrato de alquiler', a.real_estate === 'owned' ? 'Certificación de estado jurídico sin cargas' : 'Admite cesión con aviso al propietario'], ['Sin litis registradas', 'Tribunales laborales y de tierras']].map(c =>
              <div className="row" key={c[0]} style={{ justifyContent: 'flex-start' }}><span className="pill green" style={{ width: 24, height: 24, padding: 0, justifyContent: 'center' }}>✓</span><span><b style={{ fontWeight: 600 }}>{c[0]}</b> <span className="sub">· {c[1]}</span></span></div>)}
            <p className="sub small">{l.demo ? 'Ejemplo ilustrativo: cifras inventadas para la demostración. ' : ''}Los resultados pasados no garantizan los futuros. Revisa con tu contador y tu abogado antes de comprar.</p>
          </section>
        </div>

        <aside className="aside">
          <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}><b style={{ fontFamily: 'var(--display)', fontSize: 32 }}>{money(launchPrice(l) ?? l.price)}</b><span className="sub">precio pedido</span></div>
          {t?.priceToCashFlow && <span className="sub" style={{ marginTop: -8 }}>{t.priceToCashFlow.toFixed(2)}× flujo del dueño · {t.priceToRevenue?.toFixed(2)}× ventas</span>}
          {action}
          <button className={broker ? 'btn ok block' : 'btn ghost block'} onClick={() => setBroker(true)}>{broker ? 'Un intermediario te escribe hoy' : 'Hablar con un intermediario'}</button>
          <div style={{ borderTop: '1px solid var(--line-2)', paddingTop: 8 }}><b>Cómo se paga</b><Struct /></div>
        </aside>
      </div>

      <div className="actionbar gl">
        <span style={{ flex: 1, display: 'grid', lineHeight: 1.2 }}><b style={{ fontSize: 17 }}>{money(launchPrice(l) ?? l.price)}</b><span className="sub small">{t?.priceToCashFlow ? t.priceToCashFlow.toFixed(2) + '× flujo del dueño' : 'precio pedido'}</span></span>
        <span style={{ flex: 'none' }}>{action}</span>
      </div>
    </div>
  );

  function Struct() {
    return <div style={{ display: 'grid', gap: 4, marginTop: 8 }}>
      <div style={{ display: 'flex', gap: 6 }}>{['60% inicial', '80% inicial', 'Contado'].map((n, i) => <button key={n} className="chip" style={{ flex: 1, justifyContent: 'center', minHeight: 36, fontSize: 13 }} aria-pressed={down === i} onClick={() => setDown(i)}>{n}</button>)}</div>
      {[['Pago inicial', money(cash)], ['Financia el vendedor', seller ? money(seller) : 'No'], ['Cuota mensual', seller ? money(pay) : '—'],
        ['Flujo después de cuotas', cf ? money(cf - pay * 12) + '/año' : '—'], ['Retorno el primer año', cf ? Math.round(((cf - pay * 12) / cash) * 100) + '% de lo invertido' : '—']].map(r =>
        <div className="row" key={r[0]} style={{ padding: '8px 0', fontSize: 14 }}><span className="sub">{r[0]}</span><b className="num">{r[1]}</b></div>)}
      <span className="sub small">Financiación del vendedor al 8% anual, 36 cuotas. Estimado, no es una oferta de crédito.</span>
    </div>;
  }
}
