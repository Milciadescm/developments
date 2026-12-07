'use client';
// One interface, two backends: the live Supabase project, or the demo inventory kept in this browser.
import { createClient, type SupabaseClient } from '@supabase/supabase-js';
import { DEMO_LISTINGS, demoFinancials } from './demo';
import { SHOWCASE } from './showcase';
import { MODE_KINDS, pnl } from './format';
import type { Promo, Draft, FinancialYear, Kind, Listing, ListingPatch, ListingStats, LoiFinancing, Mode, MyListing, PartnerKind, PartnerStatus, StatEvent, Teaser, User } from './types';

export const IS_DEMO = process.env.NEXT_PUBLIC_DEMO === '1' || !process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

export interface Backend {
  demo: boolean;
  currentUser(): Promise<User | null>;
  signIn(email: string, password: string): Promise<void>;
  signUp(name: string, email: string, password: string, phone?: string): Promise<void>;
  signOut(): Promise<void>;
  search(mode: Mode, q?: string): Promise<Listing[]>;
  listing(id: string): Promise<Listing | null>;
  teaser(id: string): Promise<Teaser | null>;
  financials(id: string): Promise<FinancialYear[] | null>; // null = NDA not signed
  signNda(id: string): Promise<void>;
  favorites(): Promise<string[]>;
  toggleFavorite(id: string, on: boolean): Promise<void>;
  inquire(id: string, body: string): Promise<void>;
  requestTour(id: string, slots: Date[], virtual: boolean): Promise<void>;
  letterOfIntent(id: string, price: number, financing: LoiFinancing, ddDays: number, earnestPct: number, conditions: string): Promise<void>;
  myListings(): Promise<MyListing[]>;
  myListing(id: string): Promise<MyListing | null>;
  uploadListingDoc(id: string, docType: string, file: File): Promise<void>;
  setPromotions(id: string, promos: Promo[]): Promise<void>;
  publish(d: Draft): Promise<string>;
  /** Keep the listing private as a draft; publish later from the editor. */
  saveDraft(d: Draft): Promise<string>;
  /** Owners edit any of their listings, whatever its state. New photo files are added after the kept ones. */
  updateListing(id: string, patch: ListingPatch, newPhotos?: File[]): Promise<void>;
  submitDraft(id: string): Promise<void>;
  setPaused(id: string, paused: boolean): Promise<void>;
  partnerStatus(): Promise<Record<PartnerKind, PartnerStatus>>;
  applyAsPartner(kind: PartnerKind, plan: string, details: Record<string, unknown>): Promise<void>;
  /** Demo only: play Milo's review desk so the owner can see the next steps. */
  simulateReview?(id: string): Promise<void>;
}

// ---------------------------------------------------------------- errors in plain Spanish
const ERR: Record<string, string> = {
  not_authenticated: 'Entra a tu cuenta para continuar.',
  'Invalid login credentials': 'Correo o contraseña incorrectos.',
  missing_terms: 'Faltan términos obligatorios',
  zones_required: 'Elige al menos una zona donde trabajas.',
  lender_details_required: 'Escribe el nombre legal y el monto máximo que prestas.',
  application_already_open: 'Ya tienes una solicitud abierta. Te escribimos al revisarla.',
  already_partner: 'Ya estás aprobado.',
  customer_account_required: 'Primero completa tu cuenta de cliente.',
  five_photos_required: 'Sube al menos 5 fotos.',
  location_required: 'Indica el sector y la ubicación en el mapa.',
  financials_required: 'Agrega al menos un año completo de ingresos y gastos.',
  sworn_statement_required: 'Acepta la declaración jurada.',
  storage_full: 'Este navegador no tiene espacio para más fotos en el modo demostración. Quita alguna o usa fotos más livianas.',
  listing_needs_review: 'Este anuncio vuelve a publicarse cuando envíes los cambios a revisión.',
  review_is_set_by_milo: 'Solo el equipo de Milo cambia el estado de la revisión.',
};
export const plain = (e: unknown) => {
  const m = e instanceof Error ? e.message : String((e as { message?: string })?.message ?? e);
  const k = Object.keys(ERR).find(x => m.startsWith(x));
  return k ? ERR[k] + (m.includes(':') && k === 'missing_terms' ? ': ' + m.split(':')[1] : '') : m;
};

