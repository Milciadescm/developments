'use client';
// Listing photos. Phone: a swipeable strip with a counter (1 / 5). Desktop: Airbnb's grid, one large photo
// and up to four small ones, with "Mostrar todas las fotos". Tapping any photo opens the full-screen viewer.
// The first photo carries the same transition name as the card's photo, so it grows from the card into the page.
import { useEffect, useRef, useState } from 'react';
import VT from './VT';
import Icon from './Icon';
import Photo from './Photo';
import type { Listing } from '@/lib/types';

export default function Gallery({ l, children }: { l: Listing; children?: React.ReactNode }) {
  const real = l.photos.length > 0, items = real ? l.photos : Array(5).fill('') as string[];
  const [at, setAt] = useState(0), [open, setOpen] = useState<number | null>(null), strip = useRef<HTMLDivElement>(null);
  const onScroll = () => { const s = strip.current; if (s && s.clientWidth) setAt(Math.round(s.scrollLeft / s.clientWidth)); };
  return (
    <div className="gal-wrap" id="fotos">
      <div className={'gal n' + Math.min(items.length, 5)} ref={strip} onScroll={onScroll}>
        {items.map((p, i) => {
          const ph = <Photo seed={i ? l.id + i : l.id} src={p || undefined} height="100%" label={l.title} />;
          return <button key={i} className="gal-i" onClick={() => setOpen(i)} aria-label={`Ver foto ${i + 1} de ${items.length}`}>
            {i === 0 ? <VT name={'ph-' + l.id}>{ph}</VT> : ph}</button>;
        })}
      </div>
      {children}
      {items.length > 1 && <span className="gal-count gl" aria-hidden="true">{at + 1} / {items.length}</span>}
      {items.length > 1 && <button className="gal-all" onClick={() => setOpen(0)}><Icon name="grid" size={16} /> Mostrar todas las fotos</button>}
      {open !== null && <Viewer l={l} items={items} start={open} onClose={() => setOpen(null)} />}
    </div>
  );
}

function Viewer({ l, items, start, onClose }: { l: Listing; items: string[]; start: number; onClose: () => void }) {
  const [at, setAt] = useState(start), track = useRef<HTMLDivElement>(null), closeBtn = useRef<HTMLButtonElement>(null);
  const to = (i: number, smooth = true) => { const t = track.current; if (!t) return; const n = Math.max(0, Math.min(items.length - 1, i)); t.scrollTo({ left: n * t.clientWidth, behavior: smooth ? 'smooth' : 'instant' }); };
  useEffect(() => {
    to(start, false); closeBtn.current?.focus();
    const prev = document.body.style.overflow; document.body.style.overflow = 'hidden';
    return () => { document.body.style.overflow = prev; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); if (e.key === 'ArrowRight') to(at + 1); if (e.key === 'ArrowLeft') to(at - 1); };
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [at]);
  return (
    <div className="viewer" role="dialog" aria-modal="true" aria-label={'Fotos de ' + l.title}>
      <div className="viewer-top">
        <button ref={closeBtn} className="viewer-btn" onClick={onClose} aria-label="Cerrar"><Icon name="close" color="#fff" /></button>
        <span>{at + 1} / {items.length}</span>
        <span style={{ width: 44 }} />
      </div>
      <div className="viewer-track" ref={track} onScroll={e => { const t = e.currentTarget; setAt(Math.round(t.scrollLeft / t.clientWidth)); }}>
        {items.map((p, i) => <div key={i} className="viewer-slide">
          {p ? <img src={p} alt={`${l.title}, foto ${i + 1}`} /> : <Photo seed={i ? l.id + i : l.id} height="100%" label={l.title} style={{ width: '100%', maxWidth: 1100, maxHeight: '72vh', aspectRatio: '16 / 10', borderRadius: 12 }} />}
        </div>)}
      </div>
      {at > 0 && <button className="viewer-btn viewer-prev" onClick={() => to(at - 1)} aria-label="Foto anterior"><Icon name="back" color="#fff" /></button>}
      {at < items.length - 1 && <button className="viewer-btn viewer-next" onClick={() => to(at + 1)} aria-label="Foto siguiente"><Icon name="chevron" color="#fff" /></button>}
    </div>
  );
}
