'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import ListingCard from '@/components/ListingCard';
import { backend } from '@/lib/data';
import { useSession } from '@/lib/session';
import type { Listing } from '@/lib/types';

export default function Guardados() {
  const { favs, user, ready } = useSession(), [items, setItems] = useState<Listing[]>([]);
  useEffect(() => { Promise.all(favs.map(id => backend.listing(id).catch(() => null))).then(r => setItems(r.filter(Boolean) as Listing[])); }, [favs]);
  return (
    <div className="wrap">
      <h1 style={{ fontSize: 30, marginBottom: 14 }}>Guardados</h1>
      {ready && !user ? <p className="sub">Entra para guardar anuncios y recibir alertas. <Link href="/entrar?next=/guardados">Entrar</Link></p>
        : !items.length ? <p className="sub">Aún no guardas nada. Toca el corazón en un anuncio para verlo aquí. <Link href="/">Buscar</Link></p>
          : <div className="grid">{items.map(l => <ListingCard key={l.id} l={l} />)}</div>}
    </div>
  );
}
