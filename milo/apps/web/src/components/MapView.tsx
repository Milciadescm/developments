'use client';
// Milo's own map: MapLibre drawing our Dominican Republic map file with Milo's style (src/lib/mapStyle.ts).
// Layout borrows from the phone maps people know: floating glass buttons on the right (layers, my
// location, recenter), zoom buttons on desktop, "Buscar en esta zona" after moving the map, and a
// bottom sheet that previews the listing when a price pin is tapped.
import { useEffect, useMemo, useRef, useState } from 'react';
import 'maplibre-gl/dist/maplibre-gl.css';
import type { GeoJSONSource, Map as MlMap, Marker } from 'maplibre-gl';
import Icon from './Icon';
import Photo from './Photo';
import { useLandUnit } from '@/lib/landUnit';
import { facts, KIND_LABEL, money, short, unit } from '@/lib/format';
import { loadMapLibre, miloStyle, type MapTheme } from '@/lib/mapStyle';
import { activePromos, launchPrice, promoLabel } from '@/lib/promos';
import type { Listing } from '@/lib/types';

type Bounds = [number, number, number, number]; // west, south, east, north

const tone = (l: Listing) => l.kind === 'business_sale' ? 'biz' : l.kind === 'short_term_rent' ? 'short'
  : l.kind === 'long_term_rent' ? 'rent' : l.kind === 'commercial_rent' || l.kind === 'commercial_sale' ? 'com' : 'sale';

