/* Shared building blocks of the interactive maps: a base map that works offline,
   English number formats, legend, search, mobile layout. */
const Ash = (() => {
  const num = (x, n = 1) => x.toLocaleString("en-GB", { minimumFractionDigits: n, maximumFractionDigits: n });

  // Vector base layer (départements) under the tiles: without a network, France is still drawn.
  // With a network, the Esri basemap covers it and its place names are drawn above the data.
  function map(id, outlines, attribution) {
    const c = L.map(id, { preferCanvas: true, zoomControl: false, minZoom: innerWidth > 820 ? 5 : 4, maxZoom: 14,
      zoomSnap: 0.25 });
    L.control.zoom({ position: "topright", zoomInTitle: "Zoom in", zoomOutTitle: "Zoom out" }).addTo(c);
    c.createPane("base").style.zIndex = 150;
    c.createPane("labels").style.zIndex = 640;
    c.getPane("labels").classList.add("leaflet-etiquettes-pane");
    L.geoJSON(outlines, { pane: "base", interactive: false,
      style: { color: "#C3CBD6", weight: 0.8, fillColor: "#F6F6F2", fillOpacity: 1 } }).addTo(c);
    const opt = { maxNativeZoom: 16, maxZoom: 19 };
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
      { ...opt, attribution: "&copy; Esri, HERE, Garmin, &copy; OpenStreetMap · " + attribution }).addTo(c);
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
      { ...opt, pane: "labels" }).addTo(c);
    c.viewFrance = () => c.fitBounds([[41.4, -4.9], [51.1, 9.6]], { padding: [14, 14] });
    c.viewFrance();
    // "Overview" button below the zoom control
    const Reset = L.Control.extend({ options: { position: "topright" }, onAdd() {
      const div = L.DomUtil.create("div", "leaflet-bar"), a = L.DomUtil.create("a", "recentrer", div);
      a.href = "#"; a.title = "Back to the whole of France"; a.setAttribute("role", "button");
      a.innerHTML = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#14213A" stroke-width="1.8" stroke-linecap="round"><path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4"/></svg>';
      L.DomEvent.on(a, "click", e => { L.DomEvent.preventDefault(e); c.viewFrance(); });
      L.DomEvent.disableClickPropagation(div); return div; } });
    new Reset().addTo(c);
    new ResizeObserver(() => c.invalidateSize()).observe(document.getElementById(id));
    return c;
  }

  // Legend: colour ramp, breaks between classes (n colours, n-1 breaks), unit and reading direction.
  function legend(el, { colours, breaks, unit, poles, none }) {
    el.innerHTML = `<div class="unite">${unit}</div>
      <div class="rampe">${colours.map(x => `<span style="background:${x}"></span>`).join("")}</div>
      <div class="graduation">${breaks.map((x, i) => `<span style="left:${100 * (i + 1) / colours.length}%">${x}</span>`).join("")}</div>
      ${poles ? `<div class="poles"><span>${poles[0]}</span><span>${poles[1]}</span></div>` : ""}
      ${none ? `<div class="aucune"><i></i>${none}</div>` : ""}`;
  }

  // Search with keyboard suggestions. items: [{name, detail, ...}], pick(item).
  function search(input, box, items, pick) {
    const norm = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[-']/g, " ");
    const index = items.map(e => [norm(e.name), e]);
    let found = [], k = 0;
    const show = () => {
      box.innerHTML = found.map((e, i) =>
        `<button data-i="${i}" class="${i === k ? "choisi" : ""}">${e.name}<span>${e.detail}</span></button>`).join("");
      box.classList.toggle("ouvert", found.length > 0);
      box.querySelectorAll("button").forEach(b => b.onmousedown = ev => { ev.preventDefault(); confirm(found[+b.dataset.i]); });
    };
    const confirm = e => { if (!e) return; input.value = e.name; found = []; show(); input.blur(); pick(e); };
    input.oninput = () => {
      const q = norm(input.value.trim());
      found = q.length < 2 ? [] : index.filter(([n]) => n.startsWith(q))
        .concat(index.filter(([n]) => !n.startsWith(q) && n.includes(q))).slice(0, 7).map(([, e]) => e);
      k = 0; show();
    };
    input.onkeydown = ev => {
      if (ev.key === "ArrowDown") { k = Math.min(k + 1, found.length - 1); show(); ev.preventDefault(); }
      else if (ev.key === "ArrowUp") { k = Math.max(k - 1, 0); show(); ev.preventDefault(); }
      else if (ev.key === "Enter") confirm(found[k]);
      else if (ev.key === "Escape") { found = []; show(); }
    };
    input.onblur = () => setTimeout(() => { found = []; show(); }, 120);
  }

  // Zoom to bounds with no special margin (no panel covers the map any more).
  const goTo = (c, bounds) => c.flyToBounds(bounds, { duration: 0.8, padding: [30, 30], maxZoom: 11 });

  // Group of single-choice buttons.
  function choice(id, callback) {
    const bs = document.querySelectorAll(`#${id} button`);
    bs.forEach(b => b.onclick = () => { bs.forEach(x => x.classList.toggle("actif", x === b));
      b.setAttribute("aria-pressed", "true"); callback(b.dataset.v); });
  }

  return { num, map, legend, search, choice, goTo };
})();
