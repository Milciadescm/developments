// MapLibre loads its background worker from a file next to its own script; Next.js renames bundled
// scripts, so we serve the worker ourselves at /map/maplibre-gl-worker.mjs (same version as the library).
import { copyFileSync, mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
const dist = dirname(createRequire(import.meta.url).resolve('maplibre-gl/package.json')) + '/dist';
mkdirSync('public/map', { recursive: true });
copyFileSync(join(dist, 'maplibre-gl-worker.mjs'), 'public/map/maplibre-gl-worker.mjs');
console.log('[map-worker] copied');
