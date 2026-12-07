'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { onToast, type Toast } from '@/lib/toast';

export default function Toaster() {
  const [items, setItems] = useState<(Toast & { out?: boolean })[]>([]);
  useEffect(() => onToast(t => {
    setItems(cur => [...cur.slice(-1), t]);
    setTimeout(() => setItems(cur => cur.map(x => x.id === t.id ? { ...x, out: true } : x)), 2800);
    setTimeout(() => setItems(cur => cur.filter(x => x.id !== t.id)), 3150);
  }), []);
  return (
    <div className="toasts" role="status" aria-live="polite">
      {items.map(t => (
        <div key={t.id} className={'toast' + (t.out ? ' out' : '')}>
          <span>{t.text}</span>
          {t.href && <Link href={t.href}>{t.action}</Link>}
        </div>
      ))}
    </div>
  );
}
