'use client';
// Publicar → Ubicación: tap the map or drag the pin. Same Milo map as the search.
import { useEffect, useRef } from 'react';
import 'maplibre-gl/dist/maplibre-gl.css';
import { loadMapLibre, miloStyle } from '@/lib/mapStyle';


export default function PinPicker({ lat, lng, onChange }: { lat: number; lng: number; onChange: (lat: number, lng: number) => void }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let m: import('maplibre-gl').Map | null = null, off = false;
    (async () => {
      const ml = await loadMapLibre();
      if (off || !box.current) return;
      m = new ml.Map({ container: box.current, style: miloStyle('light', location.origin), center: [lng, lat], zoom: 14,
        attributionControl: { compact: true }, dragRotate: false });
      m.touchZoomRotate.disableRotation();
      m.addControl(new ml.NavigationControl({ showCompass: false }), 'bottom-right');
      const wrap = document.createElement('div'), pin = document.createElement('span');
      pin.className = 'pin on drop'; pin.textContent = 'Aquí'; wrap.className = 'pinwrap'; wrap.appendChild(pin);
      const mk = new ml.Marker({ element: wrap, anchor: 'bottom', draggable: true }).setLngLat([lng, lat]).addTo(m);
      mk.on('dragend', () => { const p = mk.getLngLat(); onChange(p.lat, p.lng); });
      m.on('click', e => { mk.setLngLat(e.lngLat); onChange(e.lngLat.lat, e.lngLat.lng); });
    })();
    return () => { off = true; m?.remove(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return <div ref={box} className="mapcanvas" role="application" aria-label="Toca el mapa o arrastra el pin para ubicar la propiedad"
    style={{ position: 'relative', height: 260, borderRadius: 20, overflow: 'hidden' }} />;
}
