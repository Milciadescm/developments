'use client';
// How a listing is doing: views, saves, shares and contacts, plus views per day for the last two weeks.
import { useEffect, useState } from 'react';
import Icon from './Icon';
import { listingStats } from '@/lib/data';
import type { ListingStats } from '@/lib/types';

const fmt = (n: number) => n.toLocaleString('es-DO');
const dayLabel = (d: string) => new Date(d + 'T12:00:00').toLocaleDateString('es-DO', { day: 'numeric', month: 'short' });

export default function StatsCard({ id }: { id: string }) {
  const [s, setS] = useState<ListingStats | null | undefined>(undefined);
  useEffect(() => { listingStats(id).then(setS).catch(() => setS(null)); }, [id]);
  if (s === null) return null;
  const max = Math.max(1, ...(s?.days || []).map(d => d.views));
  const kpis: [string, string, number | undefined][] = [['eye', 'Vistas', s?.views], ['heart', 'Guardados', s?.saves], ['share', 'Compartidos', s?.shares], ['chat', 'Contactos', s?.contacts]];
  return (
    <div className="card stats" style={{ padding: 18, display: 'grid', gap: 14 }}>
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, flexWrap: 'wrap' }}>
        <b style={{ fontSize: 18 }}>Cómo le va a tu anuncio</b>
        {s && <span className="sub small">{fmt(s.views7d)} {s.views7d === 1 ? 'vista' : 'vistas'} en los últimos 7 días</span>}
      </div>
      <div className="kpis">{kpis.map(([ic, n, v]) => (
        <div key={n} className="kpi">
          <span className="sub small" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}><Icon name={ic} size={15} />{n}</span>
          {v === undefined ? <span className="sk" style={{ height: 28, width: 48 }} /> : <b className="kpi-v">{fmt(v)}</b>}
        </div>))}
      </div>
      {s && <div>
        <div className="bars" role="img" aria-label={'Vistas por día, últimos 14 días: ' + s.days.map(d => `${dayLabel(d.day)} ${d.views}`).join(', ')}>
          {s.days.map((d, i) => <span key={d.day} title={`${dayLabel(d.day)}: ${d.views} ${d.views === 1 ? 'vista' : 'vistas'}`}
            style={{ height: `${Math.max(4, (d.views / max) * 100)}%`, animationDelay: `${i * 25}ms` }} className={d.views ? '' : 'zero'} />)}
        </div>
        <div className="sub small" style={{ display: 'flex', justifyContent: 'space-between', marginTop: 6 }}><span>{dayLabel(s.days[0].day)}</span><span>Hoy</span></div>
      </div>}
      <span className="sub small">{s?.local ? 'Contadas solo en este navegador (modo demostración).' : 'Cuenta una vista por persona al día. Los guardados son de quienes aún lo tienen en favoritos.'}</span>
    </div>
  );
}
