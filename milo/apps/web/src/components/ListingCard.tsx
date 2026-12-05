'use client';
import Link from 'next/link';
import Photo from './Photo';
import Icon from './Icon';
import { facts, KIND_LABEL, money, short, unit } from '@/lib/format';
import { useSession } from '@/lib/session';
import { activePromos, launchPrice, promoLabel } from '@/lib/promos';
import type { Listing, Teaser } from '@/lib/types';

const badgeClass = (b?: string) => !b ? '' : /inquilino|incluido|Super|Financia/.test(b) ? 'pill green' : /Bajó/.test(b) ? 'pill red' : 'pill';

export default function ListingCard({ l, teaser, onHover }: { l: Listing; teaser?: Teaser | null; onHover?: (id: string | null) => void }) {
  const { favs, toggleFav } = useSession(), fav = favs.includes(l.id), biz = l.kind === 'business_sale';
  const href = biz ? '/negocios/' + l.id : '/l/' + l.id;
  const promo = activePromos(l)[0], lp = launchPrice(l);
  return (
    <article className="lcard" onMouseEnter={() => onHover?.(l.id)} onMouseLeave={() => onHover?.(null)}>
      <Photo seed={l.id} src={l.photos[0]} height={180} business={biz} label={l.title}>
        <span className="tag" style={{ display: 'flex', gap: 6 }}>
          {biz && <span className="pill" style={{ background: 'rgba(255,255,255,.92)', color: 'var(--ink)' }}>{String(l.attributes.business_sector || 'Negocio')}</span>}
          {promo ? <span className="pill promo">{promoLabel(promo, l)}</span> : l.badge && <span className={badgeClass(l.badge)}>{l.badge}</span>}
        </span>
        <button className="heart gl" aria-pressed={fav} aria-label={fav ? 'Quitar de guardados' : 'Guardar'} onClick={() => toggleFav(l.id)}>
          <Icon name="heart" size={18} color={fav ? '#E8492A' : '#121A2B'} fill={fav ? '#E8492A' : 'none'} />
        </button>
      </Photo>
      <Link href={href} className="body" style={{ color: 'var(--ink)' }}>
        {biz ? <>
          <span style={{ display: 'grid' }}><b style={{ fontSize: 16, lineHeight: 1.25 }}>{l.title}</b><span className="sub">{l.sector}, {l.city}</span></span>
          <span className="m3"><span>Precio<b>{short(lp ?? l.price)}</b></span><span>Flujo del dueño<b>{teaser ? short(teaser.cashFlow) : '—'}</b></span><span>Múltiplo<b>{teaser?.priceToCashFlow ? teaser.priceToCashFlow.toFixed(2) + '×' : '—'}</b></span></span>
          <span className="sub small">{teaser ? 'Ingresos ' + short(teaser.revenue) + ' · ' : ''}{String(l.attributes.employees ?? '—')} empleados · desde {String(l.attributes.established_year ?? '—')}</span>
        </> : <>
          <b style={{ fontFamily: 'var(--display)', fontSize: 22 }}>{lp && <span className="strike" style={{ fontSize: 15, marginRight: 6 }}>{money(l.price, l.currency)}</span>}{money(lp ?? l.price, l.currency)}<span className="sub" style={{ fontFamily: 'var(--font)', fontWeight: 500 }}>{unit(l.period)}</span></b>
          <span style={{ fontSize: 15 }}>{facts(l) || KIND_LABEL[l.kind]}</span>
          <span className="sub">{l.title} · {l.sector}</span>
          {l.titleVerified && <span className="pill green" style={{ justifySelf: 'start' }}>✓ Título verificado</span>}
        </>}
      </Link>
    </article>
  );
}
