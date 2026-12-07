'use client';
// Owner's editor, open in every state: draft, live, in review, paused by the owner or by Milo.
// Sections as on Airbnb's listing editor; a save bar slides up as soon as something changes, and on
// desktop a live preview shows the card buyers will see.
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useParams, useRouter } from 'next/navigation';
import { useCallback, useEffect, useMemo, useState } from 'react';
import Icon from '@/components/Icon';
import ListingCard from '@/components/ListingCard';
import Photo from '@/components/Photo';
import { backend, plain } from '@/lib/data';
import { isLand, perM2, TAREA_M2 } from '@/lib/format';
import { useSession } from '@/lib/session';
import { toast } from '@/lib/toast';
import type { Currency, ListingPatch, MyListing } from '@/lib/types';

const PinPicker = dynamic(() => import('@/components/PinPicker'), { ssr: false });

type Form = { title: string; description: string; price: string; currency: Currency; type: string; beds: string; baths: string; area: string; parking: string;
  sector: string; city: string; lat: number; lng: number; highlights: string; photos: string[] };

const toForm = (l: MyListing): Form => ({
  title: l.title, description: l.description, price: String(l.price || ''), currency: l.currency, type: String(l.attributes.type || ''),
  beds: l.beds == null ? '' : String(l.beds), baths: l.baths == null ? '' : String(l.baths), area: l.area == null ? '' : String(l.area),
  parking: l.parking == null ? '' : String(l.parking), sector: l.sector, city: l.city, lat: l.lat ?? 18.4765, lng: l.lng ?? -69.935,
  highlights: (l.highlights || []).join('\n'), photos: l.photos,
});
const num = (s: string) => (s.trim() === '' ? null : Number(s.replace(/,/g, '')));
const SECTIONS = [['fotos', 'Fotos'], ['texto', 'Título y descripción'], ['precio', 'Precio'], ['destacado', 'Lo más destacado'], ['detalles', 'Detalles'], ['ubicacion', 'Ubicación']] as const;

