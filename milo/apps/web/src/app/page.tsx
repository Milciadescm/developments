'use client';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import ListingCard from '@/components/ListingCard';
import Icon from '@/components/Icon';
import Photo from '@/components/Photo';
import { backend, IS_DEMO } from '@/lib/data';
import { MODE_LABEL, money, short, unit } from '@/lib/format';
import type { Listing, Mode, Teaser } from '@/lib/types';

const MapView = dynamic(() => import('@/components/MapView'), { ssr: false });
const MODES: Mode[] = ['buy', 'rent', 'short', 'select', 'business'];
const SEG = { free_zone: 'Zona franca', commercial: 'Comercial', hospitality: 'Hotelería' } as const;

export default function Page() { return <Suspense><Search /></Suspense>; }

function Search() {
  const params = useSearchParams(), router = useRouter();
  const mode = (MODES.includes(params.get('m') as Mode) ? params.get('m') : 'buy') as Mode;
  const [q, setQ] = useState(''), [items, setItems] = useState<Listing[] | null>(null), [err, setErr] = useState('');
  const [teasers, setTeasers] = useState<Record<string, Teaser | null>>({});
  const [view, setView] = useState<'map' | 'list'>('list'), [hover, setHover] = useState<string | null>(null);
  const [sort, setSort] = useState(0), [flt, setFlt] = useState({ cf: false, sf: false, own: false, seg: '' });

  useEffect(() => {
    let off = false; setItems(null); setErr('');
    backend.search(mode, q.trim()).then(async r => {
      if (off) return; setItems(r);
      if (mode === 'business') {
        const t = await Promise.all(r.map(l => backend.teaser(l.id).catch(() => null)));
        if (!off) setTeasers(Object.fromEntries(r.map((l, i) => [l.id, t[i]])));
      }
    }).catch(e => !off && setErr(String(e.message || e)));
    return () => { off = true; };
  }, [mode, q]);

  const shown = useMemo(() => {
    let r = items || [];
    if (mode === 'business') {
      r = r.filter(l => (!flt.cf || (teasers[l.id]?.cashFlow ?? 0) >= 100000) && (!flt.sf || Number(l.attributes.seller_financing_pct || 0) > 0)
        && (!flt.own || l.attributes.real_estate === 'owned'));
      r = [...r].sort((a, b) => sort === 0 ? (teasers[a.id]?.priceToCashFlow ?? 99) - (teasers[b.id]?.priceToCashFlow ?? 99)
        : sort === 1 ? (teasers[b.id]?.cashFlow ?? 0) - (teasers[a.id]?.cashFlow ?? 0) : a.price - b.price);
    } else if (mode === 'select' && flt.seg) r = r.filter(l => l.select === flt.seg);
    else if (sort === 2) r = [...r].sort((a, b) => a.price - b.price);
    return r;
  }, [items, mode, flt, sort, teasers]);
  // "Buscar en esta zona": the list keeps only what is inside the map's view; the pins stay.
  const [area, setArea] = useState<[number, number, number, number] | null>(null);
  // Phone layout (like Zillow / Airbnb): the map fills the screen and the results live in a sheet that slides up.
  const [mob, setMob] = useState(false), [sheet, setSheet] = useState<'peek' | 'half' | 'full'>('half');
  const splitRef = useRef<HTMLDivElement>(null), drag = useRef<number | null>(null);
  useEffect(() => {
    const mq = matchMedia('(max-width: 899px)'), on = () => setMob(mq.matches); on();
    mq.addEventListener('change', on); return () => mq.removeEventListener('change', on);
  }, []);
  useEffect(() => {
    if (!mob) return;
    const fit = () => { const el = splitRef.current; if (el) el.style.setProperty('--mh', Math.max(380, innerHeight - el.getBoundingClientRect().top - 78) + 'px'); };
    fit(); addEventListener('resize', fit); return () => removeEventListener('resize', fit);
  }, [mob, mode]);
  const step = (dir: 1 | -1) => setSheet(s => dir < 0 ? (s === 'peek' ? 'half' : 'full') : (s === 'full' ? 'half' : 'peek'));
  useEffect(() => setArea(null), [mode, q]);
  const listed = useMemo(() => !area ? shown : shown.filter(l => l.lng != null && l.lat != null
    && l.lng >= area[0] && l.lng <= area[2] && l.lat >= area[1] && l.lat <= area[3]), [shown, area]);

  const setMode = (m: Mode) => router.replace(m === 'buy' ? '/' : '/?m=' + m, { scroll: false });
  const lux = mode === 'select';

  return (
    <div className={lux ? 'lux' : ''}>
      <div className="search-top" style={lux ? { background: 'transparent', borderColor: '#262D42' } : undefined}>
        <div className="seg gl" role="tablist" aria-label="Qué buscas" style={{ justifySelf: 'start', maxWidth: '100%' }}>
          {MODES.map(m => <button key={m} role="tab" className={m === 'select' ? 'lx' : ''} aria-selected={mode === m} onClick={e => { setMode(m); e.currentTarget.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' }); }} style={lux && mode !== m ? { color: 'var(--ink)' } : undefined}>{MODE_LABEL[m]}</button>)}
        </div>
        <label className="searchbox gl" style={{ color: 'var(--ink)' }}>
          <Icon name="search" />
          <input value={q} onChange={e => setQ(e.target.value)} placeholder={mode === 'business' ? 'Restaurante, ferretería, Santiago…' : 'Sector, ciudad o "apto con piscina"'} aria-label="Buscar" />
        </label>
      </div>

      {lux && <div className="wrap" style={{ paddingTop: 8 }}>
        <span className="small" style={{ letterSpacing: 2, color: 'var(--gold)', fontWeight: 600 }}>MILO SELECT</span>
        <h1 className="serif" style={{ fontSize: 34, margin: '6px 0 8px', maxWidth: 760 }}>Activos comerciales y zonas francas, inspeccionados uno a uno</h1>
        <p style={{ margin: 0, color: '#B9C0D0', maxWidth: 680 }}>Cada activo pasa por inspección presencial y debida diligencia antes de entrar. Expediente completo bajo acuerdo de confidencialidad (NDA).</p>
      </div>}

      <div className="wrap" style={{ paddingTop: 0, paddingBottom: 0, display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
        {mode === 'business' && <>
          {([['cf', 'Flujo de US$100k o más'], ['sf', 'Financia el vendedor'], ['own', 'Con local propio']] as const).map(([k, n]) =>
            <button key={k} className="chip" aria-pressed={flt[k]} onClick={() => setFlt({ ...flt, [k]: !flt[k] })}>{n}</button>)}
        </>}
        {lux && <>{([['', 'Todo'], ['free_zone', 'Zona franca'], ['commercial', 'Comercial'], ['hospitality', 'Hotelería']] as const).map(([k, n]) =>
          <button key={k} className="chip" aria-pressed={flt.seg === k} onClick={() => setFlt({ ...flt, seg: k })} style={flt.seg === k ? { background: 'var(--gold)', borderColor: 'var(--gold)', color: 'var(--night)' } : { background: 'transparent', color: '#F4F1EA', borderColor: '#3A4260' }}>{n}</button>)}</>}
        {!lux && <label className="sub" style={{ display: 'flex', alignItems: 'center', gap: 8, marginLeft: 'auto' }}>Ordenar
          <select value={sort} onChange={e => setSort(+e.target.value)} style={{ minHeight: 38, padding: '0 10px', border: '1px solid #D5DBE7', borderRadius: 12, background: '#fff' }}>
            {mode === 'business' ? <><option value={0}>Menor múltiplo</option><option value={1}>Mayor flujo del dueño</option><option value={2}>Menor precio</option></>
              : <><option value={0}>Más recientes</option><option value={2}>Menor precio</option></>}
          </select></label>}
      </div>

      <div className={'split' + (mob && !lux ? ' mob' : '')} ref={splitRef}>
        <div className={'list' + (mob && !lux ? ' msheet s-' + sheet : '')} style={{ display: mob || view === 'list' || lux ? 'block' : 'none' }}
          onClick={mob && !lux && sheet === 'peek' ? () => setSheet('half') : undefined}>
          {mob && !lux && <div className="grab-h" role="button" tabIndex={0} aria-label={sheet === 'full' ? 'Bajar la lista' : 'Subir la lista'}
            onPointerDown={e => { drag.current = e.clientY; (e.target as HTMLElement).setPointerCapture?.(e.pointerId); }}
            onPointerUp={e => { const y0 = drag.current; drag.current = null; if (y0 == null) return; const dy = e.clientY - y0; if (Math.abs(dy) < 8) step(sheet === 'full' ? 1 : -1); else step(dy < 0 ? -1 : 1); }}
            onKeyDown={e => { if (e.key === 'ArrowUp') step(-1); if (e.key === 'ArrowDown') step(1); if (e.key === 'Enter' || e.key === ' ') step(sheet === 'full' ? 1 : -1); }}><i /></div>}
          <div className={mob && !lux ? 'msheet-body' : undefined}>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: 10, margin: '14px 0' }}>
            <h1 style={{ fontSize: 24 }}>{items ? listed.length + (mode === 'business' ? (listed.length === 1 ? ' negocio en venta' : ' negocios en venta') : listed.length === 1 ? ' resultado' : ' resultados') : 'Buscando…'}</h1>
            {area && <button className="chip on" onClick={() => setArea(null)} style={{ minHeight: 30, fontSize: 13 }}>En esta zona del mapa ✕</button>}
            {IS_DEMO && <span className="sub small" style={lux ? { color: '#9AA3B8' } : undefined}>{listed.some(l => !l.demo) ? 'Incluye ejemplos ilustrativos' : 'Ejemplos ilustrativos'}</span>}
          </div>
          {err && <p className="err">No pudimos cargar los anuncios. {err}</p>}
          {items && !listed.length && <p className="sub" style={{ padding: '30px 0' }}>Nada coincide todavía. Prueba otro sector o quita un filtro.</p>}
          {!items && <div className="grid" aria-hidden="true">{[0, 1, 2, 3].map(i => <div key={i} className="lcard skel"><div className="sk" style={{ height: 180 }} /><div className="body"><div className="sk" style={{ height: 22, width: '55%' }} /><div className="sk" style={{ height: 14, width: '75%' }} /><div className="sk" style={{ height: 14, width: '40%' }} /></div></div>)}</div>}
          {lux ? <div key={mode} className="grid swap">{listed.map(l => <SelectCard key={l.id} l={l} />)}</div>
            : <div key={mode} className="grid swap">{listed.map(l => <ListingCard key={l.id} l={l} teaser={teasers[l.id]} onHover={setHover} />)}</div>}
          {IS_DEMO && <p className="sub small" style={{ margin: '18px 0', color: lux ? '#9AA3B8' : undefined }}>Demo para inversionistas: precios basados en anuncios públicos de dic. 2026. Fotos, metrajes no publicados y negocios son ilustrativos.</p>}
          </div>
        </div>
        {!lux && <div className="mapbox" style={{ display: mob || view === 'map' ? 'block' : 'none' }}>
          <MapView items={shown} selected={hover} fitKey={mode + '|' + q} onArea={setArea} onOpen={id => router.push((mode === 'business' ? '/negocios/' : '/l/') + id)} />
        </div>}
      </div>
      {!lux && (mob
        ? sheet !== 'peek' && <button className="viewtoggle gl" onClick={() => setSheet(sheet === 'full' ? 'peek' : 'full')}>
            <span style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}><Icon name={sheet === 'full' ? 'map' : 'list'} size={18} />{sheet === 'full' ? 'Mapa' : 'Lista'}</span></button>
        : <button className="viewtoggle gl" onClick={() => setView(view === 'map' ? 'list' : 'map')}>
            <span style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}><Icon name={view === 'map' ? 'list' : 'map'} size={18} />{view === 'map' ? 'Ver lista' : 'Ver mapa'}</span></button>)}
    </div>
  );
}

function SelectCard({ l }: { l: Listing }) {
  return (
    <Link href={'/l/' + l.id} className="lxc" style={{ display: 'block' }}>
      <Photo seed={l.id} src={l.photos[0]} height={190} label={l.title} mood="dusk">
        <span className="tag pill" style={{ background: 'rgba(14,19,32,.7)', color: '#E9D7A8', border: '1px solid rgba(200,168,103,.5)' }}>{l.select ? SEG[l.select] : 'Select'} · {l.kind === 'commercial_sale' ? 'Venta' : 'Alquiler'}</span>
      </Photo>
      <div style={{ padding: '14px 16px 16px', display: 'grid', gap: 10 }}>
        <div><div className="serif" style={{ fontSize: 21, lineHeight: 1.2 }}>{l.title}</div><div className="small" style={{ color: '#9AA3B8' }}>{l.sector}, {l.city}</div></div>
        <div className="m3">{[['Área', l.area ? l.area.toLocaleString('en-US') + ' m²' : '—'], [l.kind === 'commercial_sale' ? 'Precio' : 'Renta', short(l.price) + unit(l.period)],
          ['Por m²', l.area && l.period === 'total' ? money(l.price / l.area) : l.area && l.period === 'month' ? money(l.price / l.area) + '/mes' : '—']].map(m =>
          <span key={m[0]} style={{ padding: '8px 10px', borderRadius: 12, background: '#1E2436', color: '#9AA3B8' }}>{m[0]}<b style={{ color: '#F4F1EA', fontSize: 15 }}>{m[1]}</b></span>)}</div>
        <div className="small" style={{ color: '#D7CCB0' }}>{l.description}</div>
      </div>
    </Link>
  );
}
