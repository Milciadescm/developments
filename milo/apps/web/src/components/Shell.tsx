'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import Icon from './Icon';
import Logo from './Logo';
import Toaster from './Toaster';
import { useSession } from '@/lib/session';
import { IS_DEMO } from '@/lib/data';

const TABS = [['/', 'Buscar', 'search'], ['/guardados', 'Guardados', 'heart'], ['/publicar', 'Publicar', 'plus'], ['/cuenta', 'Mi cuenta', 'user']] as const;

export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname(), { user } = useSession();
  const cur = (h: string) => (h === '/' ? path === '/' || path.startsWith('/l/') || path.startsWith('/negocios') : path.startsWith(h)) ? 'page' : undefined;
  return (
    <div className="shell">
      <header className="top">
        <Link href="/" aria-label="Milo, inicio" style={{ color: 'var(--ink)' }}><Logo size={32} /></Link>
        <nav aria-label="Secciones">{TABS.map(t => <Link key={t[0]} href={t[0]} aria-current={cur(t[0])}>{t[1]}</Link>)}</nav>
        <span style={{ flex: 1 }} />
        {IS_DEMO && <span className="pill amber">Modo demostración</span>}
        {user ? <Link href="/cuenta" aria-label="Mi cuenta" style={{ width: 38, height: 38, borderRadius: 19, background: 'var(--ink)', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 14 }}>{user.name.slice(0, 2).toUpperCase()}</Link>
          : <Link className="btn soft" style={{ minHeight: 40 }} href="/entrar">Entrar</Link>}
      </header>
      <main>{children}</main>
      <Toaster />
      <nav className="tabbar gl" aria-label="Secciones">
        {TABS.map(t => <Link key={t[0]} href={t[0]} aria-current={cur(t[0])}><Icon name={t[2]} size={22} />{t[1]}</Link>)}
      </nav>
    </div>
  );
}
