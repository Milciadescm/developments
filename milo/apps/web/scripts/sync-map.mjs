// Runs before `next build` on Vercel. Makes sure Milo's map file (OpenStreetMap data for the Dominican
// Republic, PMTiles format) is on Vercel Blob, then tells the app where it is.
//
// - Needs BLOB_READ_WRITE_TOKEN, which Vercel adds when the "milo-maps" Blob store is connected to
//   the project. Without it (local builds), it does nothing and the app uses public/maps/milo-rd.pmtiles.
// - The file is made once. Set MAP_REFRESH=1 on a deploy to cut a fresh one from today's
//   Protomaps world build (OpenStreetMap changes every day; a refresh every few months is plenty).
// - Never fails the build: if anything goes wrong it says so and the previous map stays in use.
import { execFileSync } from 'node:child_process';
import { createReadStream, existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const NAME = 'maps/milo-rd.pmtiles';
const BBOX = '-72.01,17.47,-68.32,19.95'; // Dominican Republic
const TOOL = 'https://github.com/protomaps/go-pmtiles/releases/download/v1.31.2/go-pmtiles_1.31.2_Linux_x86_64.tar.gz';

const say = m => console.log('[sync-map] ' + m);
const useUrl = url => { writeFileSync('.env.production.local', `NEXT_PUBLIC_MAP_PMTILES=${url}\n`); say('map at ' + url); };

async function latestBuild() {
  for (let back = 0; back < 10; back++) {
    const d = new Date(Date.now() - back * 86_400_000).toISOString().slice(0, 10).replace(/-/g, '');
    const r = await fetch(`https://build.protomaps.com/${d}.pmtiles`, { method: 'HEAD' });
    if (r.ok) return `https://build.protomaps.com/${d}.pmtiles`;
  }
  throw new Error('no Protomaps build found in the last 10 days');
}

async function main() {
  if (!process.env.BLOB_READ_WRITE_TOKEN) return say('no BLOB_READ_WRITE_TOKEN: using the local map file');
  const { list, put } = await import('@vercel/blob');
  const found = (await list({ prefix: NAME })).blobs.find(b => b.pathname === NAME);
  if (found && !process.env.MAP_REFRESH) return useUrl(found.url);

  const dir = join(tmpdir(), 'milo-map'); mkdirSync(dir, { recursive: true });
  const bin = join(dir, 'pmtiles');
  if (!existsSync(bin)) {
    say('downloading the pmtiles tool');
    const tgz = join(dir, 'pmtiles.tgz');
    writeFileSync(tgz, Buffer.from(await (await fetch(TOOL)).arrayBuffer()));
    execFileSync('tar', ['-xzf', tgz, '-C', dir]);
    execFileSync('mv', [join(dir, 'go-pmtiles'), bin]);
  }
  const src = await latestBuild(), out = join(dir, 'milo-rd.pmtiles');
  say('extracting the Dominican Republic from ' + src);
  execFileSync(bin, ['extract', src, out, '--bbox=' + BBOX, '--maxzoom=15', '--download-threads=8'], { stdio: 'inherit' });
  say(`uploading ${(statSync(out).size / 1e6).toFixed(1)} MB to Vercel Blob`);
  const blob = await put(NAME, createReadStream(out), { access: 'public', addRandomSuffix: false, allowOverwrite: true, multipart: true,
    contentType: 'application/vnd.pmtiles', cacheControlMaxAge: 7 * 86_400 });
  useUrl(blob.url);
}

main().catch(e => say('could not update the map (the app keeps the previous one): ' + (e?.message || e)));
