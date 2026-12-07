'use client';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useCallback, useEffect, useState } from 'react';
import Icon from '@/components/Icon';
import StatsCard from '@/components/StatsCard';
import { backend, IS_DEMO, plain } from '@/lib/data';
import { money, unit } from '@/lib/format';
import { docsFor, feeFor, stepsFor, trackOf } from '@/lib/journey';
import { useSession } from '@/lib/session';
import { toast } from '@/lib/toast';
import { promoLabel, promoTypesFor } from '@/lib/promos';
import type { MyListing, Promo } from '@/lib/types';

const REVIEW: Record<MyListing['review'], [string, string]> = { draft: ['Borrador', 'pill'], in_review: ['Publicado · en revisión', 'pill green'], changes_requested: ['Pausado: cambios pedidos', 'pill red'], approved: ['Publicado · revisado', 'pill green'] };

export default function Seguimiento() {
  const { id } = useParams<{ id: string }>();
  const { user, ready } = useSession();
  const [l, setL] = useState<MyListing | null | undefined>(undefined), [busy, setBusy] = useState(''), [err, setErr] = useState(''), [promos, setPromos] = useState<Promo[] | null>(null);
  const load = useCallback(() => backend.myListing(id).then(setL).catch(e => { setErr(plain(e)); setL(null); }), [id]);
  useEffect(() => { if (user) load(); }, [user, load]);

  if (!ready || (user && l === undefined)) return <p className="wrap sub">Cargando…</p>;
  if (!user) return <div className="wrap"><Link className="btn" href={'/entrar?next=/cuenta/anuncio/' + id}>Entrar para ver tu anuncio</Link></div>;
  if (!l) return <div className="wrap"><p className="sub">{err || 'No encontramos este anuncio entre los tuyos.'}</p><Link href="/cuenta">Volver a Mi cuenta</Link></div>;

  const steps = stepsFor(l), current = steps.findIndex(s => !s.done), docs = docsFor(l), t = trackOf(l);
  const upload = async (type: string, f?: File) => {
    if (!f) return; setBusy(type); setErr('');
    try { await backend.uploadListingDoc(l.id, type, f); await load(); } catch (e) { setErr(plain(e)); }
    setBusy('');
  };
  const pause = async (on: boolean) => {
    setBusy('pause'); setErr('');
    try { await backend.setPaused(l.id, on); await load(); toast(on ? 'Anuncio pausado: ya no sale en la búsqueda' : 'Anuncio publicado de nuevo'); } catch (e) { setErr(plain(e)); }
    setBusy('');
  };
  const canPause = l.review === 'in_review' || l.review === 'approved', draft = l.review === 'draft';
  const simulate = async () => { setBusy('sim'); await backend.simulateReview?.(l.id); await load(); setBusy(''); };
  const savePromos = async () => {
    if (!promos) return; setBusy('promos'); setErr('');
    try { await backend.setPromotions(l.id, promos); await load(); setPromos(null); } catch (e) { setErr(plain(e)); }
    setBusy('');
  };
  const editing = promos ?? l.promos ?? [];
  const toggle = (code: Promo['code'], pct: number | null) => setPromos(pct === null ? editing.filter(x => x.code !== code) : [...editing.filter(x => x.code !== code), { code, pct, since: editing.find(x => x.code === code)?.since }]);
  const status = (type: string) => l.docs.find(d => d.type === type)?.status;

  return (
    <div className="wrap track" style={{ maxWidth: 1080 }}>
      <div style={{ gridArea: 'head', display: 'grid', gap: 8 }}>
        <Link href="/cuenta" className="sub small" style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}><Icon name="back" size={16} /> Mi cuenta</Link>
        <span style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
          <span className={l.paused ? 'pill amber' : REVIEW[l.review][1]}>{l.paused ? 'Pausado por ti' : REVIEW[l.review][0]}</span>{l.titleVerified && <span className="pill green">✓ Título verificado</span>}</span>
        <h1 style={{ fontSize: 28 }}>{l.title}</h1>
        <span className="sub">{money(l.price, l.currency)}{unit(l.period)} · {[l.sector, l.city].filter(Boolean).join(', ')}</span>
        <div className="owner-actions">
          <Link className="btn" href={'/cuenta/anuncio/' + l.id + '/editar'}><Icon name="edit" size={18} color="#fff" />{draft ? 'Terminar y publicar' : 'Editar anuncio'}</Link>
          {l.live && <Link className="btn soft" href={(t === 'business' ? '/negocios/' : '/l/') + l.id}><Icon name="eye" size={18} />Ver como comprador</Link>}
          {canPause && <button className="btn ghost" disabled={busy === 'pause'} onClick={() => pause(!l.paused)}>
            <Icon name={l.paused ? 'play' : 'pause'} size={18} />{busy === 'pause' ? 'Un momento…' : l.paused ? 'Volver a publicar' : 'Pausar'}</button>}
        </div>
        {draft && <div className="notice"><Icon name="lock" size={18} /> Borrador: solo tú lo ves. Edítalo las veces que quieras y publícalo cuando esté listo.</div>}
        {l.review === 'changes_requested' && <div className="notice" style={{ background: '#FDECEA', color: '#8A2A17' }}>Milo pausó el anuncio{l.reviewNotes ? ': ' + l.reviewNotes : '.'} Corrígelo en el editor y envíalo de nuevo a revisión.</div>}
        {!draft && <StatsCard id={l.id} />}
      </div>

      <section style={{ gridArea: 'steps' }}>
        <h2 style={{ fontSize: 20, margin: '0 0 12px' }}>Qué pasa ahora</h2>
        <ol className="steps">{steps.map((s, i) => (
          <li key={s.title} className={s.done ? 'done' : i === current ? 'now' : ''} data-tone={s.tone}>
            <span className="dot" aria-hidden="true">{s.done ? <Icon name="check" size={14} color="#fff" stroke={3} /> : i + 1}</span>
            <div><b>{s.title}</b>{s.when && <span className="pill" style={{ marginLeft: 8 }}>{s.when}</span>}
              <p className="sub" style={{ margin: '4px 0 0' }}>{s.detail}</p>
              {i === current && <span className="small" style={{ color: 'var(--blue)', fontWeight: 600 }}>En este paso</span>}
            </div>
          </li>))}
        </ol>
      </section>

      <aside style={{ gridArea: 'side', display: 'grid', gap: 14, alignContent: 'start' }}>
        <div className="card" style={{ padding: 18, display: 'grid', gap: 10 }}>
          <b style={{ fontSize: 18 }}>Documentos que te pedimos</b>
          <span className="sub small">PDF o foto clara. Solo el equipo de Milo los ve; nunca se muestran en el anuncio.</span>
          {docs.map(d => { const st = status(d.type); return (
            <div key={d.type} className="row" style={{ alignItems: 'flex-start' }}>
              <span style={{ display: 'grid', gap: 2 }}><span style={{ fontWeight: 600 }}>{d.name}{d.optional && <span className="sub small"> · opcional</span>}</span><span className="sub small">{d.why}</span></span>
              {st === 'verified' ? <span className="pill green">✓ Verificado</span> : st === 'rejected' ? <span className="pill red">Rechazado</span>
                : <label className={'btn ' + (st ? 'soft' : 'ghost')} style={{ minHeight: 38, padding: '0 14px', flex: 'none', cursor: 'pointer' }}>
                  {busy === d.type ? 'Subiendo…' : st ? '✓ Subido' : 'Subir'}
                  <input type="file" accept="application/pdf,image/*" style={{ display: 'none' }} onChange={e => upload(d.type, e.target.files?.[0])} /></label>}
            </div>); })}
        </div>
        <div className="card" style={{ padding: 18, display: 'grid', gap: 6 }}>
          <b style={{ fontSize: 18 }}>{t === 'short' ? 'Lo que cobras' : 'Lo que recibes'}</b>
          <span className="sub">{feeFor(l)}</span>
          <span className="sub small">Sin cargos por publicar. Milo cobra solo cuando hay negocio.</span>
        </div>
        <div className="card" style={{ padding: 18, display: 'grid', gap: 10 }}>
          <b style={{ fontSize: 18 }}>Promociones</b>
          <span className="sub small">Descuentos que atraen a los primeros {t === 'short' ? 'huéspedes' : t === 'rent' ? 'inquilinos' : 'compradores'}. Se muestran como etiqueta en tu anuncio.</span>
          {promoTypesFor(l.kind).map(pt => { const on = editing.find(x => x.code === pt.code); return (
            <div key={pt.code} style={{ display: 'grid', gap: 6 }}>
              <label style={{ display: 'flex', gap: 10, alignItems: 'center', fontWeight: 600 }}>
                <input type="checkbox" checked={!!on} onChange={e => toggle(pt.code, e.target.checked ? pt.suggested : null)} style={{ width: 20, height: 20, margin: 0 }} />{pt.name}</label>
              {on && <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', paddingLeft: 30 }}>{pt.options.map(o =>
                <button key={o} className="chip" aria-pressed={on.pct === o} onClick={() => toggle(pt.code, o)}>{pt.code === 'first_month' && o === 100 ? 'Gratis' : o + '%'}</button>)}
                <span className="pill promo">{promoLabel(on, l)}</span></div>}
            </div>); })}
          {promos && <button className="btn" disabled={busy === 'promos'} onClick={savePromos}>{busy === 'promos' ? 'Guardando…' : 'Guardar promociones'}</button>}
        </div>
        {IS_DEMO && <div className="card" style={{ padding: 16, display: 'grid', gap: 8, borderStyle: 'dashed' }}>
          <b>Modo demostración</b>
          <span className="sub small">Haz de revisor de Milo para ver los siguientes pasos. {l.review === 'approved' ? 'El segundo paso verifica los documentos que subiste.' : 'Tu anuncio ya está en la búsqueda; el primer paso marca la revisión como aprobada.'}</span>
          <button className="btn ghost" disabled={busy === 'sim'} onClick={simulate}>{busy === 'sim' ? 'Revisando…' : l.review === 'approved' ? 'Simular: verificar documentos' : 'Simular: Milo aprueba'}</button>
        </div>}
        {err && <p className="err" role="alert">{err}</p>}
      </aside>
    </div>
  );
}