// ---------------------------------------------------------------- demo backend (localStorage)
const store = {
  get<T>(k: string, d: T): T { if (typeof window === 'undefined') return d; try { return JSON.parse(localStorage.getItem('milo.' + k) || '') as T; } catch { return d; } },
  set(k: string, v: unknown) { localStorage.setItem('milo.' + k, JSON.stringify(v)); },
};
const wait = (ms = 250) => new Promise(r => setTimeout(r, ms));
const keep = (k: string, v: unknown) => { try { store.set(k, v); } catch { throw new Error('storage_full'); } };

/** Photos, shrunk to fit this browser's storage (demo only; the live app uploads the originals). */
async function toDataUrls(files: File[]): Promise<string[]> {
  const one = (f: File) => new Promise<string>((ok, bad) => {
    const img = new Image(), url = URL.createObjectURL(f);
    img.onload = () => {
      const k = Math.min(1, 1280 / Math.max(img.width, img.height)), c = document.createElement('canvas');
      c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
      c.getContext('2d')!.drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url); ok(c.toDataURL('image/jpeg', 0.78));
    };
    img.onerror = () => { URL.revokeObjectURL(url); bad(new Error('No pudimos leer una de las fotos.')); };
    img.src = url;
  });
  return Promise.all(files.map(one));
}

// Showcase listings (real owners' listings Milo hosts), with this browser's owner edits applied.
// In demo mode the signed-in demo account manages them, so the owner can try every edit.
type Edit = ListingPatch & { paused?: boolean; review?: MyListing['review'] };
const isShowcase = (id: string) => SHOWCASE.some(l => l.id === id);
const showcase = (): MyListing[] => {
  const all = store.get<Record<string, Edit>>('edits', {});
  return SHOWCASE.map(l => {
    const { paused, review, type, ...p } = all[l.id] || {};
    return { ...l, ...p, attributes: type ? { ...l.attributes, type } : l.attributes, review: review || 'approved', live: !paused, paused: !!paused,
      docs: [], capacity: 'owner' as const };
  });
};
// Title, description, price and location are what Milo re-checks after an edit (as the database does).
const reviewedFields = (l: Listing) => JSON.stringify([l.title, l.description, l.price, l.currency, l.sector, l.lat, l.lng]);
const applyPatch = <T extends Listing>(l: T, { type, ...p }: ListingPatch): T => ({ ...l, ...p, attributes: type ? { ...l.attributes, type } : l.attributes });

function demoTeaser(l: Listing): Teaser | null {
  if (l.kind !== 'business_sale') return null;
  const ys = demoFinancials(l), cur = ys[ys.length - 1], prev = ys[ys.length - 2], p = pnl(cur);
  return { fiscalYear: cur.year, yearsReported: ys.length, currency: 'USD', askingPrice: l.price, revenue: cur.revenue, cashFlow: p.sde, ebitda: p.ebitda,
    priceToCashFlow: +(l.price / p.sde).toFixed(2), priceToRevenue: +(l.price / cur.revenue).toFixed(2), growthPct: +((cur.revenue / prev.revenue - 1) * 100).toFixed(1) };
}