export default function MapView({ items, selected, onOpen, onArea, fitKey }: {
  items: Listing[]; selected?: string | null; onOpen?: (id: string) => void; onArea?: (b: Bounds | null) => void; fitKey?: string;
}) {
  const lu = useLandUnit();
  const box = useRef<HTMLDivElement>(null), map = useRef<MlMap | null>(null), lib = useRef<typeof import('maplibre-gl') | null>(null);
  const markers = useRef(new Map<string, Marker>()), me = useRef<Marker | null>(null), firstFit = useRef(true);
  const [ready, setReady] = useState(false), [moved, setMoved] = useState(false), [pick, setPick] = useState<string | null>(null);
  const [theme, setTheme] = useState<MapTheme>('light'), [layersOpen, setLayersOpen] = useState(false), [locErr, setLocErr] = useState('');
  const byId = useMemo(() => new Map(items.map(i => [i.id, i])), [items]);
  const geo = useMemo(() => ({
    type: 'FeatureCollection' as const,
    features: items.filter(i => i.lat != null && i.lng != null).map(i => ({ type: 'Feature' as const, geometry: { type: 'Point' as const, coordinates: [i.lng!, i.lat!] }, properties: { id: i.id } })),
  }), [items]);

  // create the map once
  useEffect(() => {
    let off = false;
    (async () => {
      const ml = await loadMapLibre();
      if (off || !box.current) return;
      lib.current = ml;
      const m = new ml.Map({ container: box.current, style: miloStyle('light', location.origin), center: [-69.93, 18.47], zoom: 12.5,
        maxBounds: [[-73.5, 16.8], [-67.2, 20.7]], attributionControl: { compact: true }, dragRotate: false, pitchWithRotate: false });
      m.touchZoomRotate.disableRotation();
      map.current = m;
      m.on('style.load', () => { addPins(m); setReady(true); });
      m.on('moveend', e => { if ((e as { originalEvent?: unknown }).originalEvent) setMoved(true); });
      m.on('render', () => syncMarkers());
      m.on('click', e => { if (!(e.originalEvent.target as HTMLElement).closest('.pin, .cluster')) setPick(null); });
    })();
    return () => { off = true; map.current?.remove(); map.current = null; markers.current.clear(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function addPins(m: MlMap) {
    if (m.getSource('pins')) return;
    m.addSource('pins', { type: 'geojson', data: geoRef.current, cluster: true, clusterRadius: 46, clusterMaxZoom: 14 });
    m.addLayer({ id: 'pins-anchor', type: 'circle', source: 'pins', paint: { 'circle-radius': 0, 'circle-opacity': 0 } });
  }
  const geoRef = useRef(geo); geoRef.current = geo;

  // HTML markers for clusters and price pins, kept in step with what the clustered source shows
  function syncMarkers() {
    const m = map.current, ml = lib.current;
    if (!m || !ml || !m.getSource('pins') || !m.isSourceLoaded('pins')) return;
    const seen = new Set<string>();
    for (const f of m.querySourceFeatures('pins')) {
      const p = f.properties as Record<string, unknown>, [lng, lat] = (f.geometry as GeoJSON.Point).coordinates;
      const key = p.cluster ? 'c' + p.cluster_id : String(p.id);
      if (seen.has(key)) continue; seen.add(key);
      if (markers.current.has(key)) continue;
      const el = document.createElement('button');
      if (p.cluster) {
        el.className = 'cluster'; el.textContent = String(p.point_count); el.setAttribute('aria-label', `${p.point_count} anuncios aquí, acercar`);
        el.onclick = async () => { const z = await (m.getSource('pins') as GeoJSONSource).getClusterExpansionZoom(p.cluster_id as number); m.easeTo({ center: [lng, lat], zoom: z + 0.3 }); };
      } else {
        const l = byIdRef.current.get(String(p.id)); if (!l) continue;
        el.className = `pin drop t-${tone(l)}`; el.dataset.id = l.id;
        el.innerHTML = short(launchPrice(l) ?? l.price, l.currency) + (activePromos(l).length ? '<i class="pin-promo" aria-hidden="true"></i>' : '');
        el.setAttribute('aria-label', `${l.title}, ${money(launchPrice(l) ?? l.price, l.currency)}`);
        el.onclick = ev => { ev.stopPropagation(); setLayersOpen(false); setPick(l.id); m.easeTo({ center: [lng, lat], offset: [0, -80], duration: 450 }); };
      }
      const wrap = document.createElement('div'); wrap.className = 'pinwrap'; wrap.appendChild(el);
      markers.current.set(key, new ml.Marker({ element: wrap, anchor: p.cluster ? 'center' : 'bottom' }).setLngLat([lng, lat]).addTo(m));
    }
    for (const [k, mk] of markers.current) if (!seen.has(k)) { mk.remove(); markers.current.delete(k); }
    highlight();
  }
  const byIdRef = useRef(byId); byIdRef.current = byId;
  const pickRef = useRef(pick); pickRef.current = pick;
  const selRef = useRef(selected); selRef.current = selected;
  function highlight() {
    for (const [k, mk] of markers.current) (mk.getElement().firstElementChild as HTMLElement).classList.toggle('on', k === pickRef.current || k === selRef.current);
  }
  useEffect(highlight, [pick, selected]);

  // new results: update the source; fit the first time and whenever the search changes
  useEffect(() => {
    const m = map.current; if (!m || !ready) return;
    (m.getSource('pins') as GeoJSONSource | undefined)?.setData(geo);
    markers.current.forEach(mk => mk.remove()); markers.current.clear();
    if (pick && !byId.has(pick)) setPick(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [geo, ready]);
  useEffect(() => {
    const m = map.current, ml = lib.current; if (!m || !ml || !ready || !geo.features.length) return;
    const b = new ml.LngLatBounds(); geo.features.forEach(f => b.extend(f.geometry.coordinates as [number, number]));
    m.fitBounds(b, { padding: 70, maxZoom: 15, duration: firstFit.current ? 0 : 700 }); firstFit.current = false; setMoved(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fitKey, ready]);

  const switchTheme = (t: MapTheme) => {
    setTheme(t); setLayersOpen(false);
    const m = map.current; if (!m) return;
    markers.current.forEach(mk => mk.remove()); markers.current.clear();
    m.setStyle(miloStyle(t, location.origin), { diff: false });
  };
  const locate = () => {
    setLocErr('');
    if (!navigator.geolocation) return setLocErr('Tu navegador no comparte ubicación');
    navigator.geolocation.getCurrentPosition(pos => {
      const m = map.current, ml = lib.current; if (!m || !ml) return;
      const c: [number, number] = [pos.coords.longitude, pos.coords.latitude];
      if (!me.current) { const el = document.createElement('span'); el.className = 'me-dot'; me.current = new ml.Marker({ element: el }); }
      me.current.setLngLat(c).addTo(m); m.flyTo({ center: c, zoom: 14.5, speed: 1.4 });
    }, () => setLocErr('No pudimos obtener tu ubicación'), { enableHighAccuracy: true, timeout: 8000 });
  };
  const searchHere = () => {
    const m = map.current; if (!m) return; const b = m.getBounds();
    onArea?.([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]); setMoved(false);
  };
  const recenter = () => { onArea?.(null); const m = map.current, ml = lib.current; if (!m || !ml || !geo.features.length) return;
    const b = new ml.LngLatBounds(); geo.features.forEach(f => b.extend(f.geometry.coordinates as [number, number])); m.fitBounds(b, { padding: 70, maxZoom: 15 }); setMoved(false); };

  const l = pick ? byId.get(pick) : null, lp = l ? launchPrice(l) : null, promo = l ? activePromos(l)[0] : null;
  return (
    <div className={'mapwrap' + (theme === 'dark' ? ' dark' : '')}>
      <div ref={box} className="mapcanvas" role="application" aria-label="Mapa de resultados" />

      {moved && onArea && <button className="map-area gl" onClick={searchHere}><Icon name="search" size={16} /> Buscar en esta zona</button>}

      <div className="map-ctrls">
        <div className="map-stack gl">
          <button aria-label="Capas del mapa" aria-expanded={layersOpen} onClick={() => { setLayersOpen(!layersOpen); setPick(null); }}><Icon name="layers" size={20} /></button>
          <button aria-label="Mi ubicación" onClick={locate}><Icon name="locate" size={20} /></button>
        </div>
        <button className="map-btn gl" aria-label="Ver todos los resultados" onClick={recenter}><Icon name="expand" size={18} /></button>
      </div>
      <div className="map-stack gl map-zoom">
        <button aria-label="Acercar" onClick={() => map.current?.zoomIn()}><Icon name="plus" size={20} /></button>
        <button aria-label="Alejar" onClick={() => map.current?.zoomOut()}><Icon name="minus" size={20} /></button>
      </div>
      {layersOpen && <div className="map-layers gl" role="dialog" aria-label="Estilo del mapa">
        <b>Estilo del mapa</b>
        <div className="map-themes">{([['light', 'Estándar'], ['dark', 'Noche']] as const).map(([t, n]) =>
          <button key={t} aria-pressed={theme === t} onClick={() => switchTheme(t)}><span className={'swatch ' + t} />{n}</button>)}</div>
        <span className="sub small">Ubicación aproximada: la dirección exacta se comparte al confirmar la visita.</span>
      </div>}
      {locErr && <span className="map-toast gl" role="status">{locErr}</span>}

      {l && <div className="map-sheet" role="dialog" aria-label={l.title}>
        <span className="grab" aria-hidden="true" />
        <button className="map-sheet-x" aria-label="Cerrar" onClick={() => setPick(null)}><Icon name="close" size={16} /></button>
        <button className="map-sheet-body" onClick={() => onOpen?.(l.id)}>
          <Photo seed={l.id} src={l.photos[0]} height={86} label={l.title} business={l.kind === 'business_sale'} style={{ width: 112, flex: 'none', borderRadius: 14 }} />
          <span style={{ display: 'grid', gap: 3, textAlign: 'left', minWidth: 0 }}>
            {promo && <span className="pill promo" style={{ justifySelf: 'start', fontSize: 11 }}>{promoLabel(promo, l)}</span>}
            <b style={{ fontSize: 19, fontFamily: 'var(--display)' }}>{lp && <span className="strike" style={{ fontSize: 13, marginRight: 6 }}>{money(l.price, l.currency)}</span>}{money(lp ?? l.price, l.currency)}<span className="sub" style={{ fontSize: 13, fontFamily: 'var(--font)' }}>{unit(l.period)}</span></b>
            <span style={{ fontSize: 14 }}>{facts(l, lu) || KIND_LABEL[l.kind]}</span>
            <span className="sub small" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{l.title} · {l.sector}</span>
          </span>
          <Icon name="chevron" size={18} />
        </button>
      </div>}
    </div>
  );
}
