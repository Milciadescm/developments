'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { backend, plain } from '@/lib/data';
import { money, unit } from '@/lib/format';
import { useSession } from '@/lib/session';
import type { Listing } from '@/lib/types';

const REVIEW: Record<string, [string, string]> = { draft: ['Borrador', 'pill'], in_review: ['En revisión', 'pill amber'], changes_requested: ['Cambios pedidos', 'pill red'], approved: ['Publicado', 'pill green'] };

export default function Cuenta() {
  const { user, ready, refresh } = useSession();
  const [mine, setMine] = useState<(Listing & { review: string })[]>([]), [msg, setMsg] = useState(''), [err, setErr] = useState('');
  useEffect(() => { if (user) backend.myListings().then(setMine).catch(() => {}); }, [user]);
  if (!ready) return <p className="wrap sub">Cargando…</p>;
  if (!user) return <div className="wrap" style={{ maxWidth: 520 }}><h1 style={{ fontSize: 30 }}>Mi cuenta</h1><p className="sub">Entra para ver tus anuncios, guardados y conversaciones.</p><Link className="btn" href="/entrar?next=/cuenta">Entrar o crear cuenta</Link></div>;
  const apply = async (kind: 'agent' | 'lender', plan: string) => {
    setErr(''); setMsg('');
    try { await backend.applyAsPartner(kind, plan, {}); setMsg(kind === 'agent' ? 'Solicitud de agente enviada. Te pedimos tu licencia y cédula para verificarte.' : 'Solicitud de prestamista enviada. Revisamos tu entidad y te escribimos.'); }
    catch (e) { setErr(plain(e)); }
  };
  return (
    <div className="wrap" style={{ maxWidth: 860, display: 'grid', gap: 18 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        <span style={{ width: 56, height: 56, borderRadius: 28, background: 'var(--ink)', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 20 }}>{user.name.slice(0, 2).toUpperCase()}</span>
        <div><h1 style={{ fontSize: 26 }}>{user.name}</h1><span className="sub">{user.email} · Cliente: comprar y alquilar</span></div>
      </div>

      <div className="card" style={{ padding: '6px 18px' }}>
        <div className="row"><b>Mis anuncios</b><Link href="/publicar">Publicar</Link></div>
        {!mine.length ? <p className="sub">Aún no publicas. ¿Vendes, alquilas o vendes tu negocio? <Link href="/publicar">Empieza aquí</Link>.</p>
          : mine.map(l => <div className="row" key={l.id}><span style={{ display: 'grid' }}><span>{l.title}</span><span className="sub small">{money(l.price, l.currency)}{unit(l.period)} · {l.sector}</span></span><span className={(REVIEW[l.review] || REVIEW.draft)[1]}>{(REVIEW[l.review] || REVIEW.draft)[0]}</span></div>)}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 14 }}>
        <div className="card" style={{ padding: 18, display: 'grid', gap: 8 }}>
          <b style={{ fontSize: 18 }}>Hazte agente</b>
          <span className="sub">Publica para tus clientes y recibe compradores de Milo. Milo retiene 1.5% del precio en cada cierre (2% cuando Milo te refiere el comprador), tomado del 5% de comisión.</span>
          <button className="btn ghost" onClick={() => apply('agent', 'agent_standard')}>Solicitar</button>
        </div>
        <div className="card" style={{ padding: 18, display: 'grid', gap: 8 }}>
          <b style={{ fontSize: 18 }}>Hazte prestamista</b>
          <span className="sub">Ofrece hipotecas o préstamos con tasa anual total publicada. Milo cobra 1% de cada préstamo desembolsado a un cliente de Milo (mínimo US$150).</span>
          <button className="btn ghost" onClick={() => apply('lender', 'lender_amount')}>Solicitar</button>
        </div>
      </div>
      {msg && <p className="okbox">{msg}</p>}{err && <p className="err">{err}</p>}

      <div className="card" style={{ padding: 18, display: 'grid', gap: 6 }}>
        <b style={{ fontSize: 18 }}>Billetera y pagos</b>
        <span className="sub">Las recargas con Azul, CardNET y Binance Pay se activan cuando terminen la revisión legal y las cuentas de comercio.</span>
      </div>
      <button className="btn soft" onClick={async () => { await backend.signOut(); await refresh(); location.href = '/'; }}>Cerrar sesión</button>
    </div>
  );
}