const demo: Backend = {
  demo: true,
  async currentUser() { return store.get<User | null>('user', null); },
  async signIn(email) { await wait(); store.set('user', { id: 'demo-user', name: email.split('@')[0] || 'Cliente', email, demo: true }); },
  async signUp(name, email) { await wait(); store.set('user', { id: 'demo-user', name, email, demo: true }); },
  async signOut() { localStorage.removeItem('milo.user'); },
  async search(mode, q) {
    const kinds = MODE_KINDS[mode], s = (q || '').toLowerCase();
    const mine = store.get<MyListing[]>('published', []).filter(l => l.live !== false && l.review !== 'changes_requested' && l.review !== 'draft');
    return (showcase().filter(l => l.live) as Listing[]).concat(DEMO_LISTINGS, mine).filter(l => kinds.includes(l.kind) && (!s || (l.title + ' ' + l.sector + ' ' + l.city).toLowerCase().includes(s)));
  },
  async listing(id) { return showcase().find(l => l.id === id) || DEMO_LISTINGS.find(l => l.id === id) || store.get<Listing[]>('published', []).find(l => l.id === id) || null; },
  async teaser(id) { const l = DEMO_LISTINGS.find(x => x.id === id); return l ? demoTeaser(l) : null; },
  async financials(id) { const l = DEMO_LISTINGS.find(x => x.id === id); return l && store.get<string[]>('ndas', []).includes(id) ? demoFinancials(l) : null; },
  async signNda(id) { if (!store.get('user', null)) throw new Error('not_authenticated'); await wait(); store.set('ndas', [...new Set([...store.get<string[]>('ndas', []), id])]); },
  async favorites() { return store.get<string[]>('favs', []); },
  async toggleFavorite(id, on) { const f = store.get<string[]>('favs', []).filter(x => x !== id); store.set('favs', on ? [...f, id] : f); },
  async inquire() { if (!store.get('user', null)) throw new Error('not_authenticated'); await wait(); },
  async requestTour() { if (!store.get('user', null)) throw new Error('not_authenticated'); await wait(); },
  async letterOfIntent() { if (!store.get('user', null)) throw new Error('not_authenticated'); await wait(); },
  async myListings() {
    if (!store.get('user', null)) return [];
    return store.get<MyListing[]>('published', []).map(l => ({ ...l, docs: l.docs || [] })).reverse().concat(showcase());
  },
  async myListing(id) {
    if (isShowcase(id)) return store.get('user', null) ? showcase().find(l => l.id === id) || null : null;
    const l = store.get<MyListing[]>('published', []).find(x => x.id === id); return l ? { ...l, docs: l.docs || [] } : null;
  },
  async updateListing(id, patch, newPhotos = []) {
    if (!store.get('user', null)) throw new Error('not_authenticated');
    await wait(350);
    const added = newPhotos.length ? await toDataUrls(newPhotos) : [];
    const p: ListingPatch = added.length ? { ...patch, photos: [...(patch.photos ?? []), ...added] } : patch;
    if (isShowcase(id)) {
      const cur = showcase().find(l => l.id === id)!, all = store.get<Record<string, Edit>>('edits', {});
      const next: Edit = { ...all[id], ...p };
      if (cur.review === 'approved' && reviewedFields(cur) !== reviewedFields(applyPatch(cur, p))) next.review = 'in_review';
      return keep('edits', { ...all, [id]: next });
    }
    keep('published', store.get<MyListing[]>('published', []).map(l => {
      if (l.id !== id) return l;
      const n = applyPatch(l, p);
      return l.review === 'approved' && reviewedFields(l) !== reviewedFields(n) ? { ...n, review: 'in_review' as const } : n;
    }));
  },
  async setPaused(id, paused) {
    await wait();
    if (isShowcase(id)) { const all = store.get<Record<string, Edit>>('edits', {}); return keep('edits', { ...all, [id]: { ...all[id], paused } }); }
    store.set('published', store.get<MyListing[]>('published', []).map(l => {
      if (l.id !== id) return l;
      if (!paused && !['in_review', 'approved'].includes(l.review)) throw new Error('listing_needs_review');
      return { ...l, live: !paused, paused };
    }));
  },
  async submitDraft(id) {
    await wait(500);
    store.set('published', store.get<MyListing[]>('published', []).map(l => l.id !== id ? l
      : { ...l, review: 'in_review' as const, live: true, paused: false, reviewNotes: undefined, submittedAt: new Date().toISOString() }));
  },
  async saveDraft(d) { return demoSave(d, true); },
  async uploadListingDoc(id, docType) {
    await wait(400);
    store.set('published', store.get<MyListing[]>('published', []).map(l => l.id !== id ? l
      : { ...l, docs: [...(l.docs || []).filter(d => d.type !== docType), { type: docType, status: 'pending' as const }] }));
  },
  async setPromotions(id, promos) {
    await wait();
    const today = new Date().toISOString().slice(0, 10);
    store.set('published', store.get<MyListing[]>('published', []).map(l => l.id !== id ? l
      : { ...l, promos: promos.map(p => ({ ...p, since: (l.promos || []).find(x => x.code === p.code)?.since || today })) }));
  },
  async simulateReview(id) {
    await wait(600);
    store.set('published', store.get<MyListing[]>('published', []).map(l => {
      if (l.id !== id) return l;
      if (l.review !== 'approved') return { ...l, review: 'approved' as const };
      const docs = (l.docs || []).map(d => ({ ...d, status: 'verified' as const }));
      return { ...l, docs, titleVerified: docs.some(d => d.type === 'certificado_titulo') };
    }));
  },
  async partnerStatus() {
    const a = store.get<Record<string, PartnerStatus>>('partners', {});
    return { agent: a.agent || { status: 'available' }, lender: a.lender || { status: 'available' } };
  },
  async publish(d) { return demoSave(d, false); },
  async applyAsPartner(kind, plan, details) {
    if (!store.get('user', null)) throw new Error('not_authenticated');
    if (kind === 'agent' && !(details.zones as string[] | undefined)?.length) throw new Error('zones_required');
    if (kind === 'lender' && (!String(details.legal_name || '').trim() || !(Number(details.max_amount) > 0))) throw new Error('lender_details_required');
    await wait();
    store.set('partners', { ...store.get('partners', {}), [kind]: { status: 'submitted', plan, premium: !!details.premium } });
  },
};

