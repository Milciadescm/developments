'use client';
// Leaflet map with price pins. Tiles come from NEXT_PUBLIC_MAP_TILES; pins work even when tiles do not load.
import { useEffect, useRef } from 'react';
import 'leaflet/dist/leaflet.css';
import type { Listing } from '@/lib/types';
import { short } from '@/lib/format';

export default function MapView({ items, selected, onSelect }: { items: Listing[]; selected?: string | null; onSelect?: (id: string) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<import('leaflet').Map | null>(null);
  const layer = useRef<import('leaflet').LayerGroup | null>(null);
  const L = useRef<typeof import('leaflet') | null>(null);

  useEffect(() => {
    let off = false;
    import('leaflet').then(mod => {
      if (off || !box.current || map.current) return;
      L.current = mod;
      map.current = mod.map(box.current, { zoomControl: false, attributionControl: true }).setView([18.48, -69.93], 13);
      mod.control.zoom({ position: 'bottomright' }).addTo(map.current);
      mod.tileLayer(process.env.NEXT_PUBLIC_MAP_TILES || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        { maxZoom: 19, attribution: process.env.NEXT_PUBLIC_MAP_ATTRIBUTION || '© OpenStreetMap' }).addTo(map.current);
      layer.current = mod.layerGroup().addTo(map.current);
      draw(true);
    });
    return () => { off = true; map.current?.remove(); map.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const draw = (fit: boolean) => {
    const mod = L.current, m = map.current, g = layer.current;
    if (!mod || !m || !g) return;
    g.clearLayers();
    const pts = items.filter(i => i.lat != null && i.lng != null);
    pts.forEach((i, n) => {
      const icon = mod.divIcon({ className: '', iconSize: [0, 0], html: `<span class="pin${i.id === selected ? ' on' : ''}${fit ? ' drop' : ''}" style="animation-delay:${Math.min(n, 20) * 40}ms">${short(i.price, i.currency)}</span>` });
      mod.marker([i.lat!, i.lng!], { icon, title: i.title, keyboard: true, zIndexOffset: i.id === selected ? 1000 : 0 })
        .on('click', () => onSelect?.(i.id)).addTo(g);
    });
    if (fit && pts.length) m.fitBounds(mod.latLngBounds(pts.map(p => [p.lat!, p.lng!] as [number, number])).pad(0.25), { maxZoom: 15 });
  };
  const key = items.map(i => i.id).join();
  useEffect(() => { draw(true); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [key]);
  useEffect(() => { draw(false); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [selected]);

  return <div ref={box} role="application" aria-label="Mapa de resultados" className="mapcanvas" style={{ position: 'absolute', inset: 0 }} />;
}