export default function Editar() {
  const { id } = useParams<{ id: string }>(), router = useRouter();
  const { user, ready } = useSession();
  const [l, setL] = useState<MyListing | null | undefined>(undefined), [f, setF] = useState<Form | null>(null), [files, setFiles] = useState<{ file: File; url: string }[]>([]);
  const [busy, setBusy] = useState(''), [err, setErr] = useState(''), [sworn, setSworn] = useState(false);
  const load = useCallback(() => backend.myListing(id).then(x => { setL(x); if (x) setF(toForm(x)); }).catch(e => { setErr(plain(e)); setL(null); }), [id]);
  useEffect(() => { if (user) load(); }, [user, load]);
  useEffect(() => () => files.forEach(x => URL.revokeObjectURL(x.url)), [files]);

  const patch = useMemo((): ListingPatch => {
    if (!l || !f) return {};
    const p: ListingPatch = {}, same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
    const hl = f.highlights.split('\n').map(x => x.trim()).filter(Boolean).slice(0, 8);
    const want: ListingPatch = { title: f.title.trim(), description: f.description.trim(), price: num(f.price) ?? 0, currency: f.currency, beds: num(f.beds), baths: num(f.baths),
      area: num(f.area), parking: num(f.parking), sector: f.sector.trim(), city: f.city.trim(), lat: f.lat, lng: f.lng, highlights: hl, photos: f.photos };
    for (const k of Object.keys(want) as (keyof ListingPatch)[]) {
      const cur = k === 'highlights' ? (l.highlights || []) : (l as unknown as Record<string, unknown>)[k];
      if (!same(want[k], cur)) (p as Record<string, unknown>)[k] = want[k];
    }
    if (f.type.trim() !== String(l.attributes.type || '')) p.type = f.type.trim();
    return p;
  }, [l, f]);
  const dirty = Object.keys(patch).length > 0 || files.length > 0;
  const invalid = !f ? '' : f.title.trim().length < 5 ? 'El título necesita al menos 5 letras.' : !(num(f.price)! > 0) ? 'Escribe el precio.' : f.sector.trim().length < 2 ? 'Escribe el sector.' : '';

  if (!ready || (user && l === undefined)) return <p className="wrap sub">Cargando…</p>;
  if (!user) return <div className="wrap"><Link className="btn" href={'/entrar?next=/cuenta/anuncio/' + id + '/editar'}>Entrar para editar tu anuncio</Link></div>;
  if (!l || !f) return <div className="wrap"><p className="sub">{err || 'No encontramos este anuncio entre los tuyos.'}</p><Link href="/cuenta">Volver a Mi cuenta</Link></div>;

  const up = (o: Partial<Form>) => setF({ ...f, ...o });
  const homeish = ['sale', 'long_term_rent', 'short_term_rent'].includes(l.kind);
  const draft = l.review === 'draft', fixing = l.review === 'changes_requested';
  const allPhotos = [...f.photos.map(src => ({ src, file: null as File | null })), ...files.map(x => ({ src: x.url, file: x.file }))];
  const move = (i: number, d: number) => {
    const j = i + d; if (j < 0 || j >= allPhotos.length) return;
    // kept photos and new ones are ordered separately: move within the kept list, or within the new list
    if (i < f.photos.length && j < f.photos.length) { const p = [...f.photos]; [p[i], p[j]] = [p[j], p[i]]; up({ photos: p }); }
    else if (i >= f.photos.length && j >= f.photos.length) { const a = [...files], x = i - f.photos.length, y = j - f.photos.length; [a[x], a[y]] = [a[y], a[x]]; setFiles(a); }
  };
  const remove = (i: number) => i < f.photos.length ? up({ photos: f.photos.filter((_, k) => k !== i) }) : setFiles(files.filter((_, k) => k !== i - f.photos.length));
  const cover = (i: number) => { if (i < f.photos.length && i > 0) { const p = [...f.photos]; const [x] = p.splice(i, 1); up({ photos: [x, ...p] }); } };

  const save = async (quiet = false) => {
    if (invalid) { setErr(invalid); return false; }
    setBusy('save'); setErr('');
    try {
      await backend.updateListing(l.id, patch, files.map(x => x.file));
      setFiles([]); await load();
      if (!quiet) toast(l.review === 'approved' && ['title', 'description', 'price', 'currency', 'sector', 'lat', 'lng'].some(k => k in patch)
        ? 'Guardado. Sigue publicado; Milo revisa los cambios.' : 'Cambios guardados');
      setBusy(''); return true;
    } catch (e) { setErr(plain(e)); setBusy(''); return false; }
  };
  const publish = async () => {
    if (dirty && !(await save(true))) return;
    setBusy('publish'); setErr('');
    try { await backend.submitDraft(l.id); toast(draft ? '¡Publicado! Ya sale en la búsqueda' : 'Enviado a revisión'); router.push('/cuenta/anuncio/' + l.id); }
    catch (e) { setErr(plain(e)); setBusy(''); }
  };
  const preview = { ...l, title: f.title || l.title, price: num(f.price) || 0, currency: f.currency, sector: f.sector, city: f.city, beds: num(f.beds), baths: num(f.baths), area: num(f.area),
    photos: allPhotos.map(p => p.src), attributes: { ...l.attributes, type: f.type } };

  return (
    <div className="wrap editor">
      <div className="ed-head">
        <Link href={'/cuenta/anuncio/' + l.id} className="sub small" style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}><Icon name="back" size={16} /> Tu anuncio</Link>
        <h1 style={{ fontSize: 28 }}>{draft ? 'Termina tu anuncio' : 'Editar anuncio'}</h1>
        <p className="sub" style={{ margin: 0 }}>{draft ? 'Es un borrador: solo tú lo ves. Cuando esté listo, publícalo abajo.'
          : fixing ? 'Corrige lo que Milo pidió y envíalo de nuevo a revisión.'
          : 'Puedes cambiarlo todo. Si cambias el título, la descripción, el precio o la ubicación, sigue publicado y Milo revisa los cambios en paralelo.'}</p>
        <nav className="ed-nav" aria-label="Secciones">{SECTIONS.map(([k, n]) => <a key={k} href={'#' + k} className="chip">{n}</a>)}</nav>
      </div>

      <div className="ed-main">
        <section id="fotos" className="card ed-sec">
          <div className="row" style={{ border: 0, padding: 0 }}><b className="ed-h">Fotos</b><span className="sub small">{allPhotos.length} {allPhotos.length === 1 ? 'foto' : 'fotos'} · la primera es la portada</span></div>
          <div className="ed-photos">
            {allPhotos.map((p, i) => (
              <div key={p.src} className="ed-ph">
                <Photo seed={l.id + i} src={p.src} height="100%" label={l.title} />
                {i === 0 && <span className="pill" style={{ position: 'absolute', left: 8, top: 8 }}>Portada</span>}
                {p.file && <span className="pill amber" style={{ position: 'absolute', left: 8, bottom: 8 }}>Nueva</span>}
                <span className="ed-ph-tools">
                  {i > 0 && i < f.photos.length && <button className="gl" onClick={() => cover(i)} aria-label="Usar como portada" title="Usar como portada"><Icon name="arrowup" size={16} /></button>}
                  <button className="gl" onClick={() => move(i, -1)} aria-label="Mover a la izquierda" disabled={i === 0 || i === f.photos.length}><Icon name="back" size={16} /></button>
                  <button className="gl" onClick={() => move(i, 1)} aria-label="Mover a la derecha" disabled={i === allPhotos.length - 1 || i === f.photos.length - 1}><Icon name="chevron" size={16} /></button>
                  <button className="gl" onClick={() => remove(i)} aria-label="Quitar foto"><Icon name="trash" size={16} /></button>
                </span>
              </div>))}
            <label className="ed-add">
              <Icon name="plus" size={26} /><span>Agregar fotos</span>
              <input type="file" accept="image/*" multiple style={{ display: 'none' }} onChange={e => { const fs = [...(e.target.files || [])]; setFiles([...files, ...fs.map(file => ({ file, url: URL.createObjectURL(file) }))]); e.target.value = ''; }} />
            </label>
          </div>
          <span className="sub small">Luz natural, horizontales, sin marcas de agua. No uses fotos de otros portales.</span>
        </section>

        <section id="texto" className="card ed-sec">
          <b className="ed-h">Título y descripción</b>
          <label className="field">Título<input value={f.title} maxLength={90} onChange={e => up({ title: e.target.value })} /><span className="sub small">{f.title.length}/90</span></label>
          <label className="field">Descripción<textarea value={f.description} rows={8} onChange={e => up({ description: e.target.value })} /></label>
        </section>

        <section id="precio" className="card ed-sec">
          <b className="ed-h">Precio</b>
          <div style={{ display: 'flex', gap: 8 }}>{(['USD', 'DOP'] as const).map(c => <button key={c} className="chip" aria-pressed={f.currency === c} onClick={() => up({ currency: c })}>{c === 'USD' ? 'US$' : 'RD$'}</button>)}</div>
          <label className="field">{l.period === 'month' ? 'Renta mensual' : l.period === 'night' ? 'Precio por noche' : l.period === 'm2_month' ? 'Renta por m² al mes' : 'Precio'}
            <input inputMode="decimal" value={f.price} onChange={e => up({ price: e.target.value.replace(/[^\d.,]/g, '') })} /></label>
          {num(f.price) && num(f.area) && l.period === 'total' ? <span className="sub small">{perM2(num(f.price)! / num(f.area)!, f.currency)} por m²</span> : null}
        </section>

        <section id="destacado" className="card ed-sec">
          <b className="ed-h">Lo más destacado</b>
          <label className="field">Un dato por línea (hasta 8). Son lo primero que lee el comprador.
            <textarea value={f.highlights} rows={6} placeholder={'Vista al mar\nTítulo en pleno dominio\nAcceso por camino público'} onChange={e => up({ highlights: e.target.value })} /></label>
        </section>

        <section id="detalles" className="card ed-sec">
          <b className="ed-h">Detalles</b>
          <div className="ed-grid">
            <label className="field">Tipo<input value={f.type} onChange={e => up({ type: e.target.value })} placeholder="Apartamento, finca, local…" /></label>
            <label className="field">Área (m²)<input inputMode="decimal" value={f.area} onChange={e => up({ area: e.target.value.replace(/[^\d.]/g, '') })} /></label>
            {homeish && <label className="field">Habitaciones<input inputMode="numeric" value={f.beds} onChange={e => up({ beds: e.target.value.replace(/\D/g, '') })} /></label>}
            {homeish && <label className="field">Baños<input inputMode="decimal" value={f.baths} onChange={e => up({ baths: e.target.value.replace(/[^\d.]/g, '') })} /></label>}
            <label className="field">Parqueos<input inputMode="numeric" value={f.parking} onChange={e => up({ parking: e.target.value.replace(/\D/g, '') })} /></label>
          </div>
          {num(f.area) && isLand(num(f.area)!) ? <span className="sub small">{Math.round(num(f.area)! / TAREA_M2).toLocaleString('es-DO')} tareas · {(num(f.area)! / 10000).toLocaleString('es-DO', { maximumFractionDigits: 1 })} ha · {(num(f.area)! / 4046.86).toLocaleString('es-DO', { maximumFractionDigits: 1 })} acres (1 tarea = 628.86 m²)</span> : null}
        </section>

        <section id="ubicacion" className="card ed-sec">
          <b className="ed-h">Ubicación</b>
          <div className="ed-grid">
            <label className="field">Sector<input value={f.sector} onChange={e => up({ sector: e.target.value })} /></label>
            <label className="field">Ciudad o provincia<input value={f.city} onChange={e => up({ city: e.target.value })} /></label>
          </div>
          <PinPicker lat={f.lat} lng={f.lng} onChange={(lat, lng) => up({ lat, lng })} />
          <span className="sub small">En el anuncio se muestra la zona aproximada, no la dirección exacta.</span>
        </section>

        {(draft || fixing) && <section className="card ed-sec">
          <b className="ed-h">{draft ? 'Publicar' : 'Enviar a revisión'}</b>
          <label style={{ display: 'flex', gap: 12, alignItems: 'flex-start', fontSize: 14 }}>
            <input type="checkbox" checked={sworn} onChange={e => setSworn(e.target.checked)} style={{ width: 22, height: 22, flex: 'none', margin: 0 }} />
            <span><b>Declaración jurada.</b> Declaro de buena fe que tengo derecho a {l.kind.includes('rent') ? 'arrendar' : 'vender'} este {l.kind === 'business_sale' ? 'negocio' : 'inmueble'}, que la información es veraz y que informaré cualquier carga, gravamen o litis.</span>
          </label>
          <button className="btn" disabled={!sworn || !!busy || !!invalid} onClick={publish}>{busy === 'publish' ? 'Publicando…' : draft ? 'Publicar ahora' : 'Enviar a revisión'}</button>
        </section>}
        {err && <p className="err" role="alert">{err}</p>}
      </div>

      <aside className="ed-preview" aria-label="Vista previa">
        <span className="sub small" style={{ fontWeight: 600 }}>Así lo ven los compradores</span>
        <ListingCard l={preview} />
      </aside>

      <div className={'gl ed-bar' + (dirty ? ' on' : '')} aria-hidden={!dirty}>
        <span className="sub small" style={{ flex: 1 }}>{invalid || 'Tienes cambios sin guardar'}</span>
        <button className="btn soft" tabIndex={dirty ? 0 : -1} onClick={() => { setF(toForm(l)); setFiles([]); setErr(''); }}>Descartar</button>
        <button className="btn" tabIndex={dirty ? 0 : -1} disabled={!!busy || !!invalid} onClick={() => save()}>{busy === 'save' ? 'Guardando…' : 'Guardar cambios'}</button>
      </div>
    </div>
  );
}