async function demoSave(d: Draft, draft: boolean): Promise<string> {
  if (!store.get('user', null)) throw new Error('not_authenticated');
  await wait(500);
  const id = 'mine-' + Date.now(), today = new Date().toISOString();
  let photos: string[] = [];
  try { photos = d.photos.length ? await toDataUrls(d.photos.slice(0, 12)) : []; } catch { photos = []; }
  const l: MyListing = {
    id, kind: draftKind(d), title: d.title, description: d.description, price: d.price, currency: d.currency, period: draftPeriod(d),
    beds: d.beds, baths: d.baths, area: d.area, parking: d.parking, sector: d.sector, city: d.city, lat: d.lat, lng: d.lng,
    attributes: { type: d.type, ...d.terms }, titleVerified: false, photos, demo: false, review: draft ? 'draft' : 'in_review',
    submittedAt: draft ? undefined : today, capacity: d.capacity, docs: [], live: !draft,
    promos: d.promos.map(p => ({ ...p, since: today.slice(0, 10) })),
  };
  const all = store.get<MyListing[]>('published', []);
  try { keep('published', [...all, l]); } catch { keep('published', [...all, { ...l, photos: [] }]); }
  return id;
}

export const draftKind = (d: Draft): Kind =>
  d.purpose === 'sale' ? 'sale' : d.purpose === 'rent' ? 'long_term_rent' : d.purpose === 'short' ? 'short_term_rent'
    : d.purpose === 'business' ? 'business_sale' : d.commercialMode === 'sale' ? 'commercial_sale' : 'commercial_rent';
export const draftPeriod = (d: Draft) => { const k = draftKind(d); return k === 'long_term_rent' || k === 'commercial_rent' ? 'month' as const : k === 'short_term_rent' ? 'night' as const : 'total' as const; };

// ---------------------------------------------------------------- Supabase backend
let client: SupabaseClient | null = null;
const sb = () => (client ??= createClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!));
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const must = <T,>(r: { data: T; error: { message: string } | null } | { data: any; error: any }): NonNullable<T> => { if (r.error) throw new Error(r.error.message); return r.data as NonNullable<T>; };

