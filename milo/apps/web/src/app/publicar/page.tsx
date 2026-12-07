'use client';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useMemo, useState } from 'react';
import Icon from '@/components/Icon';
import { backend, draftKind, IS_DEMO, plain } from '@/lib/data';
import { money, pnl } from '@/lib/format';
import { useSession } from '@/lib/session';
import { promoLabel, promoTypesFor } from '@/lib/promos';
import type { Draft, Promo } from '@/lib/types';

const PinPicker = dynamic(() => import('@/components/PinPicker'), { ssr: false });

const PURPOSES = [
  ['sale', 'Vender', 'Recibes cartas de intención; cierras ante notario con tu agente.', '#1F4FD8'],
  ['rent', 'Alquilar a largo plazo', 'Contrato de 6 meses o más, depósito custodiado.', '#1E8E5A'],
  ['short', 'Alquilar por noches', 'Huéspedes verificados, cobro por noche e ITBIS incluido.', '#7A5AF8'],
  ['commercial', 'Comercial o zona franca', 'Locales, oficinas, naves y solares; venta o arrendamiento.', '#121A2B'],
  ['business', 'Vender mi negocio', 'Con sus ingresos y gastos. Los números completos, solo bajo confidencialidad.', '#B7791F'],
] as const;
const CAPS = [['owner', 'Soy el propietario', 'Tengo el título (o el negocio) a mi nombre.'], ['authorized_agent', 'Soy agente con autorización escrita', 'Contrato de corretaje firmado con el propietario. Requiere cuenta de agente verificada.'],
  ['attorney_in_fact', 'Represento al propietario con poder', 'Poder notarial (mandato) vigente.']] as const;
const TYPES: Record<string, string[]> = {
  home: ['Apartamento', 'Casa', 'Villa', 'Penthouse', 'Estudio', 'Solar'], commercial: ['Local', 'Oficina', 'Nave', 'Solar', 'Edificio', 'Hotel'],
  business: ['Restaurante', 'Colmado', 'Ferretería', 'Farmacia', 'Gimnasio', 'Salón', 'Lavandería', 'Otro'],
};
// Review summary line → the step that edits it.
const EDIT_STEP: Record<string, number> = { 'Propósito': 0, 'Publicas como': 0, 'Ubicación': 1, 'Título': 2, 'Fotos': 3, 'Precio': 4, 'Ingresos del año': 4, 'Flujo del dueño': 4, 'Promociones': 5 };
const STEPS = ['Propósito', 'Ubicación', 'Descripción', 'Fotos', 'Términos', 'Promociones', 'Revisión'];

const blank: Draft = { purpose: 'sale', commercialMode: 'sale', capacity: 'owner', title: '', description: '', sector: '', city: 'Santo Domingo', street: '', lat: 18.4765, lng: -69.935,
  type: '', beds: 2, baths: 2, parking: 1, area: 0, year: 2019, price: 0, currency: 'USD', terms: {}, financials: null, photos: [], promos: [], sworn: false };

