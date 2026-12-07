'use client';
import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { backend, track } from './data';
import { toast } from './toast';
import type { User } from './types';

type S = { user: User | null; ready: boolean; refresh: () => Promise<void>; favs: string[]; toggleFav: (id: string) => Promise<void> };
const Ctx = createContext<S>({ user: null, ready: false, refresh: async () => {}, favs: [], toggleFav: async () => {} });

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null), [ready, setReady] = useState(false), [favs, setFavs] = useState<string[]>([]);
  const refresh = useCallback(async () => {
    try { setUser(await backend.currentUser()); setFavs(await backend.favorites()); } catch { setUser(null); }
    setReady(true);
  }, []);
  useEffect(() => { refresh(); }, [refresh]);
  const toggleFav = async (id: string) => {
    if (!user) { location.href = '/entrar?next=' + encodeURIComponent(location.pathname); return; }
    const on = !favs.includes(id);
    setFavs(on ? [...favs, id] : favs.filter(x => x !== id));
    track(id, on ? 'save' : 'unsave');
    toast(on ? 'Guardado en tus favoritos' : 'Quitado de guardados', on ? { href: '/guardados', label: 'Ver' } : undefined);
    await backend.toggleFavorite(id, on);
  };
  return <Ctx.Provider value={{ user, ready, refresh, favs, toggleFav }}>{children}</Ctx.Provider>;
}
export const useSession = () => useContext(Ctx);