type Row = {
  id: string; kind: Kind; title: string; description: string; price: number; currency: 'USD' | 'DOP'; price_period: Listing['period'];
  bedrooms: number | null; bathrooms: number | null; area_m2: number | null; parking: number | null; sector: string | null; city: string | null;
  lat: number | null; lng: number | null; attributes: Record<string, unknown>; title_verified_at: string | null; review_status?: string;
  listing_media?: { storage_path: string; position: number; kind: string }[]; select_collection?: { segment: Listing['select'] } | null;
  status?: string; promotions?: Promo[] | null;
  review_notes?: string | null; submitted_at?: string | null; publisher_capacity?: MyListing['capacity'] | null;
  verification_documents?: { doc_type: string; status: MyListing['docs'][number]['status'] }[];
};
const COLS = 'id, kind, title, description, price, currency, price_period, bedrooms, bathrooms, area_m2, parking, sector, city, lat, lng, attributes, title_verified_at, review_status, status, promotions, listing_media(storage_path, position, kind)';
const MINE = COLS + ', review_notes, submitted_at, publisher_capacity, verification_documents(doc_type, status)';
const mediaUrl = (p: string) => sb().storage.from('listing-media').getPublicUrl(p).data.publicUrl;
const toListing = (r: Row): Listing => ({
  id: r.id, kind: r.kind, title: r.title, description: r.description, price: Number(r.price), currency: r.currency, period: r.price_period,
  beds: r.bedrooms, baths: r.bathrooms == null ? null : Number(r.bathrooms), area: r.area_m2 == null ? null : Number(r.area_m2), parking: r.parking,
  sector: r.sector || '', city: r.city || '', lat: r.lat, lng: r.lng, attributes: r.attributes || {}, titleVerified: !!r.title_verified_at,
  photos: (r.listing_media || []).filter(m => m.kind === 'photo').sort((a, b) => a.position - b.position).map(m => mediaUrl(m.storage_path)),
  select: r.select_collection?.segment ?? undefined, promos: r.promotions || [],
  highlights: Array.isArray(r.attributes?.highlights) ? (r.attributes.highlights as string[]) : undefined,
});
const mediaPath = (url: string) => decodeURIComponent(url.split('/object/public/listing-media/')[1] || '');
async function uploadPhotos(listingId: string, files: File[], from: number) {
  for (let i = 0; i < files.length; i++) {
    const f = files[i], path = `listings/${listingId}/${Date.now()}-${from + i + 1}-${f.name.replace(/[^\w.-]/g, '_')}`;
    must(await sb().storage.from('listing-media').upload(path, f, { upsert: false }));
    must(await sb().from('listing_media').insert({ listing_id: listingId, storage_path: path, position: from + i + 1 }));
  }
}
async function insertListing(d: Draft, u: string): Promise<string> {
  const homeish = d.purpose === 'sale' || d.purpose === 'rent' || d.purpose === 'short';
  const row = must(await sb().from('listings').insert({
    kind: draftKind(d), owner_id: d.capacity === 'authorized_agent' ? null : u, listing_agent_id: d.capacity === 'authorized_agent' ? u : null, created_by: u,
    title: d.title, description: d.description, price: d.price, currency: d.currency, price_period: draftPeriod(d),
    bedrooms: homeish ? d.beds : null, bathrooms: homeish ? d.baths : null,
    area_m2: d.area || null, parking: d.parking, sector: d.sector, city: d.city, lat: d.lat, lng: d.lng,
    // the draft keeps its terms and capacity so it can be submitted later from the editor
    attributes: { type: d.type, year: d.year, street_private: d.street, draft_terms: d.terms, draft_capacity: d.capacity, draft_promos: d.promos },
  }).select('id').single()) as { id: string };
  await uploadPhotos(row.id, d.photos, 0);
  if (d.financials) {
    const f = d.financials;
    must(await sb().from('business_financials').insert({ listing_id: row.id, fiscal_year: f.year, months: f.months, revenue: f.revenue, cogs: f.cogs, payroll: f.payroll,
      rent: f.rent, utilities: f.utilities, marketing: f.marketing, other_opex: f.otherOpex, owner_comp: f.ownerComp, addbacks: f.addbacks }));
  }
  return row.id;
}
const toMine = (r: Row): MyListing => ({ ...toListing(r), live: r.status === 'active' || r.status === 'under_offer',
  paused: r.status === 'paused' && (r.review_status === 'in_review' || r.review_status === 'approved'), review: (r.review_status || 'draft') as MyListing['review'], reviewNotes: r.review_notes || undefined,
  submittedAt: r.submitted_at || undefined, capacity: r.publisher_capacity || undefined,
  docs: (r.verification_documents || []).map(d => ({ type: d.doc_type, status: d.status })) });
