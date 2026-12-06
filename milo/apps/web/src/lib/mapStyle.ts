// Milo's own map style: OpenStreetMap data for the Dominican Republic (a PMTiles file on Vercel Blob),
// drawn with MapLibre. Calm, iOS-like colors; sector names lead; shops, bus stops and shields are left out.
import { layers, namedFlavor } from '@protomaps/basemaps';
import type { StyleSpecification } from 'maplibre-gl';

export type MapTheme = 'light' | 'dark';

/** Where the map file lives. Set at build time by scripts/sync-map.mjs; a local copy works for development. */
export const MAP_URL = process.env.NEXT_PUBLIC_MAP_PMTILES || '/maps/milo-rd.pmtiles';
export const DR_BOUNDS: [[number, number], [number, number]] = [[-72.3, 17.3], [-68.0, 20.1]];

const LIGHT = {
  background: '#EEF0EC', earth: '#F4F2ED', water: '#A6D3F2', buildings: '#E6E2DB',
  park_a: '#D3EBC6', park_b: '#BFE1AC', wood_a: '#D3EBC6', wood_b: '#BFE1AC', scrub_a: '#DCEBD0', scrub_b: '#CFE5BF',
  sand: '#F3EBD3', beach: '#F6EAC7', hospital: '#F6E3E3', school: '#F2ECDF', industrial: '#E9E9EE', aerodrome: '#E8E8EE',
  pedestrian: '#F1EEE7', zoo: '#D3EBC6', military: '#E8E8EE',
  highway: '#FBD88C', highway_casing_early: '#E9B85A', highway_casing_late: '#E9B85A',
  major: '#FFFFFF', major_casing_early: '#DDD8CE', major_casing_late: '#DDD8CE',
  minor_a: '#FFFFFF', minor_b: '#FFFFFF', minor_casing: '#E4E0D8', minor_service: '#FAF9F6', minor_service_casing: '#E4E0D8',
  link: '#FFFFFF', link_casing: '#DDD8CE', other: '#F7F5F1',
  bridges_highway: '#FBD88C', bridges_major: '#FFFFFF', bridges_minor: '#FFFFFF', bridges_link: '#FFFFFF', bridges_other: '#F7F5F1',
  boundaries: '#B7B3C9', railway: '#C6C3BD',
  roads_label_minor: '#8A8F9A', roads_label_minor_halo: '#FFFFFF', roads_label_major: '#6B7280', roads_label_major_halo: '#FFFFFF',
  ocean_label: '#5B8FB9', subplace_label: '#7A8194', subplace_label_halo: '#F4F2ED', city_label: '#2B3240', city_label_halo: '#FFFFFF',
  state_label: '#9AA0AE', state_label_halo: '#FFFFFF', country_label: '#7A8194',
};
const DARK = {
  background: '#16181D', earth: '#1E2127', water: '#0F2D47', buildings: '#262A31',
  park_a: '#1F3326', park_b: '#21382A', wood_a: '#1F3326', wood_b: '#21382A', scrub_a: '#1F3326', scrub_b: '#21382A',
  sand: '#2A2A25', beach: '#2E2C24', hospital: '#2A2226', school: '#25242A', industrial: '#22252C', aerodrome: '#22252C',
  pedestrian: '#23262C', zoo: '#1F3326', military: '#22252C',
  highway: '#6E5A35', highway_casing_early: '#4A3D25', highway_casing_late: '#4A3D25',
  major: '#3A3F48', major_casing_early: '#2A2E35', major_casing_late: '#2A2E35',
  minor_a: '#30343C', minor_b: '#30343C', minor_casing: '#25282E', minor_service: '#2B2F36', minor_service_casing: '#25282E',
  link: '#3A3F48', link_casing: '#2A2E35', other: '#2B2F36',
  bridges_highway: '#6E5A35', bridges_major: '#3A3F48', bridges_minor: '#30343C', bridges_link: '#3A3F48', bridges_other: '#2B2F36',
  boundaries: '#4B4F63', railway: '#3B3F47',
  roads_label_minor: '#8C93A1', roads_label_minor_halo: '#1E2127', roads_label_major: '#A5ACBA', roads_label_major_halo: '#1E2127',
  ocean_label: '#5D86AD', subplace_label: '#9AA3B6', subplace_label_halo: '#1E2127', city_label: '#E8ECF3', city_label_halo: '#16181D',
  state_label: '#7D8496', state_label_halo: '#16181D', country_label: '#9AA3B6',
};

// Left out on purpose: shop and transit icons, road shields, house numbers, one-way arrows.
const DROP = new Set(['pois', 'roads_shields', 'address_label', 'roads_oneway']);

export function miloStyle(theme: MapTheme = 'light', origin = ''): StyleSpecification {
  const base = namedFlavor(theme === 'dark' ? 'dark' : 'light');
  const flavor = { ...base, ...(theme === 'dark' ? DARK : LIGHT) } as typeof base;
  const url = MAP_URL.startsWith('http') ? MAP_URL : origin + MAP_URL;
  const ls = layers('protomaps', flavor, { lang: 'es' }).filter(l => !DROP.has(l.id)).map(l => {
    // Sectors (Piantini, Naco, Bella Vista) are how Dominicans search: larger, spaced, always shown.
    if (l.id === 'places_subplace' && l.type === 'symbol') {
      return { ...l, layout: { ...l.layout, 'text-font': ['Noto Sans Medium'], 'text-transform': 'uppercase', 'text-letter-spacing': 0.12,
        'text-size': ['interpolate', ['linear'], ['zoom'], 12, 10, 15, 13] }, paint: { ...l.paint, 'text-halo-width': 1.6 } };
    }
    if (l.id === 'places_locality' && l.type === 'symbol') {
      return { ...l, layout: { ...l.layout, 'text-font': ['Noto Sans Medium'] }, paint: { ...l.paint, 'text-halo-width': 2 } };
    }
    if (l.id === 'buildings' && l.type === 'fill') return { ...l, paint: { ...l.paint, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 14, 0, 16, 0.9] } };
    return l;
  });
  return {
    version: 8,
    glyphs: origin + '/map/fonts/{fontstack}/{range}.pbf',
    sources: { protomaps: { type: 'vector', url: 'pmtiles://' + url, attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>' } },
    layers: ls as StyleSpecification['layers'],
  };
}

/** Load MapLibre once, with its worker served by us (see scripts/copy-map-worker.mjs) and the pmtiles protocol. */
let ready: Promise<typeof import('maplibre-gl')> | null = null;
export function loadMapLibre() {
  return ready ??= (async () => {
    const ml = await import('maplibre-gl'), { Protocol } = await import('pmtiles');
    ml.setWorkerUrl(location.origin + '/map/maplibre-gl-worker.mjs');
    ml.addProtocol('pmtiles', new Protocol().tile);
    return ml;
  })();
}
