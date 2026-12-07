'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import Icon from '@/components/Icon';
import PartnerApply from '@/components/PartnerApply';
import { backend } from '@/lib/data';
import { money, unit } from '@/lib/format';
import { stepsFor } from '@/lib/journey';
import { useSession } from '@/lib/session';
import type { MyListing, PartnerKind, PartnerStatus } from '@/lib/types';

const REVIEW: Record<string, [string, string]> = { draft: ['Borrador', 'pill'], in_review: ['Publicado · en revisión', 'pill green'], changes_requested: ['Cambios pedidos', 'pill red'], approved: ['Publicado', 'pill green'] };

export default function Cuenta() {
  const { user, ready, refresh } = useSession();
  const [mine, setMine] = useState<MyListing[]>([]), [partners, setPartners] = useState<Record<PartnerKind, PartnerStatus> | null>(null);
  const loadPartners = () => backend.partnerStatus().then(setPartners).catch(() => {});
  useEffect(() => { if (user) { backend.myListings().then(setMine).catch(() => {}); loadPartners(); } }, [user]);
  if (!ready) return <p className="wrap sub">Cargando…</p>;
  if (!user) return <div className="wrap" style={{ maxWidth: 520 }}><h1 style={{ fontSize: 30 }}>Mi cuenta</h1><p className="sub">Entra para ver tus anuncios, guardados y conversaciones.</p><Link className="btn" href="/entrar?next=/cuenta">Entrar o crear cuenta</Link></div>;
  return (
    <div className="wrap" style={{ maxWidth: 860, display: 'grid', gap: 18 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        <span style={{ width: 56, height: 56, borderRadius: 28, background: 'var(--ink)', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 20 }}>{user.name.slice(0, 2).toUpperCase()}</span>
        <div><h1 style={{ fontSize: 26 }}>{user.name}</h1><span className="sub">{user.email} · Cliente: comprar y alquilar</span></div>
      </div>

      <div className="card" style={{ padding: '6px 18px' }}>
        <div className="row"><b>Mis anuncios</b><Link href="/publicar">Publicar</Link></div>
        {!mine.length ? <p className="sub">Aún no publicas. ¿Vendes, alquilas o vendes tu negocio? <Link href="/publicar">Empieza aquí</Link>.</p>
          : mine.map(l => { const st = stepsFor(l), next = st.find(x => !x.done); return (
            <Link className="row" key={l.id} href={'/cuenta/anuncio/' + l.id} style={{ color: 'inherit' }}>
              <span style={{ display: 'grid', gap: 2, minWidth: 0 }}><span style={{ fontWeight: 600 }}>{l.title}</span><span className="sub small">{money(l.price, l.currency)}{unit(l.period)} · {l.sector}</span>
                {next && <span className="small" style={{ color: 'var(--blue)', fontWeight: 600 }}>Siguiente: {next.title}</span>}</span>
              <span style={{ display: 'flex', alignItems: 'center', gap: 6, flex: 'none' }}><span className={l.paused ? 'pill amber' : (REVIEW[l.review] || REVIEW.draft)[1]}>{l.paused ? 'Pausado' : (REVIEW[l.review] || REVIEW.draft)[0]}</span><span style={{ display: 'inline-flex', transform: 'rotate(180deg)' }}><Icon name="back" size={16} /></span></span>
            </Link>); })}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 14, alignItems: 'start' }}>
        {partners ? (['agent', 'lender'] as const).map(k => <PartnerApply key={k} kind={k} status={partners[k]} onDone={loadPartners} />) : <p className="sub">Cargando…</p>}
      </div>

      <div className="card" style={{ padding: 18, display: 'grid', gap: 6 }}>
        <b style={{ fontSize: 18 }}>Billetera y pagos</b>
        <span className="sub">Los planes Pro y los destacados se cobran por día desde aquí. Las recargas con Azul, CardNET y Binance Pay se activan cuando terminen la revisión legal y las cuentas de comercio.</span>
      </div>
      <button className="btn soft" onClick={async () => { await backend.signOut(); await refresh(); location.href = '/'; }}>Cerrar sesión</button>
    </div>
  );
}