const uid = async () => { const u = (await sb().auth.getUser()).data.user; if (!u) throw new Error('not_authenticated'); return u.id; };

const live: Backend = {
  demo: false,
  async currentUser() {
    const u = (await sb().auth.getUser()).data.user;
    if (!u) return null;
    const p = await sb().from('profiles').select('full_name').eq('id', u.id).maybeSingle();
    return { id: u.id, email: u.email || '', name: p.data?.full_name || u.email || '' };
  },
  async signIn(email, password) { must(await sb().auth.signInWithPassword({ email, password })); },
  async signUp(name, email, password, phone) {
    const r = must(await sb().auth.signUp({ email, password, options: { data: { full_name: name } } }));
    if (r.session) must(await sb().rpc('register_customer', { p_full_name: name, p_email: email, p_phone: phone || null }));
    else throw new Error('Te enviamos un correo para confirmar tu cuenta. Ábrelo y vuelve a entrar.');
  },
  async signOut() { await sb().auth.signOut(); },
  async search(mode, q) {
    let qb = sb().from('listings').select(COLS + (mode === 'select' ? ', select_collection!inner(segment)' : '')).in('kind', MODE_KINDS[mode])
      .in('status', ['active', 'under_offer']).order('published_at', { ascending: false }).limit(200);
    if (q) qb = qb.textSearch('search', q, { type: 'websearch', config: 'spanish' });
    return (must(await qb) as unknown as Row[]).map(toListing);
  },
  async listing(id) { const r = must(await sb().from('listings').select(COLS).eq('id', id).maybeSingle()) as unknown as Row | null; return r ? toListing(r) : null; },
  async teaser(id) {
    const t = (must(await sb().rpc('business_teaser', { p_listing: id })) as Record<string, number>[])[0];
    return t ? { fiscalYear: t.fiscal_year, yearsReported: t.years_reported, currency: 'USD', askingPrice: +t.asking_price, revenue: +t.revenue, cashFlow: +t.cash_flow,
      ebitda: +t.ebitda, priceToCashFlow: t.price_to_cash_flow, priceToRevenue: t.price_to_revenue, growthPct: t.revenue_growth_pct } : null;
  },
  async financials(id) {
    if (!(await sb().auth.getUser()).data.user) return null;
    const rows = must(await sb().from('business_financials').select('*').eq('listing_id', id).order('fiscal_year')) as Record<string, number & string>[];
    if (!rows.length) return null;
    return rows.map(r => ({ year: r.fiscal_year, months: r.months, source: r.source as FinancialYear['source'], revenue: +r.revenue, cogs: +r.cogs, payroll: +r.payroll,
      rent: +r.rent, utilities: +r.utilities, marketing: +r.marketing, otherOpex: +r.other_opex, ownerComp: +r.owner_comp, addbacks: +r.addbacks,
      depreciation: +r.depreciation, interest: +r.interest, incomeTax: +r.income_tax }));
  },
  async signNda(id) { await uid(); must(await sb().rpc('sign_nda', { p_listing: id })); },
  async favorites() {
    const u = (await sb().auth.getUser()).data.user; if (!u) return [];
    return (must(await sb().from('favorites').select('listing_id').eq('user_id', u.id)) as { listing_id: string }[]).map(r => r.listing_id);
  },
  async toggleFavorite(id, on) {
    const u = await uid();
    must(on ? await sb().from('favorites').insert({ user_id: u, listing_id: id }) : await sb().from('favorites').delete().eq('user_id', u).eq('listing_id', id));
  },
  async inquire(id, body) {
    await uid();
    must(await sb().rpc('accept_brokerage_agreement', { p_side: 'buyer', p_listing: id }));
    must(await sb().rpc('create_inquiry', { p_listing: id, p_subject: 'Consulta', p_body: body }));
  },
  async requestTour(id, slots, virtual) {
    await uid();
    must(await sb().rpc('accept_brokerage_agreement', { p_side: 'buyer', p_listing: id }));
    must(await sb().rpc('request_tour', { p_listing: id, p_slots: slots.map(s => s.toISOString()), p_virtual: virtual }));
  },
  async letterOfIntent(id, price, financing, dd, earnest, conditions) {
    await uid();
    must(await sb().rpc('accept_brokerage_agreement', { p_side: 'buyer', p_listing: id }));
    must(await sb().rpc('submit_letter_of_intent', { p_listing: id, p_price: price, p_financing: financing, p_due_diligence_days: dd, p_earnest_pct: earnest, p_conditions: conditions || null }));
  },
  async myListings() {
    const u = await uid();
    return (must(await sb().from('listings').select(MINE).eq('created_by', u).order('created_at', { ascending: false })) as unknown as Row[]).map(toMine);
  },
  async myListing(id) {
    await uid();
    const r = must(await sb().from('listings').select(MINE).eq('id', id).maybeSingle()) as unknown as Row | null;
    return r ? toMine(r) : null;
  },
  async uploadListingDoc(id, docType, file) {
    const u = await uid(), path = `listings/${id}/${docType}-${Date.now()}-${file.name.replace(/[^\w.-]/g, '_')}`;
    must(await sb().storage.from('verification').upload(path, file, { upsert: false }));
    must(await sb().from('verification_documents').insert({ user_id: u, listing_id: id, doc_type: docType, storage_path: path }));
  },
  async partnerStatus() {
    await uid();
    const st = must(await sb().rpc('my_partner_status')) as { kind: PartnerKind; status: PartnerStatus['status']; fee_plan: string | null; review_notes: string | null }[];
    const apps = must(await sb().from('partner_applications').select('kind, premium').order('created_at', { ascending: false })) as { kind: PartnerKind; premium: boolean }[];
    const one = (k: PartnerKind): PartnerStatus => { const s = st.find(x => x.kind === k); return { status: s?.status || 'available', plan: s?.fee_plan || undefined,
      premium: apps.find(a => a.kind === k)?.premium, notes: s?.review_notes || undefined }; };
    return { agent: one('agent'), lender: one('lender') };
  },
  async publish(d) {
    const u = await uid(), id = await insertListing(d, u);
    must(await sb().rpc('submit_listing', { p_listing: id, p_capacity: d.capacity, p_terms: d.terms, p_sworn: d.sworn }));
    if (d.promos.length) must(await sb().rpc('set_listing_promotions', { p_listing: id, p_promotions: d.promos }));
    return id;
  },
  async saveDraft(d) { return insertListing(d, await uid()); },
  async submitDraft(id) {
    await uid();
    const r = must(await sb().from('listings').select('attributes').eq('id', id).single()) as { attributes: Record<string, unknown> };
    const a = r.attributes || {};
    must(await sb().rpc('submit_listing', { p_listing: id, p_capacity: a.draft_capacity || 'owner', p_terms: a.draft_terms || {}, p_sworn: true }));
    const promos = a.draft_promos as Promo[] | undefined;
    if (promos?.length) must(await sb().rpc('set_listing_promotions', { p_listing: id, p_promotions: promos }));
  },
  async updateListing(id, patch, newPhotos = []) {
    await uid();
    const cols: Record<string, unknown> = {};
    const map: [keyof ListingPatch, string][] = [['title', 'title'], ['description', 'description'], ['price', 'price'], ['currency', 'currency'], ['beds', 'bedrooms'],
      ['baths', 'bathrooms'], ['area', 'area_m2'], ['parking', 'parking'], ['sector', 'sector'], ['city', 'city'], ['lat', 'lat'], ['lng', 'lng']];
    for (const [k, c] of map) if (patch[k] !== undefined) cols[c] = patch[k];
    if (patch.type !== undefined || patch.highlights !== undefined) {
      const cur = must(await sb().from('listings').select('attributes').eq('id', id).single()) as { attributes: Record<string, unknown> };
      cols.attributes = { ...cur.attributes, ...(patch.type !== undefined ? { type: patch.type } : {}), ...(patch.highlights !== undefined ? { highlights: patch.highlights } : {}) };
    }
    if (Object.keys(cols).length) must(await sb().from('listings').update(cols).eq('id', id));
    if (patch.photos) {
      const kept = patch.photos.map(mediaPath).filter(Boolean);
      const rows = must(await sb().from('listing_media').select('id, storage_path').eq('listing_id', id).eq('kind', 'photo')) as { id: string; storage_path: string }[];
      for (const r of rows) {
        const at = kept.indexOf(r.storage_path);
        must(at < 0 ? await sb().from('listing_media').delete().eq('id', r.id) : await sb().from('listing_media').update({ position: at + 1 }).eq('id', r.id));
      }
    }
    if (newPhotos.length) await uploadPhotos(id, newPhotos, (patch.photos?.length ?? 0));
  },
  async setPaused(id, paused) { await uid(); must(await sb().from('listings').update({ status: paused ? 'paused' : 'active' }).eq('id', id)); },
  async setPromotions(id, promos) {
    await uid();
    must(await sb().rpc('set_listing_promotions', { p_listing: id, p_promotions: promos.map(({ code, pct }) => ({ code, pct })) }));
  },
  async applyAsPartner(kind, plan, details) { must(await sb().rpc('apply_as_partner', { p_kind: kind, p_fee_plan: plan, p_details: details, p_accept_fee_terms: true })); },
};

