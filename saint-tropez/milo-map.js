/* Milo Map kit: the Cueto & Co map, taken from Milo (milo/apps/web/src/lib/mapStyle.ts + MapView.tsx).
 * OpenStreetMap data for the Dominican Republic (one PMTiles file), drawn by MapLibre with Milo's calm
 * iOS-like colours, in light ("Estándar") or dark ("Noche"); floating glass buttons for map style, my location
 * and zoom; a pulsing blue "me" dot.
 * Works on top of Leaflet so each project keeps its own pins and logic:
 *   const map = L.map(el); MiloMap.attach(map, { theme: "dark" }); MiloMap.controls(map, { locate: true });
 * If MapLibre can't load (old browser, blocked CDN), it falls back to plain OpenStreetMap tiles. */
(() => {
  const V = { maplibre: "5.24.1", pmtiles: "4.5.0", basemaps: "5.7.2", bridge: "0.1.4" };
  const here = (document.currentScript && document.currentScript.src) || location.href;
  const CFG = Object.assign({
    pmtiles: "https://rxjbnidva5yxv5rn.public.blob.vercel-storage.com/maps/milo-rd.pmtiles", // Milo's DR map file (Vercel Blob)
    glyphs: new URL("map/fonts/{fontstack}/{range}.pbf", here).href.replace("%7Bfontstack%7D", "{fontstack}").replace("%7Brange%7D", "{range}"),
    fallbackTiles: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    libs: [
      `https://cdn.jsdelivr.net/npm/maplibre-gl@${V.maplibre}/dist/maplibre-gl.js`,
      `https://cdn.jsdelivr.net/npm/pmtiles@${V.pmtiles}/dist/pmtiles.js`,
      `https://cdn.jsdelivr.net/npm/@protomaps/basemaps@${V.basemaps}/dist/basemaps.js`,
      `https://cdn.jsdelivr.net/npm/@maplibre/maplibre-gl-leaflet@${V.bridge}/leaflet-maplibre-gl.js`,
    ],
    css: `https://cdn.jsdelivr.net/npm/maplibre-gl@${V.maplibre}/dist/maplibre-gl.css`,
  }, window.MILO_MAP_CONFIG || {});

  const LIGHT = {
    background: "#EEF0EC", earth: "#F4F2ED", water: "#A6D3F2", buildings: "#E6E2DB",
    park_a: "#D3EBC6", park_b: "#BFE1AC", wood_a: "#D3EBC6", wood_b: "#BFE1AC", scrub_a: "#DCEBD0", scrub_b: "#CFE5BF",
    sand: "#F3EBD3", beach: "#F6EAC7", hospital: "#F6E3E3", school: "#F2ECDF", industrial: "#E9E9EE", aerodrome: "#E8E8EE",
    pedestrian: "#F1EEE7", zoo: "#D3EBC6", military: "#E8E8EE",
    highway: "#FBD88C", highway_casing_early: "#E9B85A", highway_casing_late: "#E9B85A",
    major: "#FFFFFF", major_casing_early: "#DDD8CE", major_casing_late: "#DDD8CE",
    minor_a: "#FFFFFF", minor_b: "#FFFFFF", minor_casing: "#E4E0D8", minor_service: "#FAF9F6", minor_service_casing: "#E4E0D8",
    link: "#FFFFFF", link_casing: "#DDD8CE", other: "#F7F5F1",
    bridges_highway: "#FBD88C", bridges_major: "#FFFFFF", bridges_minor: "#FFFFFF", bridges_link: "#FFFFFF", bridges_other: "#F7F5F1",
    boundaries: "#B7B3C9", railway: "#C6C3BD",
    roads_label_minor: "#8A8F9A", roads_label_minor_halo: "#FFFFFF", roads_label_major: "#6B7280", roads_label_major_halo: "#FFFFFF",
    ocean_label: "#5B8FB9", subplace_label: "#7A8194", subplace_label_halo: "#F4F2ED", city_label: "#2B3240", city_label_halo: "#FFFFFF",
    state_label: "#9AA0AE", state_label_halo: "#FFFFFF", country_label: "#7A8194",
  };
  const DARK = {
    background: "#16181D", earth: "#1E2127", water: "#0F2D47", buildings: "#262A31",
    park_a: "#1F3326", park_b: "#21382A", wood_a: "#1F3326", wood_b: "#21382A", scrub_a: "#1F3326", scrub_b: "#21382A",
    sand: "#2A2A25", beach: "#2E2C24", hospital: "#2A2226", school: "#25242A", industrial: "#22252C", aerodrome: "#22252C",
    pedestrian: "#23262C", zoo: "#1F3326", military: "#22252C",
    highway: "#6E5A35", highway_casing_early: "#4A3D25", highway_casing_late: "#4A3D25",
    major: "#3A3F48", major_casing_early: "#2A2E35", major_casing_late: "#2A2E35",
    minor_a: "#30343C", minor_b: "#30343C", minor_casing: "#25282E", minor_service: "#2B2F36", minor_service_casing: "#25282E",
    link: "#3A3F48", link_casing: "#2A2E35", other: "#2B2F36",
    bridges_highway: "#6E5A35", bridges_major: "#3A3F48", bridges_minor: "#30343C", bridges_link: "#3A3F48", bridges_other: "#2B2F36",
    boundaries: "#4B4F63", railway: "#3B3F47",
    roads_label_minor: "#8C93A1", roads_label_minor_halo: "#1E2127", roads_label_major: "#A5ACBA", roads_label_major_halo: "#1E2127",
    ocean_label: "#5D86AD", subplace_label: "#9AA3B6", subplace_label_halo: "#1E2127", city_label: "#E8ECF3", city_label_halo: "#16181D",
    state_label: "#7D8496", state_label_halo: "#16181D", country_label: "#9AA3B6",
  };
  // Left out on purpose: shop and transit icons, road shields, house numbers, one-way arrows.
  const DROP = new Set(["pois", "roads_shields", "address_label", "roads_oneway"]);

  function style(theme) {
    const bm = window.basemaps;
    const flavor = Object.assign({}, bm.namedFlavor(theme === "dark" ? "dark" : "light"), theme === "dark" ? DARK : LIGHT);
    const layers = bm.layers("protomaps", flavor, { lang: "es" }).filter((l) => !DROP.has(l.id)).map((l) => {
      // Sectors (Piantini, Los Corales, Cocotal) are how people give directions here: larger, spaced, always shown.
      if (l.id === "places_subplace" && l.type === "symbol") return Object.assign({}, l, {
        layout: Object.assign({}, l.layout, { "text-font": ["Noto Sans Medium"], "text-transform": "uppercase", "text-letter-spacing": 0.12,
          "text-size": ["interpolate", ["linear"], ["zoom"], 12, 10, 15, 13] }), paint: Object.assign({}, l.paint, { "text-halo-width": 1.6 }) });
      if (l.id === "places_locality" && l.type === "symbol") return Object.assign({}, l, {
        layout: Object.assign({}, l.layout, { "text-font": ["Noto Sans Medium"] }), paint: Object.assign({}, l.paint, { "text-halo-width": 2 }) });
      if (l.id === "buildings" && l.type === "fill") return Object.assign({}, l, { paint: Object.assign({}, l.paint, { "fill-opacity": ["interpolate", ["linear"], ["zoom"], 14, 0, 16, 0.9] }) });
      return l;
    });
    return { version: 8, glyphs: CFG.glyphs,
      sources: { protomaps: { type: "vector", url: "pmtiles://" + CFG.pmtiles, attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>' } },
      layers };
  }

  const script = (src) => new Promise((ok, no) => { const s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = () => no(new Error(src)); document.head.appendChild(s); });
  let ready = null;
  function load() {
    return ready ||= (async () => {
      if (!window.L) throw new Error("Leaflet missing");
      const probe = document.createElement("canvas");
      if (!(probe.getContext("webgl2") || probe.getContext("webgl"))) throw new Error("no WebGL");
      if (!document.querySelector('link[data-milo-map]')) { const c = document.createElement("link"); c.rel = "stylesheet"; c.href = CFG.css; c.dataset.miloMap = ""; document.head.appendChild(c); }
      if (!window.maplibregl) await script(CFG.libs[0]);
      if (!window.pmtiles) await script(CFG.libs[1]);
      if (!window.basemaps) await script(CFG.libs[2]);
      if (!L.maplibreGL) await script(CFG.libs[3]);
      maplibregl.addProtocol("pmtiles", new pmtiles.Protocol().tile);
    })();
  }

  const saved = () => { try { return localStorage.getItem("milo_map_theme"); } catch { return null; } };
  const ICON = {
    layers: "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5", locate: "M12 2v3M12 19v3M2 12h3M19 12h3M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",
    plus: "M12 5v14M5 12h14", minus: "M5 12h14", expand: "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5",
  };
  const svg = (k) => `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICON[k]}"/></svg>`;

  window.MiloMap = {
    config: CFG,
    load,
    style,
    /** Draw Milo's base map under a Leaflet map. Returns { setTheme(t), theme() }. */
    attach(map, opts = {}) {
      const box = map.getContainer();
      let theme = saved() || opts.theme || "light", gl = null, raster = null;
      box.classList.add("milo-map"); box.classList.toggle("mm-dark", theme === "dark");
      const fallback = () => { if (raster) return; raster = L.tileLayer(CFG.fallbackTiles, { maxZoom: 19, className: "mm-raster", attribution: "© OpenStreetMap" }).addTo(map); box.classList.add("mm-fallback"); };
      load().then(() => {
        gl = L.maplibreGL({ style: style(theme), attribution: "", interactive: false }).addTo(map);
        // switch to plain tiles if the map file can't be read
        // if the map file can't be read (offline, blocked), fall back to plain tiles instead of a blank map
        gl.getMaplibreMap().on("error", (e) => {
          if (raster || !(e && (e.sourceId === "protomaps" || /pmtiles|Failed to fetch|NetworkError/i.test(String(e.error && e.error.message))))) return;
          console.warn("[milo-map] map file unavailable, using OpenStreetMap tiles:", e.error && e.error.message); map.removeLayer(gl); gl = null; fallback();
        });
      }).catch((e) => { console.warn("[milo-map] fallback to OpenStreetMap tiles:", e.message); fallback(); });
      const api = {
        theme: () => theme,
        setTheme(t) {
          theme = t; box.classList.toggle("mm-dark", t === "dark");
          try { localStorage.setItem("milo_map_theme", t); } catch {}
          if (gl) gl.getMaplibreMap().setStyle(style(t), { diff: false });
          box.querySelectorAll(".mm-themes button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.t === t)));
        },
      };
      map._milo = api;
      return api;
    },
    /** Milo's floating glass buttons: style picker, my location, recenter and zoom (zoom shows on desktop). */
    controls(map, opts = {}) {
      const box = map.getContainer(), es = (opts.lang || document.documentElement.lang || "es").startsWith("es");
      const T = es ? { layers: "Estilo del mapa", locate: "Mi ubicación", fit: "Ver todo", zin: "Acercar", zout: "Alejar", std: "Estándar", night: "Noche", noloc: "No pudimos obtener su ubicación" }
        : { layers: "Map style", locate: "My location", fit: "Show all", zin: "Zoom in", zout: "Zoom out", std: "Standard", night: "Night", noloc: "We couldn't get your location" };
      const ui = document.createElement("div"); ui.className = "mm-ui";
      ui.innerHTML = `<div class="mm-ctrls"><div class="mm-stack mm-gl">
          <button type="button" data-a="layers" aria-label="${T.layers}" aria-expanded="false">${svg("layers")}</button>
          ${opts.locate !== false ? `<button type="button" data-a="locate" aria-label="${T.locate}">${svg("locate")}</button>` : ""}</div>
          ${opts.fit ? `<button type="button" class="mm-btn mm-gl" data-a="fit" aria-label="${T.fit}">${svg("expand")}</button>` : ""}</div>
        ${opts.zoom !== false ? `<div class="mm-stack mm-gl mm-zoom"><button type="button" data-a="in" aria-label="${T.zin}">${svg("plus")}</button><button type="button" data-a="out" aria-label="${T.zout}">${svg("minus")}</button></div>` : ""}
        <div class="mm-layers mm-gl" role="dialog" aria-label="${T.layers}" hidden><b>${T.layers}</b><div class="mm-themes">
          <button type="button" data-t="light"><span class="mm-sw light"></span>${T.std}</button><button type="button" data-t="dark"><span class="mm-sw dark"></span>${T.night}</button></div></div>
        <span class="mm-toast mm-gl" role="status" hidden></span>`;
      box.appendChild(ui);
      L.DomEvent.disableClickPropagation(ui); L.DomEvent.disableScrollPropagation(ui);
      const panel = ui.querySelector(".mm-layers"), toast = ui.querySelector(".mm-toast");
      const cur = map._milo ? map._milo.theme() : "light";
      ui.querySelectorAll(".mm-themes button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.t === cur)));
      let me = null;
      ui.addEventListener("click", (e) => {
        const b = e.target.closest("button"); if (!b) return;
        if (b.dataset.t) { map._milo && map._milo.setTheme(b.dataset.t); panel.hidden = true; return; }
        const a = b.dataset.a;
        if (a === "layers") { panel.hidden = !panel.hidden; b.setAttribute("aria-expanded", String(!panel.hidden)); }
        if (a === "in") map.zoomIn();
        if (a === "out") map.zoomOut();
        if (a === "fit" && opts.fit) opts.fit();
        if (a === "locate") {
          toast.hidden = true;
          if (!navigator.geolocation) { toast.textContent = T.noloc; toast.hidden = false; return; }
          navigator.geolocation.getCurrentPosition((p) => {
            const ll = [p.coords.latitude, p.coords.longitude];
            if (!me) me = L.marker(ll, { icon: L.divIcon({ className: "mm-me", html: '<span class="mm-me-dot"></span>', iconSize: [18, 18], iconAnchor: [9, 9] }), keyboard: false, interactive: false }).addTo(map);
            else me.setLatLng(ll);
            map.flyTo(ll, Math.max(map.getZoom(), 15), { duration: 0.9 });
            opts.onLocate && opts.onLocate({ lat: ll[0], lng: ll[1] });
          }, () => { toast.textContent = T.noloc; toast.hidden = false; setTimeout(() => (toast.hidden = true), 3500); }, { enableHighAccuracy: true, timeout: 8000 });
        }
      });
      return ui;
    },
  };
})();