export default function Publicar() {
  const { user, ready } = useSession();
  const [step, setStep] = useState(0), [d, setD] = useState<Draft>(blank), [picked, setPicked] = useState(false);
  const [t, setT] = useState<Record<string, string | number | boolean | string[]>>({ financing: ['cash', 'bank_mortgage'], earnest_pct: 10, due_diligence_days: 30, deposit_months: 2,
    min_term_months: 12, annual_increase: 'ipc', min_nights: 2, cancellation: 'moderate', cleaning_fee: 45, real_estate: 'leased', lease_years_left: 5, seller_financing: true,
    training_weeks: 4, inventory_included: true, reason_for_sale: '', power_of_attorney: '' });
  const [f, setF] = useState({ revenue: '', cogs: '', payroll: '', rent: '', other: '', owner: '', employees: '' });
  const [busy, setBusy] = useState<'' | 'publish' | 'draft'>(''), [err, setErr] = useState(''), [sent, setSent] = useState<string | null>(null), [promoKind, setPromoKind] = useState('');
  const [drafted, setDrafted] = useState(false);
  const up = (o: Partial<Draft>) => setD({ ...d, ...o });
  const [dir, setDir] = useState<'fwd' | 'back'>('fwd');
  const go = (n: number) => { setDir(n < step ? 'back' : 'fwd'); setStep(n); window.scrollTo({ top: 0, behavior: 'smooth' }); };
  const kind = draftKind(d), biz = d.purpose === 'business', homeLike = ['sale', 'rent', 'short'].includes(d.purpose);
  const types = TYPES[biz ? 'business' : d.purpose === 'commercial' ? 'commercial' : 'home'];
  const sale = kind === 'sale' || kind === 'commercial_sale', rent = kind === 'long_term_rent' || kind === 'commercial_rent', short = kind === 'short_term_rent';
  const n = (s: string) => parseFloat(s.replace(/,/g, '')) || 0;
  const fy = useMemo(() => ({ year: new Date().getFullYear() - 1, months: 12, source: 'owner_declared' as const, revenue: n(f.revenue), cogs: n(f.cogs), payroll: n(f.payroll), rent: n(f.rent),
    utilities: 0, marketing: 0, otherOpex: n(f.other), ownerComp: n(f.owner), addbacks: 0, depreciation: 0, interest: 0, incomeTax: 0 }), [f]);
  const p = pnl(fy), mult = p.sde > 0 && d.price ? d.price / p.sde : 0;
  const minPhotos = IS_DEMO ? 0 : 5;

  const terms = (): Record<string, unknown> => {
    const o: Record<string, unknown> = {};
    if (sale || biz) o.due_diligence_days = t.due_diligence_days;
    if (sale) { o.financing = t.financing; o.earnest_pct = t.earnest_pct; }
    if (rent) { o.deposit_months = t.deposit_months; o.min_term_months = t.min_term_months; o.annual_increase = t.annual_increase; }
    if (short) { o.min_nights = t.min_nights; o.cancellation = t.cancellation; o.cleaning_fee = t.cleaning_fee; }
    if (biz) Object.assign(o, { reason_for_sale: t.reason_for_sale, real_estate: t.real_estate, seller_financing: t.seller_financing, training_weeks: t.training_weeks,
      inventory_included: t.inventory_included, employees: n(f.employees), ...(t.real_estate === 'leased' ? { lease_years_left: t.lease_years_left } : {}) });
    if (d.capacity === 'attorney_in_fact') o.power_of_attorney = t.power_of_attorney;
    return o;
  };

  const valid = [
    !!d.purpose && (d.capacity !== 'attorney_in_fact' || String(t.power_of_attorney).trim().length > 3),
    d.sector.trim().length > 1 && picked,
    !!d.type && d.title.trim().length >= 5 && (biz || d.area > 0),
    d.photos.length >= minPhotos,
    d.price > 0 && (!sale || (t.financing as string[]).length > 0) && (!biz || (fy.revenue > 0 && String(t.reason_for_sale).trim().length >= 3)),
    true,
    d.sworn,
  ][step];
  const hint = ['Si actúas con poder, escribe el número del poder', 'Escribe el sector y toca el mapa para ubicarla', 'Elige el tipo, escribe un título' + (biz ? '' : ' y el área'),
    `Sube al menos ${minPhotos} fotos`, biz ? 'Escribe el precio, los ingresos del año y el motivo de la venta' : sale ? 'Escribe el precio y al menos una forma de pago' : 'Escribe el precio', '', 'Acepta la declaración jurada'][step];

  // Promotions offered for this kind of listing; the recommended one starts on (Airbnb-style), once per kind.
  const promoTypes = promoTypesFor(kind);
  if (step === 5 && promoKind !== kind) {
    setPromoKind(kind);
    up({ promos: promoTypes.filter(x => x.recommended).map(x => ({ code: x.code, pct: x.suggested })) });
  }
  const promoOf = (code: Promo['code']) => d.promos.find(x => x.code === code);
  const setPromo = (code: Promo['code'], pct: number | null) =>
    up({ promos: pct === null ? d.promos.filter(x => x.code !== code) : [...d.promos.filter(x => x.code !== code), { code, pct }] });

  const submit = async () => {
    setBusy('publish'); setErr('');
    try {
      setSent(await backend.publish({ ...d, terms: terms(), financials: biz ? fy : null }));
    } catch (e) { setErr(plain(e)); }
    setBusy('');
  };
  // Save what is there so far as a private draft; it is finished and published from the editor.
  const saveDraft = async () => {
    setBusy('draft'); setErr('');
    try {
      const id = await backend.saveDraft({ ...d, title: d.title.trim() || 'Borrador sin título', terms: terms(), financials: biz && fy.revenue > 0 ? fy : null });
      setDrafted(true); setSent(id);
    } catch (e) { setErr(plain(e)); }
    setBusy('');
  };

  if (!ready) return <p className="wrap sub">Cargando…</p>;
  if (!user) return <div className="wrap" style={{ maxWidth: 560 }}><h1 style={{ fontSize: 30 }}>Publica tu propiedad o tu negocio</h1>
    <p className="sub">Necesitas una cuenta para publicar. Verificamos quién publica antes de mostrar el anuncio.</p><Link className="btn" href="/entrar?next=/publicar">Entrar o crear cuenta</Link></div>;

  if (sent && drafted) return <div className="wrap" style={{ maxWidth: 620, display: 'grid', gap: 16, textAlign: 'center' }}>
    <span className="pop-in" style={{ justifySelf: 'center', width: 76, height: 76, borderRadius: 38, background: 'var(--blue)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><Icon name="check" size={38} color="#fff" stroke={3} /></span>
    <h1>Borrador guardado</h1>
    <p className="sub">Solo tú lo ves. Termínalo y publícalo cuando quieras desde Mi cuenta: puedes cambiar fotos, precio y textos las veces que haga falta.</p>
    <Link className="btn" href={'/cuenta/anuncio/' + sent + '/editar'}>Seguir editando</Link>
    <Link className="btn soft" href="/cuenta">Ir a Mi cuenta</Link>
  </div>;

  if (sent) return <div className="wrap" style={{ maxWidth: 620, display: 'grid', gap: 16, textAlign: 'center' }}>
    <span className="pop-in" style={{ justifySelf: 'center', width: 76, height: 76, borderRadius: 38, background: 'var(--green)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><Icon name="check" size={38} color="#fff" stroke={3} /></span>
    <h1>¡Tu anuncio ya está publicado!</h1>
    <p className="sub">Ya aparece en la búsqueda{d.promos.length ? ', con tus promociones' : ''}. Mientras tanto, Milo lo revisa en paralelo{biz ? ' y coteja tus cifras con las declaraciones IR-2 y la TSS (3 a 5 días).' : sale ? ' y pide la certificación de estado jurídico al Registro de Títulos (24 a 72 horas).' : ' y verifica tu derecho a arrendar (24 horas).'} Si algo no cuadra, lo pausamos y te decimos qué corregir.</p>
    {d.promos.length > 0 && <div className="stagger" style={{ display: 'flex', gap: 6, flexWrap: 'wrap', justifyContent: 'center' }}>{d.promos.map(x => <span key={x.code} className="pill promo">{promoLabel(x, d)}</span>)}</div>}
    <Link className="btn" href={(biz ? '/negocios/' : '/l/') + sent}>Ver mi anuncio</Link>
    <Link className="btn soft" href={'/cuenta/anuncio/' + sent}>Subir documentos y ver qué sigue</Link>
  </div>;

  return (
    <div className="wrap" style={{ maxWidth: 720, display: 'grid', gap: 16, paddingBottom: 160 }}>
      <div>
        <span className="sub small" style={{ fontWeight: 600 }}>Publicar · Paso {step + 1} de {STEPS.length} · {STEPS[step]}</span>
        <div style={{ display: 'flex', gap: 5, margin: '10px 0 12px' }} aria-hidden="true">{STEPS.map((_, i) => <span key={i} className="bar-fill" style={{ flex: 1, height: 5, borderRadius: 3, background: i <= step ? 'var(--blue)' : '#D5DBE7' }} />)}</div>
        <h1 style={{ fontSize: 28 }}>{['¿Qué quieres hacer?', '¿Dónde está?', biz ? 'Describe el negocio' : 'Describe la propiedad', 'Fotos', biz ? 'Precio y finanzas' : sale ? 'Términos de la venta' : rent ? 'Términos del alquiler' : 'Términos de la estadía', 'Atrae a tus primeros ' + (sale || biz ? 'compradores' : rent ? 'inquilinos' : 'huéspedes'), 'Revisa y publica'][step]}</h1>
      </div>

      <div key={step} className="step-in" data-dir={dir}>
      {step === 0 && <>
        <p className="sub" style={{ margin: 0 }}>El propósito define los términos, los documentos y quién verá tu anuncio. No cambia después de publicar.</p>
        {PURPOSES.map(([id, name, desc, color]) => <button key={id} role="radio" aria-checked={d.purpose === id} onClick={() => up({ purpose: id, type: '' })} className="card"
          style={{ display: 'flex', gap: 14, alignItems: 'center', padding: 14, textAlign: 'left', border: d.purpose === id ? '2px solid var(--blue)' : '1px solid var(--line)' }}>
          <span style={{ flex: 'none', width: 46, height: 46, borderRadius: 15, background: color }} /><span style={{ display: 'grid' }}><b style={{ fontSize: 17 }}>{name}</b><span className="sub">{desc}</span></span></button>)}
        {d.purpose === 'commercial' && <div className="field">Operación<div style={{ display: 'flex', gap: 8 }}>{(['sale', 'rent'] as const).map(m => <button key={m} className="chip" aria-pressed={d.commercialMode === m} onClick={() => up({ commercialMode: m })}>{m === 'sale' ? 'Venta' : 'Arrendamiento'}</button>)}</div></div>}
        <div className="field">¿En qué calidad publicas?{CAPS.map(([id, name, desc]) => <button key={id} role="radio" aria-checked={d.capacity === id} onClick={() => up({ capacity: id })} className="card"
          style={{ display: 'grid', textAlign: 'left', padding: '12px 14px', border: d.capacity === id ? '2px solid var(--blue)' : '1px solid var(--line)', fontWeight: 400 }}><b>{name}</b><span className="sub">{desc}</span></button>)}</div>
        {d.capacity === 'attorney_in_fact' && <label className="field">Número o referencia del poder notarial<input value={String(t.power_of_attorney)} onChange={e => setT({ ...t, power_of_attorney: e.target.value })} /></label>}
      </>}

      {step === 1 && <>
        <PinPicker lat={d.lat} lng={d.lng} onChange={(lat, lng) => { up({ lat, lng }); setPicked(true); }} />
        <span className="sub small">{picked ? '✓ Ubicación marcada' : 'Toca el mapa o arrastra el pin.'} Mostramos un área aproximada; la dirección exacta solo se comparte al confirmar una visita.</span>
        <label className="field">Calle y número (privado)<input value={d.street} onChange={e => up({ street: e.target.value })} placeholder="C/ Rafael Augusto Sánchez 45" /></label>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
          <label className="field">Sector<input value={d.sector} onChange={e => up({ sector: e.target.value })} placeholder="Piantini" /></label>
          <label className="field">Ciudad<input value={d.city} onChange={e => up({ city: e.target.value })} /></label>
        </div>
      </>}

      {step === 2 && <>
        <div className="field">{biz ? 'Tipo de negocio' : 'Tipo de inmueble'}<div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>{types.map(x => <button key={x} className="chip" aria-pressed={d.type === x}
          onClick={() => up({ type: x, title: d.title || x + (d.sector ? ' en ' + d.sector : '') })}>{x}</button>)}</div></div>
        {homeLike && d.type !== 'Solar' && <div className="card" style={{ padding: '4px 16px' }}>{(['beds', 'baths', 'parking'] as const).map(k => <div className="row" key={k}>
          <span>{{ beds: 'Habitaciones', baths: 'Baños', parking: 'Parqueos' }[k]}</span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button className="chip" aria-label="Menos" onClick={() => up({ [k]: Math.max(0, d[k] - (k === 'baths' ? 0.5 : 1)) } as Partial<Draft>)}>−</button><b style={{ minWidth: 28, textAlign: 'center' }}>{d[k]}</b>
            <button className="chip" aria-label="Más" onClick={() => up({ [k]: d[k] + (k === 'baths' ? 0.5 : 1) } as Partial<Draft>)}>+</button></span></div>)}</div>}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
          <label className="field">{biz ? 'Área del local (m², opcional)' : 'Área (m²)'}<input inputMode="decimal" value={d.area || ''} onChange={e => up({ area: n(e.target.value) })} /></label>
          <label className="field">{biz ? 'Año de fundación' : 'Año de construcción'}<input inputMode="numeric" value={d.year || ''} onChange={e => up({ year: n(e.target.value) })} /></label>
        </div>
        {biz && <label className="field">Empleados<input inputMode="numeric" value={f.employees} onChange={e => setF({ ...f, employees: e.target.value })} /></label>}
        <label className="field">Título del anuncio<input value={d.title} onChange={e => up({ title: e.target.value })} maxLength={140} /></label>
        <label className="field">Descripción<textarea value={d.description} onChange={e => up({ description: e.target.value })} placeholder={biz ? 'Qué vende, a quién, horarios, equipos y por qué funciona.' : 'Lo que el comprador debe saber: vista, estado, condominio, servicios.'} /></label>
      </>}

      {step === 3 && <>
        <label className="card" style={{ display: 'grid', justifyItems: 'center', gap: 6, padding: 26, border: '2px dashed #C9D2E6', textAlign: 'center', cursor: 'pointer' }}>
          <Icon name="plus" size={28} color="var(--blue)" /><b>Agregar fotos</b><span className="sub">Fachada, sala, cocina, habitaciones, baños y vista. Mínimo 5, en horizontal.</span>
          <input type="file" accept="image/*" multiple style={{ display: 'none' }} onChange={e => { up({ photos: [...d.photos, ...Array.from(e.target.files || [])].slice(0, 30) }); e.target.value = ''; }} />
        </label>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(110px, 1fr))', gap: 8 }}>{d.photos.map((ph, i) =>
          <div key={i} className="ph" style={{ height: 90, borderRadius: 14 }}><img src={URL.createObjectURL(ph)} alt={'Foto ' + (i + 1)} />
            <button className="heart gl" aria-label="Quitar foto" style={{ width: 30, height: 30, top: 6, right: 6 }} onClick={() => up({ photos: d.photos.filter((_, j) => j !== i) })}><Icon name="close" size={14} /></button>
            {i === 0 && <span className="pill" style={{ position: 'absolute', left: 6, bottom: 6, background: 'var(--blue)', color: '#fff' }}>Portada</span>}</div>)}</div>
        <span className="sub small">{d.photos.length} fotos{IS_DEMO ? ' · en modo demostración las fotos no salen de este navegador' : ''}.</span>
      </>}

      {step === 4 && <>
        <div className="field">{biz ? 'Precio pedido por el negocio' : sale ? 'Precio de venta' : rent ? 'Renta mensual' : 'Tarifa por noche'}
          <div style={{ display: 'flex', gap: 8 }}>
            <select value={d.currency} onChange={e => up({ currency: e.target.value as Draft['currency'] })} style={{ width: 96, flex: 'none' }} aria-label="Moneda"><option value="USD">US$</option><option value="DOP">RD$</option></select>
            <input inputMode="decimal" value={d.price || ''} onChange={e => up({ price: n(e.target.value) })} placeholder={biz ? '450,000' : sale ? '245,000' : rent ? '1,200' : '120'} />
          </div></div>

        {sale && <>
          <div className="field">Formas de pago que aceptas<div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>{([['cash', 'Contado'], ['bank_mortgage', 'Hipoteca bancaria'], ['private_loan', 'Préstamo privado']] as const).map(([k, nm]) => {
            const a = t.financing as string[], on = a.includes(k); return <button key={k} className="chip" aria-pressed={on} onClick={() => setT({ ...t, financing: on ? a.filter(x => x !== k) : [...a, k] })}>{nm}</button>; })}</div></div>
          <Pick label="Arras al firmar la promesa (en custodia)" k="earnest_pct" opts={[[5, '5%'], [10, '10%'], [20, '20%']]} />
        </>}
        {(sale || biz) && <Pick label="Plazo de debida diligencia" k="due_diligence_days" opts={[[15, '15 días'], [30, '30 días'], [45, '45 días']]} />}
        {rent && <>
          <Pick label="Depósito en garantía" k="deposit_months" opts={[[1, '1 mes'], [2, '2 meses'], [3, '3 meses']]} />
          <Pick label="Plazo mínimo" k="min_term_months" opts={[[6, '6 meses'], [12, '12 meses'], [24, '24 meses']]} />
          <Pick label="Aumento anual" k="annual_increase" opts={[['ipc', 'Según IPC'], ['fixed_5', 'Fijo 5%'], ['none', 'Sin aumento']]} />
        </>}
        {short && <>
          <Pick label="Estadía mínima" k="min_nights" opts={[[1, '1 noche'], [2, '2 noches'], [3, '3 noches']]} />
          <Pick label="Cancelación" k="cancellation" opts={[['flexible', 'Flexible'], ['moderate', 'Moderada'], ['strict', 'Estricta']]} />
          <label className="field">Tarifa de limpieza (US$)<input inputMode="decimal" value={String(t.cleaning_fee)} onChange={e => setT({ ...t, cleaning_fee: n(e.target.value) })} /></label>
        </>}
        {biz && <>
          <div className="card" style={{ padding: 16, display: 'grid', gap: 10 }}>
            <span style={{ display: 'grid' }}><b>Estado de resultados · año fiscal {fy.year}</b><span className="sub">Cifras anuales, iguales a tu declaración IR-2. Los compradores ven solo el resumen hasta firmar el acuerdo de confidencialidad.</span></span>
            {([['revenue', 'Ingresos (ventas netas)'], ['cogs', 'Costo de ventas'], ['payroll', 'Nómina (sin el dueño)'], ['rent', 'Alquiler del local'], ['other', 'Otros gastos operativos'], ['owner', 'Salario del dueño']] as const).map(([k, nm]) =>
              <label key={k} className="field" style={{ gridTemplateColumns: 'minmax(0,1fr) 140px', alignItems: 'center', fontWeight: 500 }}>{nm}<input inputMode="decimal" value={f[k]} onChange={e => setF({ ...f, [k]: e.target.value })} style={{ textAlign: 'right', minHeight: 42 }} /></label>)}
          </div>
          <div className="card" style={{ padding: '4px 16px', background: 'var(--ink)', color: '#fff' }}>{[['Utilidad bruta', money(p.grossProfit)], ['EBITDA', money(p.ebitda)], ['Flujo del dueño (SDE)', money(p.sde)], ['Múltiplo pedido (típico 2 a 3)', mult ? mult.toFixed(2) + '×' : '—']].map(r =>
            <div key={r[0]} className="row" style={{ borderColor: 'rgba(255,255,255,.12)' }}><span>{r[0]}</span><b className="num">{r[1]}</b></div>)}</div>
          <Pick label="El local" k="real_estate" opts={[['owned', 'Propio'], ['leased', 'Alquilado'], ['none', 'Sin local']]} />
          {t.real_estate === 'leased' && <label className="field">Años que le quedan al contrato<input inputMode="decimal" value={String(t.lease_years_left)} onChange={e => setT({ ...t, lease_years_left: n(e.target.value) })} /></label>}
          <Pick label="Entrenamiento al comprador" k="training_weeks" opts={[[2, '2 semanas'], [4, '4 semanas'], [8, '8 semanas']]} />
          <Pick label="Financiamiento del vendedor" k="seller_financing" opts={[[true, 'Sí'], [false, 'No']]} />
          <Pick label="Inventario incluido en el precio" k="inventory_included" opts={[[true, 'Sí'], [false, 'No, aparte al costo']]} />
          <label className="field">Motivo de la venta<input value={String(t.reason_for_sale)} onChange={e => setT({ ...t, reason_for_sale: e.target.value })} placeholder="Me retiro, me mudo, otro proyecto…" /></label>
        </>}
        <div className="card" style={{ padding: '6px 16px' }}>
          <div className="row"><b>Lo que recibes</b></div>
          {(biz ? [['Precio', money(d.price, d.currency)], ['Honorarios de intermediación (5%)', '− ' + money(d.price * 0.05, d.currency)], ['Recibes al cierre (antes de impuestos)', money(d.price * 0.95, d.currency)]]
            : sale ? [['Precio de venta', money(d.price, d.currency)], ['Tus honorarios de corretaje (2.5%)', '− ' + money(d.price * 0.025, d.currency)], ['Recibes al cierre (antes de impuestos)', money(d.price * 0.975, d.currency)]]
              : rent ? [['Renta mensual', money(d.price, d.currency)], ['Honorarios (un mes, al firmar)', '− ' + money(d.price, d.currency)]]
                : [['Tarifa por noche', money(d.price, d.currency)], ['Comisión de servicio Milo (3%)', '− ' + money(d.price * 0.03, d.currency)]]).map(r =>
            <div key={r[0]} className="row"><span className="sub" style={{ fontSize: 15 }}>{r[0]}</span><b className="num">{r[1]}</b></div>)}
        </div>
      </>}

      {step === 5 && <>
        <p className="sub" style={{ margin: 0 }}>{short ? 'Como en las grandes plataformas de estadías: un descuento al empezar te trae las primeras reservas y reseñas.' : 'Un incentivo al lanzar hace que tu anuncio destaque en la búsqueda con una etiqueta de oferta.'} Puedes cambiarlas o quitarlas cuando quieras desde Mi cuenta.</p>
        {promoTypes.map(pt => { const on = promoOf(pt.code); return (
          <div key={pt.code} className={'card promocard' + (on ? ' on' : '')} style={{ padding: 16, display: 'grid', gap: 10 }}>
            <label style={{ display: 'flex', gap: 12, alignItems: 'flex-start', cursor: 'pointer' }}>
              <input type="checkbox" checked={!!on} onChange={e => setPromo(pt.code, e.target.checked ? pt.suggested : null)} style={{ width: 22, height: 22, flex: 'none', margin: 0 }} />
              <span style={{ display: 'grid', gap: 2 }}><b>{pt.name}{pt.recommended && <span className="pill green" style={{ marginLeft: 8 }}>Recomendada</span>}</b><span className="sub small">{pt.summary}</span></span>
            </label>
            {on && <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, paddingLeft: 34 }}>{pt.options.map(o =>
              <button key={o} className="chip" aria-pressed={on.pct === o} onClick={() => setPromo(pt.code, o)}>{pt.code === 'first_month' && o === 100 ? 'Gratis' : o + '%'}</button>)}
              <span className="sub small" style={{ alignSelf: 'center' }}>· {promoLabel(on, d)}{pt.code === 'launch_price' && d.price ? ` → ${money(Math.round(d.price * (1 - on.pct / 100)), d.currency)}` : ''}</span></div>}
          </div>); })}
        {!d.promos.length && <span className="sub small">Sin promociones: tu anuncio se publica igual, con el precio completo.</span>}
      </>}

      {step === 6 && <>
        <div className="card" style={{ padding: '6px 16px' }}>{[['Propósito', PURPOSES.find(x => x[0] === d.purpose)![1]], ['Publicas como', CAPS.find(c => c[0] === d.capacity)![1]], ['Título', d.title], ['Ubicación', [d.sector, d.city].join(', ')],
          ['Precio', money(d.price, d.currency)], ['Fotos', String(d.photos.length)], ['Promociones', d.promos.length ? d.promos.map(x => promoLabel(x, d)).join(' · ') : 'Ninguna'], ...(biz ? [['Ingresos del año', money(fy.revenue)], ['Flujo del dueño', money(p.sde)]] : [])].map(r =>
          <div key={r[0]} className="row"><span className="sub" style={{ fontSize: 14 }}>{r[0]}</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0 }}><b style={{ textAlign: 'right' }}>{r[1]}</b>
              <button className="linkbtn" onClick={() => go(EDIT_STEP[r[0]] ?? 0)} aria-label={'Editar ' + r[0].toLowerCase()}>Editar</button></span></div>)}</div>
        <p className="sub small" style={{ margin: 0 }}>¿Algo no está bien? Toca <b>Editar</b> en cualquier línea. Después de publicar también puedes cambiarlo todo desde Mi cuenta.</p>
        <label className="card" style={{ display: 'flex', gap: 12, padding: 14, alignItems: 'flex-start', fontSize: 14 }}>
          <input type="checkbox" checked={d.sworn} onChange={e => up({ sworn: e.target.checked })} style={{ width: 22, height: 22, flex: 'none', margin: 0 }} />
          <span><b>Declaración jurada.</b> Declaro de buena fe que {d.capacity === 'owner' ? (biz ? 'soy dueño del negocio o de sus acciones' : 'soy el titular del inmueble (justo título)') : d.capacity === 'authorized_agent' ? 'el propietario me autorizó por escrito' : 'actúo con poder vigente del propietario'}, que la información es veraz y que {biz ? 'informaré cualquier deuda, demanda laboral o reclamo fiscal.' : sale ? 'informaré cualquier carga, gravamen o litis sobre el inmueble.' : 'tengo derecho a arrendarlo.'}</span>
        </label>
        <div className="notice"><Icon name="lock" size={18} /> Se publica en cuanto lo envías. Después te pediremos los documentos ({biz ? 'estados financieros de 3 años, IR-2, RNC, contrato del local' : sale ? 'certificado de título, cédula, IPI' : 'cédula y justo título o mandato'}). Solo el equipo de Milo los ve.</div>
        {err && <p className="err" role="alert">{err}</p>}
      </>}

      </div>

      <div className="gl wizbar" style={{ position: 'fixed', left: 12, right: 12, zIndex: 56, display: 'flex', gap: 10, alignItems: 'center', padding: 10, borderRadius: 28, maxWidth: 720, margin: '0 auto' }}>
        {step > 0 && <button className="btn soft" onClick={() => go(step - 1)}>Atrás</button>}
        <span className={'small ' + (err && step !== 6 ? 'err' : 'sub')} style={{ flex: 1, margin: 0 }} role={err ? 'alert' : undefined}>{err && step !== 6 ? err : valid ? '' : hint}</span>
        {step > 0 && <button className="btn ghost wiz-draft" disabled={!!busy} onClick={saveDraft}>{busy === 'draft' ? 'Guardando…' : 'Guardar borrador'}</button>}
        {step < STEPS.length - 1 ? <button className="btn" disabled={!valid} onClick={() => go(step + 1)}>Continuar</button>
          : <button className="btn" disabled={!valid || !!busy} onClick={submit}>{busy === 'publish' ? 'Publicando…' : 'Publicar ahora'}</button>}
      </div>
    </div>
  );

  function Pick({ label, k, opts }: { label: string; k: string; opts: [string | number | boolean, string][] }) {
    return <div className="field">{label}<div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>{opts.map(([v, nm]) =>
      <button key={String(v)} className="chip" aria-pressed={t[k] === v} onClick={() => setT({ ...t, [k]: v })}>{nm}</button>)}</div></div>;
  }
}