export const backend: Backend = IS_DEMO ? demo : live;

// ---------------------------------------------------------------- listing stats (views, saves, shares, contacts)
// Recorded in the Milo database even in demo mode, when its public key is configured. The visitor id is a
// random token kept in this browser: no name, email or IP (Ley 172-13). Without the key, counts stay local.
const STATS = !!(process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY);
function visitor() {
  let v = localStorage.getItem('milo.visitor');
  if (!v) {
    v = btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(16)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    localStorage.setItem('milo.visitor', v);
  }
  return v;
}
const today = () => new Date(Date.now() - 4 * 3600e3).toISOString().slice(0, 10); // Santo Domingo time (UTC−4)
type LocalStats = Record<string, { views: number; saves: number; shares: number; contacts: number; days: Record<string, number> }>;

export function track(ref: string, kind: StatEvent) {
  if (typeof window === 'undefined') return;
  try {
    if (kind === 'view') { const k = 'milo.viewed.' + ref + '.' + today(); if (sessionStorage.getItem(k)) return; sessionStorage.setItem(k, '1'); }
    if (STATS) { sb().rpc('track_listing_event', { p_ref: ref, p_kind: kind, p_visitor: visitor() }).then(() => {}, () => {}); return; }
    const all = store.get<LocalStats>('stats', {}), s = all[ref] || { views: 0, saves: 0, shares: 0, contacts: 0, days: {} };
    if (kind === 'view') { s.views++; s.days[today()] = (s.days[today()] || 0) + 1; }
    else if (kind === 'save') s.saves++; else if (kind === 'unsave') s.saves = Math.max(0, s.saves - 1);
    else if (kind === 'share') s.shares++; else s.contacts++;
    store.set('stats', { ...all, [ref]: s });
  } catch { /* stats never get in the way */ }
}

export async function listingStats(ref: string): Promise<ListingStats | null> {
  if (STATS) {
    const r = await sb().rpc('listing_stats', { p_ref: ref });
    if (r.error || !r.data) return null;
    const d = r.data as { views: number; visitors: number; saves: number; shares: number; contacts: number; views_7d: number; days: { day: string; views: number }[] };
    return { views: d.views, visitors: d.visitors, saves: d.saves, shares: d.shares, contacts: d.contacts, views7d: d.views_7d, days: d.days };
  }
  const s = store.get<LocalStats>('stats', {})[ref] || { views: 0, saves: 0, shares: 0, contacts: 0, days: {} };
  const days = Array.from({ length: 14 }, (_, i) => { const d = new Date(Date.now() - 4 * 3600e3 - (13 - i) * 864e5).toISOString().slice(0, 10); return { day: d, views: s.days[d] || 0 }; });
  return { views: s.views, visitors: s.views, saves: s.saves, shares: s.shares, contacts: s.contacts, views7d: days.slice(7).reduce((a, d) => a + d.views, 0), days, local: true };
}
