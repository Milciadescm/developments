'use client';
import { useEffect, useRef } from 'react';
import 'leaflet/dist/leaflet.css';

export default function PinPicker({ lat, lng, onChange }: { lat: number; lng: number; onChange: (lat: number, lng: number) => void }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let m: import('leaflet').Map | null = null, off = false;
    import('leaflet').then(L => {
      if (off || !box.current) return;
      m = L.map(box.current, { zoomControl: true }).setView([lat, lng], 14);
      L.tileLayer(process.env.NEXT_PUBLIC_MAP_TILES || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: process.env.NEXT_PUBLIC_MAP_ATTRIBUTION || '© OpenStreetMap' }).addTo(m);
      const icon = L.divIcon({ className: '', iconSize: [0, 0], html: '<span class="pin on">Aquí</span>' });
      const mk = L.marker([lat, lng], { icon, draggable: true }).addTo(m);
      mk.on('dragend', () => { const p = mk.getLatLng(); onChange(p.lat, p.lng); });
      m.on('click', e => { mk.setLatLng(e.latlng); onChange(e.latlng.lat, e.latlng.lng); });
    });
    return () => { off = true; m?.remove(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return <div ref={box} role="application" aria-label="Toca el mapa o arrastra el pin para ubicar la propiedad" style={{ height: 240, borderRadius: 20, overflow: 'hidden', background: '#F3F0EA' }} />;
}
