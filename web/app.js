// DNAREADER-Oberfläche. Kein Framework, keine externen Ressourcen.

// icon und tint: Symbol und Farbe in der Seitenleiste (wie in den macOS-Systemeinstellungen)
const ROUTES = [
  { id: "uebersicht", label: "Übersicht", icon: "house", tint: "#636366" },
  { id: "gesundheit", label: "Gesundheit", category: "gesundheit", icon: "heart", tint: "#ff375f",
    lead: "Anlageträger-Status und Varianten mit belegtem Einfluss auf Krankheitsrisiken." },
  { id: "pharma", label: "Medikamente", category: "pharma", icon: "pill", tint: "#30b158",
    lead: "Wie dein Körper bestimmte Wirkstoffe verstoffwechselt (Pharmakogenetik nach CPIC)." },
  { id: "merkmale", label: "Merkmale", category: "merkmale", icon: "sparkles", tint: "#af52de",
    lead: "Körperliche Merkmale, Geschmack, Stoffwechsel-Eigenheiten." },
  { id: "messwerte", label: "Eigene Messwerte", icon: "gauge", tint: "#ff9500" },
  { id: "abstammung", label: "Abstammung", icon: "globe", tint: "#0a84ff" },
  { id: "verwandtschaft", label: "Verwandtschaft", icon: "people", tint: "#30b0c7" },
  { id: "gwas", label: "GWAS-Katalog", icon: "chart", tint: "#5e5ce6" },
  { id: "explorer", label: "SNP-Explorer", icon: "search", tint: "#8e8e93" },
  { id: "hilfe", label: "Begriffe", icon: "book", tint: "#a2845e" },
];
// Linienzeichnungen auf einem 24er-Raster
const ICONS = {
  house: "M3.5 10.5 12 3.5l8.5 7M6 9v11h12V9M10 20v-5.5h4V20",
  heart: "M12 20s-7.2-4.5-9.1-9C1.5 7.7 3.6 4.5 6.9 4.5c2 0 3.5 1.1 5.1 3 1.6-1.9 3.1-3 5.1-3 3.3 0 5.4 3.2 4 6.5-1.9 4.5-9.1 9-9.1 9z",
  pill: "M9.2 4.8a4.4 4.4 0 0 1 6.2 0l3.8 3.8a4.4 4.4 0 0 1-6.2 6.2l-3.8-3.8a4.4 4.4 0 0 1 0-6.2zM7.3 9.7l-2.5 2.5a4.4 4.4 0 0 0 6.2 6.2l2.5-2.5M11 6.6l6.4 6.4",
  sparkles: "M11 3.5l1.7 4.8 4.8 1.7-4.8 1.7L11 16.5l-1.7-4.8L4.5 10l4.8-1.7zM18 14.5l.8 2.2 2.2.8-2.2.8L18 20.5l-.8-2.2-2.2-.8 2.2-.8z",
  gauge: "M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4.2-5.2M7 20h10",
  globe: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3.2 12h17.6M12 3c2.4 2.5 3.6 5.5 3.6 9s-1.2 6.5-3.6 9c-2.4-2.5-3.6-5.5-3.6-9S9.6 5.5 12 3z",
  people: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20c.6-3.4 3.1-5.4 6.5-5.4s5.9 2 6.5 5.4M16 4.3a3.4 3.4 0 0 1 0 6.4M17.8 14.8c1.9.7 3.2 2.4 3.7 5.2",
  chart: "M3 20.5h18M5.5 20.5v-7M10 20.5V5M14.5 20.5v-10M19 20.5v-5",
  search: "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.4 15.4 21 21",
  book: "M5 5.5A2.5 2.5 0 0 1 7.5 3H19v14.5H7.5A2.5 2.5 0 0 0 5 20M5 5.5V20a2.5 2.5 0 0 0 2.5 2H19v-4.5",
  upload: "M12 15.5V4M7.5 8.5 12 4l4.5 4.5M4.5 14.5v4A2.5 2.5 0 0 0 7 21h10a2.5 2.5 0 0 0 2.5-2.5v-4",
  lock: "M6.5 10.5h11a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 5 19v-7a1.5 1.5 0 0 1 1.5-1.5zM8 10.5V7.5a4 4 0 0 1 8 0v3",
  doc: "M7 3h7l5 5v11.5A1.5 1.5 0 0 1 17.5 21h-10A1.5 1.5 0 0 1 6 19.5v-15A1.5 1.5 0 0 1 7.5 3zM14 3v5h5M9 13h6M9 16.5h6",
};
const SVG_NS = "http://www.w3.org/2000/svg";
function svgEl(tag, attrs = {}, ...kids) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  el.append(...kids);
  return el;
}
const icon = (name, size = 18) => svgEl("svg", { viewBox: "0 0 24 24", width: size, height: size,
  "aria-hidden": "true", class: "icon" },
  svgEl("path", { d: ICONS[name], fill: "none", stroke: "currentColor", "stroke-width": "1.8",
    "stroke-linecap": "round", "stroke-linejoin": "round" }));
// Symbol auf farbigem, abgerundetem Quadrat
const appIcon = (r, size = "") => h("span", { class: `app-icon ${size}`, style: `--tint:${r.tint}` }, icon(r.icon));

// Doppelhelix als Blickfang der Übersicht (reine Zeichnung, keine Daten)
function helix() {
  const width = 260, height = 180, turns = 2.2, n = 120;
  const pointsA = [], pointsB = [], rungs = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, x = 20 + t * (width - 40), phase = t * turns * 2 * Math.PI;
    const ya = height / 2 + Math.sin(phase) * 52, yb = height / 2 - Math.sin(phase) * 52;
    pointsA.push(`${x.toFixed(1)},${ya.toFixed(1)}`);
    pointsB.push(`${x.toFixed(1)},${yb.toFixed(1)}`);
    if (i % 6 === 3) rungs.push(svgEl("line", { x1: x.toFixed(1), y1: ya.toFixed(1), x2: x.toFixed(1), y2: yb.toFixed(1),
      class: "rung", "stroke-opacity": (0.25 + 0.55 * Math.abs(Math.cos(phase))).toFixed(2) }));
  }
  const stop = (offset, color) => svgEl("stop", { offset, "stop-color": color });
  return svgEl("svg", { viewBox: `0 0 ${width} ${height}`, class: "helix", "aria-hidden": "true" },
    // Koordinaten der Zeichnung, damit auch die senkrechten Sprossen den Farbverlauf bekommen
    svgEl("defs", {}, svgEl("linearGradient", { id: "helix-gradient", gradientUnits: "userSpaceOnUse",
      x1: "20", y1: "0", x2: String(width - 20), y2: "0" },
      stop("0", "#0a84ff"), stop("0.55", "#bf5af2"), stop("1", "#ff375f"))),
    ...rungs,
    svgEl("polyline", { points: pointsA.join(" "), class: "strand" }),
    svgEl("polyline", { points: pointsB.join(" "), class: "strand" }));
}
const LEVELS = { hoch: "Auffällig", erhoeht: "Erhöht", info: "Hinweis", normal: "Unauffällig" };
const LEVEL_ORDER = ["hoch", "erhoeht", "info", "normal"];
const RELIABILITY = {
  gemessen: { label: "Verlässlich gemessen", hint: "Häufige Varianten, die der Chip direkt und zuverlässig misst." },
  geschaetzt: { label: "Statistisch geschätzt",
    hint: "Aus vielen SNPs berechnet, vorhergesagt oder ergänzt: Scores, HLA-Typen, Blutgruppe, imputierte Genotypen." },
  bestaetigen: { label: "Erst bestätigen lassen",
    hint: "Seltene Varianten. Solche Treffer sind auf einem Chip häufig Messfehler und zählen erst nach klinischer Bestätigung." },
};

const state = {
  status: null, data: null, filter: "alle", reliability: "alle", query: "", results: null, snp: null,
  gwas: { q: "", kind: "or", carried: true, sort: "effekt", result: null },
  ancestry: { status: null, axes: 0, timer: null, map: null },
  measurements: null,
  kinship: null,
};
const main = document.getElementById("main");
const nav = document.getElementById("nav");
const nf = new Intl.NumberFormat("de-DE");
const pct = (x, digits = 2) =>
  x == null ? "–" : (x * 100).toLocaleString("de-DE", { minimumFractionDigits: digits, maximumFractionDigits: digits }) + " %";

// Kleine DOM-Hilfe: h("div", {class: "x"}, kind1, "text", ...)
function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat(Infinity)) {
    if (c == null || c === false) continue;
    el.append(c.nodeType ? c : document.createTextNode(String(c)));
  }
  return el;
}

async function api(path, options) {
  const r = await fetch(path, options);
  if (!r.ok) {
    let detail = r.statusText;
    try { detail = (await r.json()).detail || detail; } catch { /* kein JSON */ }
    throw new Error(detail);
  }
  return r.json();
}

async function refresh() {
  state.status = await api("/api/status");
  state.data = state.status.loaded ? await api("/api/findings") : null;
  state.gwas.result = null;  // hängt von Datei und aufgedeckten Themen ab
  state.ancestry.status = null;
  state.measurements = null;
  render();
}

const FETCH_HINT = () => h("div", { class: "notice" },
  "Die Referenzdatenbanken ClinVar und GWAS Catalog sind noch nicht geladen. Server beenden, ",
  h("code", {}, "dnareader fetch-data"), " ausführen (einmalig rund 1 GB) und neu starten.");
const sci = (p) => {
  if (p == null) return "–";
  if (p === 0) return "< 10⁻³⁰⁰";
  const [mantissa, exponent] = p.toExponential(0).split("e");
  const digits = [...String(Math.abs(+exponent))].map((c) => "⁰¹²³⁴⁵⁶⁷⁸⁹"[c]).join("");
  return `${mantissa} × 10${+exponent < 0 ? "⁻" : ""}${digits}`;
};
const num = (x, digits = 2) => (x == null ? "–" : x.toLocaleString("de-DE", { maximumFractionDigits: digits }));

const route = () => {
  const id = location.hash.slice(1).split("/")[0];
  return ROUTES.find((r) => r.id === id) || ROUTES[0];
};
const isNotable = (f) => f.status === "ok" && (f.level === "hoch" || f.level === "erhoeht");
const byCategory = (cat) => (state.data?.findings || []).filter((f) => f.category === cat);

let shownRoute = null;

function render() {
  const current = route();
  nav.replaceChildren(...ROUTES.map((r) => {
    const notable = r.category ? byCategory(r.category).filter(isNotable).length : 0;
    return h("a", { href: "#" + r.id, "aria-current": r.id === current.id ? "page" : null },
      appIcon(r), h("span", { class: "nav-label" }, r.label),
      notable ? h("span", { class: "count", title: "auffällige Befunde" }, notable) : null);
  }));
  let view;
  if (current.id === "uebersicht") view = overview();
  else if (current.id === "hilfe") view = helpView();
  else if (!state.status.loaded) view = needData(current);
  else if (current.id === "explorer") view = explorer();
  else if (current.id === "gwas") view = gwasView();
  else if (current.id === "abstammung") view = ancestryView();
  else if (current.id === "messwerte") view = measurementsView();
  else if (current.id === "verwandtschaft") view = kinshipView();
  else view = categoryView(current);
  // Beim Seitenwechsel blendet der Inhalt weich ein, beim Filtern innerhalb einer Seite nicht.
  const entering = current.id !== shownRoute;
  shownRoute = current.id;
  // Unterseiten tragen das Symbol ihres Bereichs über der Überschrift
  const badge = current.id === "uebersicht" ? null : h("div", { class: "page-icon" }, appIcon(current, "large"));
  main.replaceChildren(h("div", { class: entering ? "view enter" : "view" }, badge, view.flat(Infinity).filter(Boolean)));
}

function needData(current) {
  return [
    h("h1", {}, current.label),
    h("p", { class: "lead" }, "Noch keine Rohdaten eingelesen. ",
      h("a", { href: "#uebersicht" }, "Zur Übersicht"), ", um eine Datei zu laden."),
  ];
}

// ---------- Begriffe ----------

function helpView() {
  return [
    h("h1", {}, "Begriffe und Lesehilfe"),
    h("p", { class: "lead" },
      "Jede Befundkarte beantwortet unter „Erklärung und Einzelheiten“ dieselben Fragen: was der Befund bedeutet, ",
      "wie er einzuschätzen ist und ob etwas zu tun ist. Hier stehen die Begriffe, die dabei immer wieder vorkommen."),
    h("dl", { class: "glossary" }, state.status.glossary.flatMap((g) => [h("dt", {}, g.term), h("dd", {}, g.text)])),
  ];
}

// ---------- Übersicht ----------

function overview() {
  if (!state.status.loaded) {
    return [
      h("section", { class: "hero" },
        h("div", { class: "hero-text" },
          h("p", { class: "eyebrow" }, "DNAREADER"),
          h("h1", { class: "display" }, "Deine DNA.", h("br"), h("span", { class: "gradient-text" }, "Ganz für dich.")),
          h("p", { class: "lead" },
            "Lade deine Rohdaten von MyHeritage, 23andMe, AncestryDNA, FamilyTreeDNA oder Living DNA. ",
            "Alles wird ausschließlich auf diesem Rechner ausgewertet."),
          h("p", { class: "privacy-pill" }, icon("lock", 15), "Nichts verlässt diesen Rechner")),
        helix()),
      uploader(),
      h("p", { class: "muted", style: "margin-top:1rem;max-width:64ch" },
        "Noch keine eigene Datei? Mit ", h("code", {}, "dnareader demo"),
        " entsteht eine synthetische Beispieldatei unter data/demo_myheritage.csv."),
    ];
  }
  const { qc, source } = state.status;
  const findings = state.data.findings;
  const maxSnps = Math.max(...qc.chromosomes.map((c) => c.snps));
  const cats = ROUTES.filter((r) => r.category).map((r) => {
    const list = byCategory(r.category);
    const notable = list.filter(isNotable).length;
    const unknown = list.filter((f) => f.status !== "ok").length;
    return h("a", { class: "panel area-card", href: "#" + r.id, style: `--tint:${r.tint}` },
      h("div", { class: "area-head" }, appIcon(r, "large"), h("span", { class: "chevron", "aria-hidden": "true" }, "›")),
      h("strong", {}, r.label),
      h("div", { class: "area-figure" }, h("span", { class: "big" }, list.length - unknown),
        h("span", { class: "muted" }, " Befunde")),
      h("span", { class: "muted small" },
        notable ? `${notable} auffällig` : "nichts Auffälliges",
        unknown ? ` · ${unknown} nicht bestimmbar` : ""));
  });
  const hidden = state.data.topics.filter((t) => !t.revealed && t.hidden_findings);
  const { refdata, reference_check: check } = state.status;
  const refLine = (label, meta) => meta
    ? `${label}: ${nf.format(meta.rows)} Einträge, Stand ${new Date(meta.file_date).toLocaleDateString("de-DE")}`
    : `${label}: nicht geladen`;

  return [
    h("section", { class: "hero compact" },
      h("div", { class: "hero-text" },
        h("p", { class: "eyebrow" }, "Übersicht"),
        h("h1", { class: "display" }, "Deine DNA ", h("span", { class: "gradient-text" }, "auf einen Blick.")),
        h("p", { class: "lead" },
          `${source.filename} · eingelesen am ${new Date(source.imported_at).toLocaleString("de-DE")}` +
          (source.format ? ` · Format ${source.format}` : "")),
        h("p", { class: "privacy-pill" }, icon("lock", 15), "Nichts verlässt diesen Rechner")),
      helix()),
    ...qc.warnings.map((w) => h("div", { class: "notice" }, w)),
    check && check.sites >= 200 && check.share < 0.9 ? h("div", { class: "notice error" },
      `Nur ${pct(check.share, 1)} der Genotypen enthalten das GRCh37-Referenzallel. `,
      "Die Datei nutzt womöglich einen anderen Genom-Build oder Strang; Befunde sind dann unzuverlässig.") : null,
    refdata.clinvar && refdata.gwas ? null : FETCH_HINT(),
    state.status.derived.some((d) => !d.done) ? h("div", { class: "notice" },
      "Für diese Datei noch nicht berechnet: ",
      state.status.derived.filter((d) => !d.done).map((d) => d.label).join(", "),
      ". Server beenden, ", h("code", {}, "dnareader build-reference"),
      " ausführen (etwa 15 bis 25 Minuten) und neu starten.") : null,
    h("div", { class: "tiles" },
      check && check.sites >= 200 ? tile("Referenzabgleich", pct(check.share, 1),
        `von ${nf.format(check.sites)} ClinVar-Positionen enthalten das Referenzallel`) : null,
      tile("SNPs", nf.format(qc.snps), `${nf.format(qc.no_calls)} ohne Messwert`),
      tile("Call-Rate", pct(qc.call_rate), "Anteil gemessener SNPs"),
      tile("Heterozygotie", pct(qc.heterozygosity, 1), "Autosomen, gemischterbige SNPs"),
      tile("Genetisches Geschlecht", qc.sex, "geschätzt aus X- und Y-Daten"),
      tile("Kuratierte Befunde", findings.filter((f) => f.status === "ok").length,
        `${findings.filter((f) => f.status !== "ok").length} nicht bestimmbar`)),
    h("h2", {}, "Bereiche"),
    h("div", { class: "summary-grid" }, cats),
    hidden.length
      ? h("p", { class: "muted" },
          `${hidden.length} belastende Themen sind verdeckt (${hidden.map((t) => t.title).join(", ")}). `,
          h("a", { href: "#gesundheit" }, "Unter Gesundheit"), " kannst du sie einzeln aufdecken.")
      : null,
    h("div", { class: "notice" },
      "Dieses Tool stellt keine Diagnosen. Chip-Daten messen nur einen kleinen Teil des Genoms: ",
      "Ein unauffälliges Ergebnis schließt nichts aus, und seltene Treffer sind häufig Messfehler."),
    h("h2", {}, "SNPs je Chromosom"),
    h("div", { class: "panel chroms" }, qc.chromosomes.flatMap((c) => [
      h("span", {}, c.chrom),
      h("span", {}, h("div", { class: "bar", style: `width:${(100 * c.snps) / maxSnps}%` })),
      h("span", { class: "num" }, nf.format(c.snps)),
    ])),
    h("h2", {}, "Gesamtbericht"),
    h("div", { class: "panel report-card" },
      h("span", { class: "app-icon large", style: "--tint:#0a84ff" }, icon("doc")),
      h("div", {},
        h("strong", {}, "Alle Befunde auf einer Seite"),
        h("p", { class: "muted small" },
          "Mit Einordnung; verdeckte Themen fehlen, solange sie nicht aufgedeckt sind. Zum Speichern im Browser ",
          "drucken und „Als PDF speichern“ wählen.")),
      h("a", { class: "button primary", href: "/api/report", target: "_blank", rel: "noopener" }, "Bericht öffnen")),
    h("h2", {}, "Referenzdaten"),
    h("p", { class: "muted" }, refLine("ClinVar", refdata.clinvar), h("br"), refLine("GWAS Catalog", refdata.gwas)),
    h("h2", {}, "Andere Datei einlesen"),
    uploader(),
  ];
}

const tile = (label, value, sub) => h("div", { class: "panel tile" },
  h("div", { class: "label" }, label), h("div", { class: "value" }, value), h("div", { class: "sub" }, sub));

function uploader() {
  const message = h("p", { class: "muted", role: "status" });
  const input = h("input", { type: "file", accept: ".csv,.txt,.zip,.gz", hidden: true,
    onchange: () => input.files[0] && send(input.files[0]) });
  async function send(file) {
    message.textContent = `${file.name} wird eingelesen …`;
    try {
      await api("/api/import?filename=" + encodeURIComponent(file.name), { method: "POST", body: file });
      await refresh();
    } catch (e) {
      message.replaceChildren(h("span", { style: "color:var(--hoch)" }, "Fehler: " + e.message));
    }
  }
  const zone = h("div", { class: "dropzone",
    ondragover: (e) => { e.preventDefault(); zone.classList.add("over"); },
    ondragleave: () => zone.classList.remove("over"),
    ondrop: (e) => { e.preventDefault(); zone.classList.remove("over"); e.dataTransfer.files[0] && send(e.dataTransfer.files[0]); } },
    h("span", { class: "dropzone-icon" }, icon("upload", 28)),
    h("p", {}, h("strong", {}, "Rohdatei hierher ziehen"), h("br"),
      h("span", { class: "muted small" }, "CSV, TXT, ZIP oder GZ")),
    h("button", { class: "primary", onclick: () => input.click() }, "Datei auswählen"),
    input, message);
  return zone;
}

// ---------- Bereichsseiten ----------

function categoryView(current) {
  const all = byCategory(current.category);
  const counts = {
    alle: all.length,
    auffaellig: all.filter(isNotable).length,
    unbestimmt: all.filter((f) => f.status !== "ok").length,
  };
  const byLevel = all
    .filter((f) => state.filter === "alle" || (state.filter === "auffaellig" ? isNotable(f) : f.status !== "ok"));
  const reliabilityOf = (f) => (f.status === "ok" ? f.explanation.reliability : null);
  const shown = byLevel
    .filter((f) => state.reliability === "alle" || reliabilityOf(f) === state.reliability)
    .sort((a, b) => rank(a) - rank(b) || a.title.localeCompare(b.title, "de"));
  const filterButton = (id, label) => h("button", {
    "aria-pressed": String(state.filter === id),
    onclick: () => { state.filter = id; render(); },
  }, `${label} (${counts[id]})`);
  const reliabilityButton = (id, label) => h("button", {
    "aria-pressed": String(state.reliability === id),
    onclick: () => { state.reliability = id; render(); },
  }, `${label} (${id === "alle" ? byLevel.length : byLevel.filter((f) => reliabilityOf(f) === id).length})`);

  const open = shown.filter((f) => !f.sensitive_topic);
  return [
    h("h1", {}, current.label),
    h("p", { class: "lead" }, current.lead),
    current.id === "pharma" ? h("div", { class: "notice" }, state.status.pgx_disclaimer) : null,
    current.id === "pharma" && all.some((f) => f.module === "pharmcat") ? h("p", {},
      "Gene mit dem Zusatz „PharmCAT“ stammen aus dem offiziellen Werkzeug von CPIC und PharmGKB. ",
      h("a", { href: "/api/pharmcat/report", target: "_blank", rel: "noopener" },
        "Vollständigen PharmCAT-Bericht öffnen"), " (englisch, bleibt lokal).") : null,
    current.id === "gesundheit" ? h("div", { class: "notice" },
      "Keine Diagnose. Risikoangaben beschreiben Gruppen europäischer Abstammung, nicht den Einzelfall. ",
      "Seltene Treffer vor jeder Schlussfolgerung klinisch bestätigen lassen.") : null,
    h("div", { class: "filters" },
      filterButton("alle", "Alle"), filterButton("auffaellig", "Auffällig"),
      filterButton("unbestimmt", "Nicht bestimmbar")),
    // Datengrundlage: fehlt bei Ergebnissen eines älteren Serverstands
    all.some(reliabilityOf) ? h("div", { class: "filters", role: "group", "aria-label": "Datengrundlage" },
      h("span", { class: "muted" }, "Datengrundlage:"),
      reliabilityButton("alle", "Alle"), Object.entries(RELIABILITY).map(([id, r]) =>
        h("span", { title: r.hint }, reliabilityButton(id, r.label)))) : null,
    h("div", { class: "findings" },
      open.length ? open.map(card) : h("p", { class: "muted" }, "Keine Befunde in dieser Ansicht.")),
    current.id === "gesundheit" ? topics(shown) : null,
  ];
}

const rank = (f) => (f.status !== "ok" ? 9 : LEVEL_ORDER.indexOf(f.level));

function card(f) {
  const ok = f.status === "ok";
  const confidence = state.status.confidence[f.confidence];
  return h("article", { class: `finding level-${ok ? f.level : "none"} ${ok ? "" : "undetermined"}` },
    h("header", {},
      h("h3", {}, f.title),
      ok ? h("span", { class: "badge level" }, LEVELS[f.level]) : null,
      f.gene ? h("span", { class: "badge", title: "Gen" }, f.gene) : null,
      h("span", { class: "badge", title: confidence }, "Evidenz " + f.confidence)),
    h("p", { class: "summary" }, f.summary),
    h("p", { class: "verdict" }, h("span", {}, "Einordnung: "), f.explanation.short),
    h("div", { class: "chips" }, f.genotypes.map(chip)),
    h("details", {},
      h("summary", {}, "Erklärung und Einzelheiten"),
      h("div", {},
        f.explanation.meaning ? [h("h4", {}, "Was das bedeutet"), h("p", {}, f.explanation.meaning)] : null,
        h("h4", {}, "Wie das einzuschätzen ist"),
        h("ul", { class: "plain" }, f.explanation.assessment.map((line) => h("li", {}, line))),
        h("h4", {}, "Was zu tun ist"),
        h("p", {}, f.explanation.action),
        f.risk.length || f.drugs.length || f.notes.length ? h("h4", {}, "Zahlen und Hinweise") : null,
        f.risk.length ? h("table", { class: "risk" }, h("tbody", {},
          f.risk.map((r) => h("tr", {}, h("td", {}, r.label), h("td", {}, r.value))))) : null,
        f.drugs.length ? h("p", {}, h("span", { class: "kv" }, "Betroffene Wirkstoffe: "), f.drugs.join(", ")) : null,
        f.notes.length ? h("ul", { class: "plain" }, f.notes.map((n) => h("li", {}, n))) : null,
        h("p", { class: "kv" }, "Evidenz ", f.confidence, ": ", confidence),
        f.sources.length ? h("p", { class: "kv" }, "Quellen: ",
          f.sources.flatMap((s, i) => [i ? " · " : "",
            h("a", { href: s.url, target: "_blank", rel: "noopener noreferrer" }, s.label)])) : null)));
}

function chip(g) {
  const gt = !g.on_chip ? "nicht auf dem Chip" : g.genotype || "No-Call";
  const estimated = g.imputed != null;
  return h("a", { class: "chip" + (g.genotype ? "" : " missing"), href: "#explorer/" + g.rsid,
    title: estimated ? `Nicht gemessen, sondern statistisch ergänzt (Sicherheit ${pct(g.imputed, 0)})`
      : "Im SNP-Explorer öffnen" },
    g.name ? g.name + " · " : "", g.rsid, " ", h("b", {}, estimated ? `≈ ${g.genotype}` : gt));
}

function topics(shown) {
  return [
    h("h2", {}, "Belastende Themen"),
    h("p", { class: "lead" },
      "Diese Befunde können schwer wiegen und lassen sich nicht ungesehen machen. Sie bleiben verdeckt, bis du ein Thema bewusst aufdeckst."),
    state.data.topics.flatMap((t) => {
      const mine = shown.filter((f) => f.sensitive_topic === t.id);
      return [topicCard(t), t.revealed && mine.length ? h("div", { class: "findings" }, mine.map(card)) : null];
    }),
  ];
}

function topicCard(t) {
  const actions = h("div", { class: "actions" });
  const post = async (verb) => { await api(`/api/${verb}/${t.id}`, { method: "POST" }); await refresh(); };
  const idle = () => actions.replaceChildren(...(
    t.revealed
      ? [h("button", { onclick: () => post("hide") }, "Wieder verdecken")]
      : t.hidden_findings
        ? [h("button", { onclick: confirm }, "Befund aufdecken …"),
           h("span", { class: "muted" }, `${t.hidden_findings} ${t.hidden_findings === 1 ? "Befund" : "Befunde"} verdeckt`)]
        : [h("span", { class: "muted" }, "Bisher keine Auswertung zu diesem Thema vorhanden.")]));
  const confirm = () => actions.replaceChildren(
    h("strong", {}, "Wirklich aufdecken?"),
    h("button", { class: "danger", onclick: () => post("reveal") }, "Ja, anzeigen"),
    h("button", { onclick: idle }, "Abbrechen"));
  idle();
  return h("section", { class: "panel topic", style: "margin-bottom:.7rem" },
    h("h3", {}, t.title, t.revealed ? " – aufgedeckt" : ""),
    h("p", { style: "max-width:76ch" }, t.intro),
    actions);
}

// ---------- Eigene Messwerte ----------

async function loadMeasurements() {
  state.measurements = (await api("/api/measurements")).measurements;
  render();
}

function measurementsView() {
  const head = [
    h("h1", {}, "Eigene Messwerte"),
    h("p", { class: "lead" },
      "Freiwillig: Trage Werte aus deinem letzten Laborbefund oder deiner letzten Messung ein. Sie bleiben auf diesem ",
      "Rechner und werden den passenden genetischen Befunden gegenübergestellt. Ein gemessener Wert beschreibt den ",
      "tatsächlichen Zustand und sagt mehr als jede genetische Neigung."),
  ];
  if (!state.measurements) { loadMeasurements(); return [...head, h("p", { class: "muted" }, "Lädt …")]; }
  const message = h("p", { role: "status" });
  const inputs = {};
  const field = (m) => {
    const input = m.choice
      ? h("select", { "aria-label": m.label },
          h("option", { value: "", selected: m.value == null }, "keine Angabe"),
          Object.entries(m.choice).map(([v, label]) => h("option", { value: v, selected: m.value === Number(v) }, label)))
      : h("input", { type: "number", step: "any", min: m.range[0], max: m.range[1],
          value: m.value ?? "", "aria-label": m.label, placeholder: "–" });
    inputs[m.id] = input;
    const rel = (r) => h("li", {}, h("a", { href: "#" + (ROUTES.find((x) => x.category === r.category)?.id || "gesundheit") }, r.title),
      ": ", r.summary, " ", h("em", {}, r.relation));
    return h("article", { class: `finding level-${m.band ? m.band.level : "none"}` },
      h("header", {}, h("h3", {}, m.label),
        m.band ? h("span", { class: "badge level" }, LEVELS[m.band.level]) : null),
      h("p", { class: "measure" }, input, m.unit ? h("span", { class: "muted" }, m.unit) : null),
      m.band ? h("p", { class: "summary" }, m.band.label.charAt(0).toUpperCase() + m.band.label.slice(1), ".") : null,
      m.band && m.related.length ? [h("h4", {}, "Im Verhältnis zu deinen Genen"), h("ul", { class: "plain" }, m.related.map(rel))] : null,
      m.note ? h("p", { class: "kv" }, m.note) : null,
      h("p", { class: "kv" }, "Schwellen: ", m.source));
  };
  const save = async (e) => {
    e.preventDefault();
    const updates = Object.fromEntries(Object.entries(inputs).map(([id, el]) => [id, el.value === "" ? null : Number(el.value)]));
    try {
      await api("/api/measurements", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(updates) });
      await loadMeasurements();
    } catch (err) {
      message.replaceChildren(h("span", { style: "color:var(--hoch)" }, err.message));
    }
  };
  return [
    ...head,
    h("form", { onsubmit: save },
      h("div", { class: "findings" }, state.measurements.map(field)),
      h("p", { style: "margin-top:1rem" }, h("button", { class: "primary" }, "Speichern und einordnen")),
      message),
    h("div", { class: "notice" },
      "Die Einordnung folgt allgemeinen Schwellenwerten und ersetzt keine ärztliche Beurteilung. Eine gemeinsame ",
      "Risikozahl aus Genen und Messwerten wird bewusst nicht berechnet: Dafür bräuchte es ein eigens geprüftes Modell."),
  ];
}

// ---------- Verwandtschaft ----------

function kinshipView() {
  const message = h("p", { class: "muted", role: "status" });
  const input = h("input", { type: "file", accept: ".csv,.txt,.zip,.gz", hidden: true,
    onchange: async () => {
      const file = input.files[0];
      if (!file) return;
      message.textContent = `${file.name} wird verglichen …`;
      try {
        state.kinship = { name: file.name, ...(await api("/api/kinship", { method: "POST", body: file })) };
        render();
      } catch (e) {
        message.replaceChildren(h("span", { style: "color:var(--hoch)" }, "Fehler: " + e.message));
      }
    } });
  const k = state.kinship;
  return [
    h("h1", {}, "Verwandtschaft"),
    h("p", { class: "lead" },
      "Vergleiche deine Daten mit der Rohdatei einer zweiten Person. Die zweite Datei wird nur für den Vergleich ",
      "gelesen und danach verworfen; gespeichert wird nichts davon."),
    h("div", { class: "notice" },
      "Bitte nur mit Einverständnis der anderen Person. Ein solcher Vergleich kann Unerwartetes zeigen, etwa dass ",
      "zwei Menschen enger oder weniger eng verwandt sind als angenommen."),
    h("p", {}, h("button", { class: "primary", onclick: () => input.click() }, "Zweite Rohdatei auswählen"), input),
    message,
    k && !k.available ? h("div", { class: "notice error" }, k.reason) : null,
    k && k.available ? [
      h("h2", {}, `Ergebnis für ${k.name}`),
      h("div", { class: "tiles" },
        tile("Verhältnis", k.relation, k.degree),
        tile("Gemeinsam geerbte DNA", pct(k.shared, 0), "geschätzt"),
        tile("Verwandtschaftskoeffizient", num(k.kinship, 3), `aus ${nf.format(k.snps)} gemeinsamen SNPs`)),
      h("p", { style: "max-width:76ch" }, "Was das bedeutet: ", k.note),
      h("p", { class: "muted", style: "max-width:76ch" },
        "Wie das einzuschätzen ist: Verwandtschaft ersten und zweiten Grades erkennt das Verfahren sehr zuverlässig, ",
        "dritten Grades meist. Zur Orientierung: Eltern und Kinder sowie Geschwister teilen rund 50 %, Großeltern, ",
        "Halbgeschwister, Onkel und Tanten rund 25 %, Cousins ersten Grades rund 12,5 %. Innerhalb eines Grades lässt ",
        "sich die genaue Beziehung nicht unterscheiden, außer zwischen Elternteil und Kind und Geschwistern. ",
        `Anteil der Stellen ohne gemeinsames Allel: ${pct(k.ibs0_share, 2)}.`),
    ] : null,
  ];
}

// ---------- Abstammung ----------

// Farben je Weltregion (farbfehlsichtig unterscheidbar, Okabe-Ito)
const REGION_COLORS = { EUR: "#0072B2", AFR: "#E69F00", EAS: "#009E73", SAS: "#CC79A7", AMR: "#D55E00" };
const SERIES_COLORS = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00", "#56B4E9", "#999999"];

async function loadAncestry() {
  const a = state.ancestry;
  a.status = await api("/api/ancestry");
  // Ländergrenzen für die Karte: liegen bei der Oberfläche, werden nur hier gebraucht
  if (!a.map) a.map = await api("/europe.json").catch(() => null);
  clearTimeout(a.timer);
  if (a.status.running) a.timer = setTimeout(() => route().id === "abstammung" && loadAncestry(), 3000);
  render();
}

function ancestryView() {
  const a = state.ancestry;
  const head = [
    h("h1", {}, "Abstammung"),
    h("p", { class: "lead" },
      "Vergleich mit 2.504 Referenzpersonen aus 26 Populationen des 1000-Genomes-Projekts."),
  ];
  if (!a.status) { loadAncestry(); return [...head, h("p", { class: "muted" }, "Lädt …")]; }
  const s = a.status;
  if (s.running) {
    return [...head, h("div", { class: "notice" },
      "Die Berechnung läuft. Beim ersten Mal für einen Chip dauert sie einige Minuten; die Seite aktualisiert sich von selbst.")];
  }
  if (!s.result) {
    return [...head,
      s.error ? h("div", { class: "notice error" }, "Fehler bei der Berechnung: " + s.error) : null,
      s.panel_available
        ? [h("p", {}, "Für diese Datei wurde die Abstammung noch nicht berechnet."),
           h("button", { class: "primary", onclick: async () => {
             await api("/api/ancestry/compute", { method: "POST" }); loadAncestry(); } },
             "Jetzt berechnen (einige Minuten)")]
        : h("div", { class: "notice" }, "Das Referenzpanel fehlt. Server beenden, ",
            h("code", {}, "dnareader fetch-reference"), " ausführen (Download rund 4 GB, belegt rund 9 GB) und neu starten."),
    ];
  }
  const r = s.result;
  if (!r.available) return [...head, h("div", { class: "notice error" }, r.reason)];

  const share = (x) => pct(x.share, 1);
  const range = (x) => `± ${pct(x.se, 1)}`;
  const bars = (items, color) => h("div", { class: "bars" }, items.flatMap((x) => [
    h("span", {}, x.name),
    h("span", { class: "track" }, h("span", { class: "fill", style: `width:${100 * x.share}%;background:${color(x)}` })),
    h("span", { class: "num" }, share(x)),
    h("span", { class: "num muted" }, range(x)),
  ]));
  const pops = r.populations.filter((p) => p.share >= 0.005);
  const mismatch = r.mismatches.compared ? r.mismatches.mismatched / r.mismatches.compared : 0;

  return [
    ...head,
    mismatch > 0.02 ? h("div", { class: "notice error" },
      `${pct(mismatch, 1)} der Chip-SNPs passen nicht zu den Allelen des Referenzpanels. `,
      "Build oder Strang der Datei stimmen womöglich nicht; das Ergebnis ist dann unzuverlässig.") : null,
    h("h2", {}, "Weltregionen"),
    h("div", { class: "panel" }, bars(r.superpopulations.filter((x) => x.share >= 0.001), (x) => REGION_COLORS[x.id])),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Anteile, mit denen sich dein Genom als Mischung der Referenzpopulationen am besten erklären lässt. ",
      "± ist der Standardfehler aus einem Jackknife über die Chromosomen."),
    h("p", { style: "max-width:76ch" },
      "Die Weltregionen sind belastbar. Wo innerhalb einer Region deine Herkunft liegt, zeigen die Abschnitte ",
      "darunter genauer: der Schwerpunkt auf der Karte, die Herkunftsregionen und der Vergleich mit historischen ",
      "Bevölkerungen."),
    h("details", {},
      h("summary", {}, "Aufteilung auf die 26 Populationen des Panels (grob)"),
      h("div", {},
        h("div", { class: "panel" }, bars(pops, (x) => REGION_COLORS[x.superpop])),
        h("p", {},
          "Diese Zahlen sind keine Herkunftsangaben. Das Panel enthält für Europa nur fünf Populationen ",
          "(Nordwesteuropäer, Briten, Finnen, Iberer, Toskaner) und keine aus Mittel- oder Osteuropa. Wer aus ",
          "Deutschland stammt, liegt genetisch zwischen ihnen und wird deshalb rechnerisch aus allen fünf ",
          "zusammengesetzt – auch aus Toskanern und Iberern, ohne Vorfahren von dort. Ähnliche Populationen ",
          "tauschen zudem Anteile untereinander, wie die ±-Werte zeigen."),
        h("p", {}, "Genetisch am nächsten liegen: ", r.nearest.map((p) => p.name).join(", "), "."))),
    locationSection(s.fine && s.fine.available ? s.fine.location : null, a.map),
    h("h2", {}, "Genetische Karte"),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Hauptkomponentenanalyse: Jeder Punkt ist eine Referenzperson, Nähe bedeutet genetische Ähnlichkeit. ",
      "Deine Probe ist als schwarzer Ring markiert."),
    h("div", { class: "filters" }, [["PC1 und PC2", 0], ["PC3 und PC4", 2]].map(([label, ax]) =>
      h("button", { "aria-pressed": String(a.axes === ax), onclick: () => { a.axes = ax; render(); } }, label))),
    scatter(r.pca, a.axes, "Alle Referenzpersonen", (p) => REGION_COLORS[p.superpop],
      Object.entries(REGION_COLORS).map(([id, color]) => ({ color,
        label: r.superpopulations.find((x) => x.id === id)?.name || id }))),
    r.pca_regional ? scatter(r.pca_regional, a.axes, `Nur ${r.pca_regional.name}`,
      (p, i) => SERIES_COLORS[i % SERIES_COLORS.length],
      r.pca_regional.populations.map((p, i) => ({ color: SERIES_COLORS[i % SERIES_COLORS.length], label: p.name }))) : null,
    h("p", { class: "kv" },
      `Grundlage: ${nf.format(r.snps)} voneinander unabhängige SNPs, ${nf.format(r.reference_samples)} Referenzpersonen. `,
      `Allel-Abweichungen zum Panel: ${nf.format(r.mismatches.mismatched)} von ${nf.format(r.mismatches.compared)}.`),
    fineAncestry(s.fine, a.axes),
    historicAncestry(s.historic),
    deepAncestry(s.deep),
    lineageSection(s.lineage),
  ];
}

// Karte Europas mit dem geschätzten Schwerpunkt der Herkunft. Abstandstreue Zylinderprojektion
// um den 52. Breitengrad: einfach und in Mitteleuropa kaum verzerrt.
function locationSection(place, map) {
  if (!place) return null;
  const west = -12, east = 45, south = 34.5, north = 71, W = 640;
  const squeeze = Math.cos((52 * Math.PI) / 180);
  const k = W / ((east - west) * squeeze), H = Math.round((north - south) * k);
  const X = (lon) => (lon - west) * squeeze * k, Y = (lat) => (north - lat) * k;
  const path = (ring) => "M" + ring.map(([lon, lat]) => `${X(lon).toFixed(1)},${Y(lat).toFixed(1)}`).join("L") + "Z";
  const where = `${num(Math.abs(place.lat), 1)}° ${place.lat >= 0 ? "N" : "S"}, ${num(Math.abs(place.lon), 1)}° ${place.lon >= 0 ? "O" : "W"}`;
  const x = X(place.lon), y = Y(place.lat), radius = (place.error_km / 111.2) * k;
  const label = svgEl("text", { x: x + 12, y: y + 4, "text-anchor": "start", class: "axis you-label" });
  label.textContent = "Du";
  const chart = map ? svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `Karte Europas mit dem geschätzten Schwerpunkt der Herkunft bei ${where}` },
    svgEl("rect", { x: 0, y: 0, width: W, height: H, class: "sea" }),
    ...map.countries.map((c) => {
      const land = svgEl("path", { d: c.rings.map(path).join(""), class: "land" });
      const tip = svgEl("title", {});
      tip.textContent = c.name;
      land.append(tip);
      return land;
    }),
    ...place.populations.map((q) => {
      const dot = svgEl("circle", { cx: X(q.lon).toFixed(1), cy: Y(q.lat).toFixed(1), r: 3, class: "sampled" });
      const tip = svgEl("title", {});
      tip.textContent = "Vergleichsbevölkerung: " + q.group.replaceAll("_", " ");
      dot.append(tip);
      return dot;
    }),
    svgEl("circle", { cx: x, cy: y, r: radius.toFixed(1), class: "reach" }),
    svgEl("circle", { cx: x, cy: y, r: 9, class: "you-halo" }),
    svgEl("circle", { cx: x, cy: y, r: 6, class: "you" }),
    label) : null;
  return [
    h("h2", {}, "Schwerpunkt deiner Herkunft"),
    h("div", { class: "tiles" },
      tile("Geschätzter Schwerpunkt", place.country || "auf See", where),
      tile("Typische Abweichung", `${nf.format(Math.round(place.error_km / 10) * 10)} km`, "die Hälfte der Prüffälle lag näher")),
    chart ? h("figure", { class: "panel chart map" }, chart,
      h("div", { class: "legend" },
        h("span", {}, h("i", { class: "you-key" }), "dein Schwerpunkt"),
        h("span", {}, h("i", { class: "reach-key" }), "typische Abweichung"),
        h("span", {}, h("i", { class: "sampled-key" }), "Vergleichsbevölkerungen"))) : null,
    h("p", { style: "max-width:76ch" },
      "Was das bedeutet: Innerhalb Europas hängt genetische Ähnlichkeit eng mit der Entfernung zusammen. Deine Lage ",
      "zwischen den Vergleichsbevölkerungen lässt sich deshalb in einen Ort übersetzen – den Schwerpunkt, um den ",
      "sich die Herkunft deiner Vorfahren verteilt. Stammen sie aus verschiedenen Gegenden, liegt er dazwischen; ",
      "ein Schwerpunkt in Mitteldeutschland kann also auch aus Vorfahren von der Nordsee und aus Böhmen entstehen."),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Wie das einzuschätzen ist: Zur Probe wurde jede Vergleichsbevölkerung einmal ganz herausgenommen und ihre ",
      "Personen wurden wie Fremde verortet – so, wie auch du dastehst, denn Deutschland ist im Datensatz nicht ",
      `vertreten. Bei ${nf.format(place.checked)} Prüfpersonen aus dem Umkreis deines Schwerpunkts lag die Schätzung in der Hälfte `,
      `der Fälle näher als ${nf.format(Math.round(place.error_km / 10) * 10)} km am tatsächlichen Ort, in der anderen Hälfte weiter weg. `,
      "Der Kreis zeigt diese Entfernung. Genauer geht es mit einem einzelnen Erbgut und frei verfügbaren ",
      "Vergleichsdaten nicht; eine Stadt oder ein Bundesland lässt sich so nicht bestimmen."),
  ];
}

function historicAncestry(d) {
  const head = [
    h("h2", {}, "Historische Abstammung: Germanen, Kelten, Slawen"),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Vergleich mit Erbgut aus Skelettfunden von der Eisenzeit bis ins Mittelalter – den Bevölkerungen, aus denen ",
      "die heutigen Europäer in den letzten 2.500 Jahren hervorgegangen sind (Allen Ancient DNA Resource)."),
  ];
  if (!d) {
    return [...head, h("p", { class: "muted", style: "max-width:76ch" },
      "Noch nicht berechnet. Server beenden und ", h("code", {}, "dnareader build-reference"),
      " ausführen; fehlt die Referenz, lädt ", h("code", {}, "dnareader fetch-reference"), " sie nach (rund 0,5 GB).")];
  }
  if (!d.available) return [...head, h("div", { class: "notice" }, d.reason)];
  const whole = (x) => `${Math.round(x * 100)} %`;
  const own = Object.fromEntries(d.components.map((c) => [c.id, c.share]));
  const short = { north: "Nordgermanen", central: "Mitteleuropa (Kelten)", slavic: "Slawen", med: "Mittelmeerraum" };
  const sources = d.reference.sources;
  const table = (rows, unit) => h("div", { class: "table-wrap" }, h("table", { class: "results static" },
    h("thead", {}, h("tr", {}, ["", ...sources.map((id) => short[id] || id)].map((t) => h("th", {}, t)))),
    h("tbody", {},
      h("tr", { class: "own" }, h("td", {}, h("strong", {}, "Du")),
        sources.map((id) => h("td", { class: "num" }, id in own ? h("strong", {}, whole(own[id])) : "–"))),
      rows.map((r) => h("tr", {},
        h("td", {}, r.name, h("span", { class: "muted" }, ` · ${r.n} ${unit(r)}${r.array ? " (Array)" : ""}`)),
        r.shares.map((x) => h("td", { class: "num" }, whole(x))))))));
  const extras = d.components.filter((c) => c.id === "med");
  const widest = Math.max(...d.components.map((c) => (c.high - c.low) / 2));
  return [
    ...head,
    h("div", { class: "panel bars" }, d.components.flatMap((c) => [
      h("span", {}, c.name, h("small", { class: "muted" }, ` · ${c.period}`)),
      h("span", { class: "track" }, h("span", { class: "fill", style: `width:${100 * c.share}%;background:var(--accent)` })),
      h("span", { class: "num" }, whole(c.share)),
      h("span", { class: "num muted" }, `${Math.round(c.low * 100)}–${Math.round(c.high * 100)} %`),
    ])),
    d.similar && d.similar.length
      ? h("p", { style: "max-width:76ch" }, "Am ähnlichsten sind dir unter den Vergleichsgruppen: ",
          h("strong", {}, d.similar.join(", ")), ".") : null,
    h("h3", {}, "Was das bedeutet"),
    h("dl", { class: "glossary" }, d.components.flatMap((c) => [h("dt", {}, c.name), h("dd", {}, c.text)])),
    h("p", { style: "max-width:76ch" },
      "Die Anteile zeigen, wo dein Erbgut zwischen diesen Bezugsgruppen liegt. Sie sind keine Stammeszugehörigkeit: ",
      "„Nordgermanen“ heißt hier „wie die Menschen in Dänemark zur Römerzeit“. Die germanischen Stämme des ",
      "Festlands – Sachsen, Franken, Alamannen, Bajuwaren – trugen selbst viel vom Erbe der mitteleuropäischen ",
      "Eisenzeit; die Tabelle unten zeigt, wie viel. Wer dort den Sachsen ähnelt, ist im landläufigen Sinn ",
      "germanischer Herkunft, auch wenn der Balken „Nordgermanen“ kurz ist."),
    extras.length ? h("div", { class: "notice" },
      "Bei dir kommt der römische Mittelmeerraum als vierte Quelle hinzu, weil er einen deutlichen Beitrag leistet. ",
      d.simple ? "Mit nur den drei anderen Quellen ergäbe sich: " +
        d.components.filter((c) => c.id !== "med").map((c, i) => `${c.name} ${whole(d.simple[i])}`).join(", ") +
        ". Diese Zahlen beschreiben dein Erbgut schlechter." : "") : null,
    h("h3", {}, "Zum Vergleich: historische Gruppen"),
    table(d.reference.historic, () => "Funde"),
    h("h3", {}, "Zum Vergleich: heutige Bevölkerungen"),
    table(d.reference.populations, (r) => (r.n === 1 ? "Person" : "Personen")),
    h("p", { class: "kv" },
      "Die Vergleichswerte sind Mittel ganzer Gruppen und deshalb scharf. Der Mittelmeerraum zählt bei ihnen ab 10 %, ",
      "bei einer Einzelperson wird er erst ab etwa 20 % erkannt. „Array“ heißt: aus einem Datensatz mit rund einem ",
      "Viertel der SNPs. Deutschland ist unter den heutigen Bevölkerungen der Datensätze nicht vertreten."),
    h("h3", {}, "Wie das einzuschätzen ist"),
    h("p", { style: "max-width:76ch" },
      `Die Spannen sind breit – bei dir bis zu ±${Math.round(widest * 100)} Prozentpunkte. Das liegt nicht an zu wenig Daten, `,
      "sondern daran, dass sich diese Bevölkerungen sehr ähnlich waren: Germanen, Kelten und Slawen unterscheiden ",
      "sich im Erbgut rund zehnmal weniger als Europäer und Ostasiaten. Aus einem einzelnen Erbgut lässt sich die ",
      "Lage zwischen ihnen nur grob bestimmen; verlässlich ist, welche Quelle überwiegt und welche kaum vorkommt. ",
      "Unterschiede von zehn Punkten zu einer Vergleichsgruppe bedeuten nichts."),
    h("p", { style: "max-width:76ch" },
      "Geprüft wurde das Verfahren an Fundgruppen, die aus den Quellen herausgenommen und wie eine fremde Probe ",
      "geschätzt wurden: Funde der dänischen Kaiserzeit kamen auf 82 bis 106 % Nordgermanen, mittelalterliche Polen ",
      "auf 80 bis 110 % Slawen. Bei heutigen Menschen stimmen die Ergebnisse mit dem überein, was aus der Forschung ",
      "bekannt ist – Isländer sind die nördlichsten, Franzosen überwiegend mitteleuropäisch-eisenzeitlich, Polen ",
      "überwiegend slawisch, Italiener und Griechen stark vom Mittelmeerraum geprägt."),
    h("div", { class: "notice" },
      "Drei Grenzen des Modells. Erstens: Aus Norddeutschland gibt es vor dem Mittelalter kein Erbgut, weil die ",
      "Toten verbrannt wurden; die Germanen sind deshalb nur über ihre Nachbarn im Norden vertreten. Zweitens: Die ",
      "Menschen der Hallstatt- und La-Tène-Kultur waren untereinander verschieden, die Quelle ist ihr Mittel. ",
      "Drittens: Für baltische, finno-ugrische, kaukasische und außereuropäische Herkunft fehlen Quellen; das Tool ",
      "meldet dann, dass das Modell nicht passt, statt Zahlen auszugeben."),
    h("p", { class: "kv" },
      `Grundlage: ${nf.format(d.snps)} SNPs` +
      (d.snps_imputed ? ", großteils aus der Imputation (nur Genotypen mit mindestens 99 % Sicherheit)" : "") +
      `; Skelettfunde: ${d.components.map((c) => `${c.individuals} ${c.name}`).join(", ")}. `,
      "Verfahren: qpAdm mit benachbarten Fundgruppen als Bezug. Quellen: Antonio et al. 2019 (Science 366:708), ",
      "Patterson et al. 2022 (Nature 601:588), Gretzinger et al. 2022 (Nature 610:112), Stolarek et al. 2023 ",
      "(Genome Biol 24:173), Speidel et al. 2025 (Nature 637:118); Daten: Mallick et al. 2024 (Sci Data 11:182)."),
  ];
}

function deepAncestry(d) {
  const head = [
    h("h2", {}, "Tiefe Abstammung: Vorfahren aus der Vorgeschichte"),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Fast alle heutigen Europäer stammen von drei Gruppen ab, die nacheinander nach Europa kamen. Hier wird dein ",
      "Erbgut mit dem aus Skelettfunden dieser Gruppen verglichen (Allen Ancient DNA Resource)."),
  ];
  if (!d) {
    return [...head, h("p", { class: "muted", style: "max-width:76ch" },
      "Noch nicht berechnet. Server beenden und ", h("code", {}, "dnareader build-reference"), " ausführen.")];
  }
  if (!d.available) return [...head, h("div", { class: "notice" }, d.reason)];
  const whole = (x) => `${Math.round(x * 100)} %`;
  // Vergleichswerte sind im selben Modell gerechnet wie die eigene Probe (d.model nennt die
  // Zusatzquellen); ältere Ergebnisse kennen nur das Modell mit drei Gruppen.
  const extras = d.components.slice(3);
  const sharesOf = (p) => (p.models ? p.models[d.model || ""] : p.shares);
  const table = (rows, columns, extra) => h("div", { class: "table-wrap" }, h("table", { class: "results static" },
    h("thead", {}, h("tr", {}, ["", ...columns.map((c) => c.name), extra ? "Aus der Forschung" : null]
      .filter((t) => t != null).map((t) => h("th", {}, t)))),
    h("tbody", {}, rows.map((r) => h("tr", {},
      h("td", {}, r.name, h("span", { class: "muted" },
        ` · ${r.n} ${extra ? "Funde" : r.n === 1 ? "Person" : "Personen"}${r.array ? " (Array)" : ""}`)),
      (extra ? r.shares : sharesOf(r)).map((x) => h("td", { class: "num" }, whole(x))),
      extra ? h("td", { class: "muted" }, r.known) : null)))));
  const populations = d.reference.populations.filter(sharesOf)
    .sort((a, b) => sharesOf(a)[2] - sharesOf(b)[2]);
  return [
    ...head,
    h("div", { class: "panel bars" }, d.components.flatMap((c) => [
      h("span", {}, c.name, h("small", { class: "muted" }, ` · ${c.period}`)),
      h("span", { class: "track" }, h("span", { class: "fill", style: `width:${100 * c.share}%;background:var(--accent)` })),
      h("span", { class: "num" }, whole(c.share)),
      h("span", { class: "num muted" }, `${Math.round(c.low * 100)}–${Math.round(c.high * 100)} %`),
    ])),
    h("h3", {}, "Was das bedeutet"),
    h("dl", { class: "glossary" }, d.components.flatMap((c) => [h("dt", {}, c.name), h("dd", {}, c.text)])),
    h("p", { style: "max-width:76ch" },
      "Die drei großen Gruppen lebten vor 5.000 bis über 8.000 Jahren. Die Anteile sagen deshalb nichts über Länder ",
      "oder Völker von heute; sie zeigen, wie stark jede Wurzel in deinem Erbgut vertreten ist. Im Norden und Osten ",
      "Europas überwiegt der Anteil der Steppenhirten, im Süden der der frühen Bauern."),
    extras.length ? h("div", { class: "notice" },
      `Bei dir ${extras.length === 1 ? "kommt eine weitere Quelle" : "kommen weitere Quellen"} hinzu `,
      `(${extras.map((c) => c.name).join(", ")}), weil ${extras.length === 1 ? "sie einen deutlichen Beitrag leistet" : "sie deutliche Beiträge leisten"}. `,
      d.simple ? "Im einfachen Modell mit nur den drei großen Gruppen ergäbe sich: " +
        d.components.slice(0, 3).map((c, i) => `${c.name} ${whole(d.simple[i])}`).join(", ") +
        ". Diese Zahlen beschreiben dein Erbgut schlechter; die zusätzliche Herkunft verteilt sich dort auf die drei Gruppen."
        : "Mit nur den drei großen Gruppen lässt sich dein Erbgut nicht beschreiben.") : null,
    h("h3", {}, "Zum Vergleich: heutige Bevölkerungen"),
    table(populations, d.components, false),
    h("p", { class: "kv" }, "Deine Werte: ",
      d.components.map((c) => `${c.name} ${whole(c.share)}`).join(" · "), ". ",
      "Die Vergleichswerte sind mit denselben Quellen gerechnet wie deine. ",
      populations.some((p) => p.array) ? "„Array“ heißt: aus einem Datensatz mit rund einem Viertel der SNPs, " +
        "daher etwas ungenauer. " : "",
      "Deutschland ist in den Datensätzen nicht vertreten."),
    h("h3", {}, "Wie das einzuschätzen ist"),
    h("p", { style: "max-width:76ch" },
      "Die Spanne hinter jedem Balken umfasst die statistische Unsicherheit (90 %) und die Abhängigkeit von der ",
      "Auswahl der Vergleichsgruppen aus der Vorgeschichte. Andere vertretbare Rechenwege verschieben die Werte um ",
      "ein bis zwei Prozentpunkte; Unterschiede von wenigen Punkten zu einer Vergleichsbevölkerung bedeuten deshalb ",
      "nichts. Das Verfahren (qpAdm) ist das in der Forschung übliche. Geprüft wurde es hier an vorgeschichtlichen ",
      "Gruppen, deren Zusammensetzung bekannt ist:"),
    table(d.reference.checks, d.components.slice(0, 3), true),
    h("div", { class: "notice" },
      "Das Modell ist eine bewährte Vereinfachung. Die Gruppen sind selbst aus älteren hervorgegangen, und nicht ",
      "jede spätere Wanderung hat eine eigene Quelle. Für Menschen mit Vorfahren aus Afrika, Asien oder Amerika gilt ",
      "es nicht; das Tool meldet dann, dass das Modell nicht passt, statt Zahlen auszugeben."),
    h("p", { class: "kv" },
      `Grundlage: ${nf.format(d.snps)} SNPs` +
      (d.snps_imputed ? ", großteils aus der Imputation (nur Genotypen mit mindestens 99 % Sicherheit)" : "") +
      `; Skelettfunde: ${d.components.map((c) => `${c.individuals} ${c.name}`).join(", ")}. `,
      "Quellen: Lazaridis et al. 2014 (Nature 513:409), Haak et al. 2015 (Nature 522:207), ",
      "Lazaridis et al. 2016 (Nature 536:419), Lamnidis et al. 2018 (Nat Commun 9:5018); Daten: Mallick et al. 2024 ",
      "(Sci Data 11:182)."),
  ];
}

function originSection(o) {
  if (!o) return null;
  const span = (x) => (x.high - x.low < 0.005 ? "" : `${Math.round(x.low * 100)}–${Math.round(x.high * 100)} %`);
  const rows = (items, sub) => h("div", { class: "panel bars" }, items.filter((x) => x.share >= 0.01).flatMap((x) => [
    h("span", {}, x.name, sub && x.populations ? h("small", { class: "muted" }, ` (${x.populations.join(", ").replaceAll("_", " ")})`) : null),
    h("span", { class: "track" }, h("span", { class: "fill", style: `width:${100 * x.share}%;background:var(--accent)` })),
    h("span", { class: "num" }, pct(x.share, 0)),
    h("span", { class: "num muted" }, span(x)),
  ]));
  return [
    h("h3", {}, "Herkunftsregionen"),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Welchen Regionen dein Genom am meisten ähnelt, ausgedrückt als Anteile. Oben die Großräume, darunter die ",
      "einzelnen Regionen mit den Populationen, aus denen sie gebildet sind."),
    rows(o.macro, false),
    rows(o.regions, true),
    h("div", { class: "notice" },
      "Wie das einzuschätzen ist: Zur Probe wurden Referenzpersonen mit bekannter Herkunft aus einer einzigen Region ",
      `wie Fremde eingeordnet. Im Mittel wurden ihnen ${pct(o.accuracy.own_region, 0)} ihrer eigenen Region und `,
      `${pct(o.accuracy.own_macro, 0)} ihrem Großraum zugeschrieben – die Großräume sind also deutlich belastbarer als `,
      "die einzelnen Regionen. Zwei Dinge kann das Verfahren grundsätzlich nicht unterscheiden: ob jemand aus einer ",
      "Gegend stammt, die genetisch zwischen zwei Regionen liegt, oder ob er Vorfahren aus beiden hat. Deutschland ist ",
      "im Datensatz nicht vertreten; Menschen von dort erscheinen typischerweise als Mischung der Nachbarregionen. ",
      "Anbieter wie MyHeritage vergleichen mit eigenen, nicht öffentlichen Kundendaten und anderen Kategorien; ihre ",
      "Prozentzahlen sind deshalb nicht direkt vergleichbar und ebenfalls Schätzungen."),
  ];
}

function lineageSection(l) {
  if (!l) {
    return [h("h2", {}, "Elternlinien und homozygote Abschnitte"),
      h("p", { class: "muted", style: "max-width:76ch" }, "Noch nicht berechnet. Server beenden und ",
        h("code", {}, "dnareader build-reference"), " ausführen.")];
  }
  const { y, mt, roh } = l;
  const share = roh.share;
  const rohVerdict = share < 0.02
    ? "Das liegt im üblichen Bereich für Kinder nicht verwandter Eltern (meist unter 2 %)."
    : share < 0.05
      ? "Das liegt über dem Üblichen (meist unter 2 %). So etwas kommt vor, wenn die Eltern entfernt verwandt sind oder beide aus einer kleinen, lange abgeschlossenen Bevölkerung stammen."
      : "Das liegt deutlich über dem Üblichen (meist unter 2 %). Zum Vergleich: Bei Kindern von Cousin und Cousine ersten Grades werden im Mittel 6,25 % erwartet.";
  return [
    h("h2", {}, "Väterliche Linie (Y-Chromosom)"),
    y.available
      ? [h("div", { class: "panel" },
          h("div", { class: "value-line" }, h("strong", {}, y.by_snp), h("span", { class: "muted" }, ` · ${y.ycc}`)),
          y.origin ? h("p", {}, `Hauptast ${y.branch}: heute am häufigsten in ${y.origin}.`) : null),
        h("p", { class: "muted", style: "max-width:76ch" },
          "Was das bedeutet: Das Y-Chromosom geht fast unverändert vom Vater auf den Sohn über. Die Haplogruppe benennt ",
          "den Ast im weltweiten Stammbaum der Vaterlinien, auf dem deine direkte väterliche Linie liegt – also Vater, ",
          "dessen Vater und so weiter."),
        h("p", { class: "muted", style: "max-width:76ch" },
          "Wie das einzuschätzen ist: Die Zuordnung zum Hauptast ist sicher. Sie beschreibt aber nur eine einzige von ",
          "sehr vielen Ahnenlinien und sagt nichts über die übrige Abstammung, über Gesundheit oder Eigenschaften. ",
          `Grundlage sind ${nf.format(y.snps)} Y-SNPs und ein Stammbaum von 2016; neuere Bäume verzweigen feiner.`)]
      : h("p", { class: "muted" }, y.reason),
    h("h2", {}, "Mütterliche Linie (mitochondriale DNA)"),
    h("p", { class: "muted", style: "max-width:76ch" }, mt.reason),
    h("h2", {}, "Homozygote Abschnitte"),
    h("div", { class: "tiles" },
      tile("Anteil am Genom", pct(share, 2), `${num(roh.total_mb, 1)} Mb in ${roh.segments} Abschnitten`),
      tile("Längster Abschnitt", `${num(roh.longest_mb, 1)} Mb`, "ab 1,5 Mb gezählt"),
      tile("Lange Abschnitte", roh.long_segments, "über 8 Mb")),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Was das bedeutet: Auf diesen Strecken sind beide Genkopien identisch, weil Mutter und Vater sie von einem ",
      "gemeinsamen Vorfahren geerbt haben. Kurze Abschnitte hat jeder Mensch; sie stammen von sehr weit zurückliegenden ",
      "gemeinsamen Vorfahren."),
    h("p", { style: "max-width:76ch" }, "Wie das einzuschätzen ist: ", rohVerdict,
      " Lange Abschnitte über 8 Mb deuten auf gemeinsame Vorfahren in den letzten Generationen. ",
      "Gesundheitlich ist das für sich genommen ohne Bedeutung; es erhöht nur die Chance, dass eine rezessive Anlage doppelt vorliegt."),
  ];
}

function fineAncestry(f, axes) {
  const head = h("h2", {}, "Feinere Einordnung innerhalb Westeurasiens");
  if (!f) {
    return [head, h("p", { class: "muted", style: "max-width:76ch" },
      "Noch nicht berechnet. Server beenden und ", h("code", {}, "dnareader build-reference"),
      " ausführen; fehlt die Human-Origins-Referenz, lädt ", h("code", {}, "dnareader fetch-reference"), " sie nach.")];
  }
  if (!f.available) return [head, h("div", { class: "notice" }, f.reason)];
  const label = (p) => `${p.group.replaceAll("_", " ")} (${p.country})`;
  const regionColor = (name) => SERIES_COLORS[f.pca.populations.findIndex((p) => p.name === name) % SERIES_COLORS.length];
  return [
    head,
    h("p", { class: "muted", style: "max-width:76ch" },
      `Vergleich mit ${nf.format(f.reference_samples)} heutigen Menschen aus ${f.populations} Populationen Europas, des Kaukasus, `,
      "des Nahen Ostens und Nordafrikas (Human-Origins-Datensatz). Die Populationsnamen stammen aus dem Datensatz."),
    originSection(f.origin),
    h("h3", {}, "Genetisch nächste Populationen"),
    h("div", { class: "panel" }, h("ol", { class: "plain" }, f.nearest.map((p) =>
      h("li", {}, label(p), h("span", { class: "muted" }, ` · Abstand ${num(p.distance, 4)} · ${p.n} Referenzpersonen`))))),
    h("p", { class: "muted", style: "max-width:76ch" },
      `Zum Vergleich: Referenzpersonen liegen im Mittel ${num(f.spread, 4)} vom Mittelpunkt ihrer eigenen Population entfernt. `,
      "Abstände in dieser Größenordnung bedeuten also „passt in diese Population“."),
    h("h3", {}, "Mischungsmodell"),
    f.mixture.length === 1
      ? h("p", { style: "max-width:76ch" },
          "Deine Position passt zu einer einzelnen Population: ", h("strong", {}, label(f.mixture[0])),
          ". Eine Mischung mehrerer Populationen erklärt sie nicht deutlich besser.")
      : [h("div", { class: "panel bars" }, f.mixture.flatMap((p) => [
          h("span", {}, label(p)),
          h("span", { class: "track" }, h("span", { class: "fill", style: `width:${100 * p.share}%;background:${regionColor(p.region)}` })),
          h("span", { class: "num" }, pct(p.share, 0)),
          h("span", { class: "num muted" }, `${Math.round(p.low * 100)}–${Math.round(p.high * 100)} %`),
        ])),
        h("p", {}, "Nach Regionen zusammengefasst: ",
          f.regions.map((r) => `${r.name} ${pct(r.share, 0)}`).join(" · "))],
    h("div", { class: "notice" },
      "Das Modell beschreibt deine Position auf der genetischen Karte als gewichtetes Mittel von höchstens drei ",
      "Populationen und nimmt eine weitere nur hinzu, wenn sie die Position deutlich besser trifft. Bei mehreren ",
      "Anteilen zeigt die Spanne (5. bis 95. Perzentil bei wiederholtem Ziehen der Referenzpersonen), wie stabil ",
      "ein Anteil ist. Eine Population in der Liste heißt „genetisch ähnlich“, nicht „Vorfahren von dort“. ",
      "Deutschland selbst ist im Datensatz nicht vertreten."),
    scatter(f.pca, axes, "Westeurasien", (p, i) => SERIES_COLORS[i % SERIES_COLORS.length],
      f.pca.populations.map((p, i) => ({ color: SERIES_COLORS[i % SERIES_COLORS.length], label: p.name }))),
    h("p", { class: "kv" },
      `Grundlage: ${nf.format(f.snps)} SNPs im Abstand von mindestens 25.000 Basen` +
      (f.snps_imputed ? ", teils aus der Imputation (nur Genotypen mit mindestens 99 % Sicherheit)." : ".")),
  ];
}

function scatter(pca, ax, title, colorOf, legend) {
  const W = 720, H = 440, pad = { l: 56, r: 16, t: 16, b: 44 };
  const svg = (tag, attrs, ...kids) => {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    el.append(...kids);
    return el;
  };
  const xs = [...pca.samples.map((p) => p[ax]), pca.user[ax]];
  const ys = [...pca.samples.map((p) => p[ax + 1]), pca.user[ax + 1]];
  const span = (v) => { const lo = Math.min(...v), hi = Math.max(...v), m = (hi - lo) * 0.05 || 1; return [lo - m, hi + m]; };
  const [x0, x1] = span(xs), [y0, y1] = span(ys);
  const X = (v) => pad.l + ((v - x0) / (x1 - x0)) * (W - pad.l - pad.r);
  const Y = (v) => H - pad.b - ((v - y0) / (y1 - y0)) * (H - pad.t - pad.b);
  const colors = pca.populations.map(colorOf);
  const text = (x, y, anchor, content, extra = {}) => {
    const el = svg("text", { x, y, "text-anchor": anchor, class: "axis", ...extra });
    el.textContent = content;
    return el;
  };
  const dots = pca.samples.map((p) => {
    const dot = svg("circle", { cx: X(p[ax]).toFixed(1), cy: Y(p[ax + 1]).toFixed(1), r: 2.6,
      fill: colors[p[4]], "fill-opacity": 0.55 });
    const tip = svg("title", {});
    tip.textContent = pca.populations[p[4]].name;
    dot.append(tip);
    return dot;
  });
  const ux = X(pca.user[ax]), uy = Y(pca.user[ax + 1]);
  const axisLabel = (i) => `PC${i + 1} (${pct(pca.explained[i], 1)} der Varianz)`;
  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `${title}: Streudiagramm der Hauptkomponenten ${ax + 1} und ${ax + 2}` },
    svg("rect", { x: pad.l, y: pad.t, width: W - pad.l - pad.r, height: H - pad.t - pad.b, class: "plot" }),
    ...dots,
    svg("circle", { cx: ux, cy: uy, r: 9, class: "you-halo" }),
    svg("circle", { cx: ux, cy: uy, r: 6, class: "you" }),
    text(ux + 12, uy + 4, "start", "Du", { class: "axis you-label" }),
    text((pad.l + W - pad.r) / 2, H - 10, "middle", axisLabel(ax)),
    text(14, (pad.t + H - pad.b) / 2, "middle", axisLabel(ax + 1),
      { transform: `rotate(-90 14 ${(pad.t + H - pad.b) / 2})` }));
  return h("figure", { class: "panel chart" },
    h("figcaption", {}, title),
    chart,
    h("div", { class: "legend" }, legend.map((l) =>
      h("span", {}, h("i", { style: `background:${l.color}` }), l.label))));
}

// ---------- GWAS-Katalog ----------

async function loadGwas(append = false) {
  const g = state.gwas;
  const offset = append ? g.result.rows.length : 0;
  const params = new URLSearchParams({ q: g.q, kind: g.kind, carried: g.carried, sort: g.sort, offset });
  const page = await api("/api/gwas?" + params);
  g.result = append ? { ...page, rows: [...g.result.rows, ...page.rows] } : page;
  render();
}

function gwasView() {
  const g = state.gwas;
  if (!g.result) { loadGwas(); return [h("h1", {}, "GWAS-Katalog"), h("p", { class: "muted" }, "Lädt …")]; }
  const head = [
    h("h1", {}, "GWAS-Katalog"),
    h("p", { class: "lead" },
      "Veröffentlichte, genomweit signifikante Assoziationen zu SNPs auf deinem Chip. Eine einzelne Assoziation ",
      "verschiebt ein Risiko meist nur geringfügig; die Merkmalsnamen stammen unverändert aus dem englischen Katalog."),
  ];
  if (!g.result.available) return [...head, FETCH_HINT()];

  const input = h("input", { type: "search", value: g.q, "aria-label": "Merkmal, Gen oder rsID",
    placeholder: "Merkmal, Gen oder rsID – z. B. migraine, FTO, rs7903146" });
  const select = (key, options) => h("select", { "aria-label": key,
    onchange: (e) => { g[key] = e.target.value; loadGwas(); } },
    Object.entries(options).map(([v, label]) => h("option", { value: v, selected: g[key] === v }, label)));
  const controls = h("form", { class: "search wide", onsubmit: (e) => { e.preventDefault(); g.q = input.value; loadGwas(); } },
    input,
    select("kind", { or: "Krankheitsrisiken (Odds Ratio)", beta: "Messgrößen (Beta)", alle: "Alle" }),
    select("sort", { effekt: "nach Effekt", p: "nach p-Wert", merkmal: "nach Merkmal" }),
    h("label", { class: "check" }, h("input", { type: "checkbox", checked: g.carried,
      onchange: (e) => { g.carried = e.target.checked; loadGwas(); } }), "nur getragene Effekt-Allele"),
    h("button", { class: "primary" }, "Suchen"));

  const rows = g.result.rows;
  const effect = (r) => r.effect == null ? "–" : r.is_beta
    ? `β ${num(r.effect, 3)} ${(r.ci_text || "").replace(/^\[[^\]]*\]\s*/, "")}` : `OR ${num(r.effect)}`;
  return [
    ...head,
    h("div", { class: "notice" },
      "„Effekt-Allel“ ist das Allel, für das die Studie den Effekt angibt (bei Odds Ratios das Risiko-Allel). Die Strang-Angabe stammt aus den Originalstudien und ist nicht immer einheitlich; ",
      "bei A/T- und C/G-SNPs kann die Zählung der Kopien falsch sein."),
    controls,
    h("p", { class: "muted" }, `${nf.format(g.result.total)} Treffer`,
      g.result.hidden ? ` · ${nf.format(g.result.hidden)} weitere gehören zu verdeckten Themen` : ""),
    rows.length ? h("div", { class: "table-wrap" }, h("table", { class: "results static" },
      h("thead", {}, h("tr", {}, ["Merkmal", "SNP", "Genotyp", "Effekt-Allel", "Kopien", "Effekt", "p-Wert", "Gen", "Studie"]
        .map((t) => h("th", {}, t)))),
      h("tbody", {}, rows.map((r) => h("tr", {},
        h("td", {}, r.trait),
        h("td", { class: "mono" }, h("a", { href: "#explorer/" + r.rsid }, r.rsid)),
        h("td", { class: "mono" }, r.genotype),
        h("td", { class: "mono" }, r.risk_allele),
        h("td", {}, r.copies),
        h("td", { style: "white-space:nowrap" }, effect(r)),
        h("td", { style: "white-space:nowrap" }, sci(r.p_value)),
        h("td", {}, r.gene || "–"),
        h("td", {}, h("a", { href: "https://pubmed.ncbi.nlm.nih.gov/" + r.pubmed_id, target: "_blank",
          rel: "noopener noreferrer" }, `${r.author} ${r.year}`))))))) : null,
    rows.length < g.result.total
      ? h("p", {}, h("button", { onclick: () => loadGwas(true) }, "Weitere laden")) : null,
  ];
}

// ---------- SNP-Explorer ----------

function explorer() {
  const deepLink = location.hash.split("/")[1];
  if (deepLink && state.snp?.rsid !== deepLink && state.query !== deepLink) {
    state.query = deepLink;
    runSearch(deepLink, true);
  }
  const input = h("input", { type: "search", value: state.query, "aria-label": "Suche",
    placeholder: "rs4988235 · 2:136608646 · 1:1000000-1100000 · HFE" });
  const form = h("form", { class: "search", onsubmit: (e) => {
    e.preventDefault();
    state.query = input.value;
    history.replaceState(null, "", "#explorer");
    runSearch(input.value, false);
  } }, input, h("button", { class: "primary" }, "Suchen"));

  const out = [
    h("h1", {}, "SNP-Explorer"),
    h("p", { class: "lead" }, "Suche nach rsID, Position, Bereich oder dem Gen eines kuratierten Befunds."),
    form,
  ];
  if (state.results) {
    const rows = state.results.rows;
    out.push(rows.length
      ? h("div", { class: "table-wrap" }, h("table", { class: "results" },
          h("thead", {}, h("tr", {}, ["rsID", "Chromosom", "Position", "Genotyp", ""].map((t) => h("th", {}, t)))),
          h("tbody", {}, rows.map((r) => h("tr", {
            class: state.snp?.rsid === r.rsid ? "active" : null, tabindex: 0,
            onclick: () => openSnp(r.rsid),
            onkeydown: (e) => e.key === "Enter" && openSnp(r.rsid) },
            h("td", { class: "mono" }, r.rsid), h("td", {}, r.chrom), h("td", {}, nf.format(r.pos)),
            h("td", { class: "mono" }, r.genotype || "No-Call"),
            h("td", { class: "muted" }, r.curated ? "kuratiert" : ""))))))
      : h("p", { class: "muted", style: "margin-top:1rem" },
          "Kein Treffer. Der SNP ist nicht auf dem Chip oder die Suche passt zu keinem kuratierten Gen."));
  }
  if (state.snp) out.push(snpDetail(state.snp));
  return out;
}

async function runSearch(q, openFirst) {
  state.snp = null;
  state.results = await api("/api/search?q=" + encodeURIComponent(q));
  if (openFirst && /^rs\d+$/i.test(q)) state.snp = await api("/api/snp/" + encodeURIComponent(q));
  render();
}

async function openSnp(rsid) {
  state.snp = await api("/api/snp/" + encodeURIComponent(rsid));
  render();
}

function snpDetail(s) {
  const ext = (label, url) => h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, label);
  const topicTitle = (id) => state.data.topics.find((t) => t.id === id)?.title || id;
  return h("section", { class: "panel snp-detail" },
    h("h2", { style: "margin-top:0" }, s.rsid),
    s.on_chip
      ? [h("div", { class: "gt" }, s.genotype || "No-Call"),
         h("p", { class: "muted" }, `Chromosom ${s.chrom}, Position ${nf.format(s.pos)} (GRCh37, Plus-Strang)`)]
      : h("p", {}, "Dieser SNP ist nicht auf dem Chip."),
    s.related.length ? h("ul", { class: "plain" }, s.related.map((r) => r.hidden_topic
      ? h("li", {}, "Gehört zum verdeckten Thema „", topicTitle(r.hidden_topic), "“. Die Deutung erscheint erst nach dem Aufdecken unter ",
          h("a", { href: "#gesundheit" }, "Gesundheit"), ".")
      : h("li", {}, h("a", { href: "#" + (ROUTES.find((x) => x.category === r.category)?.id || "uebersicht") }, r.title),
          r.variant ? ` (${r.variant})` : ""))) : null,
    s.clinvar.entries.length || s.clinvar.hidden ? [
      h("h3", {}, "ClinVar"),
      h("ul", { class: "plain" }, s.clinvar.entries.map((c) => h("li", {},
        `${c.ref}>${c.alt}: ${c.significance} (${c.stars} von 4 Sternen) – `,
        ext(c.name, `https://www.ncbi.nlm.nih.gov/clinvar/variation/${c.variation_id}/`),
        c.copies == null ? "" : c.copies ? ` · du trägst ${c.copies} ${c.copies === 1 ? "Kopie" : "Kopien"} dieses Allels`
          : " · dieses Allel trägst du nicht"))),
      s.clinvar.hidden ? h("p", { class: "muted" }, `${s.clinvar.hidden} Einträge gehören zu verdeckten Themen.`) : null,
    ] : null,
    s.gwas.entries.length || s.gwas.hidden ? [
      h("h3", {}, "GWAS-Katalog"),
      h("ul", { class: "plain" }, s.gwas.entries.slice(0, 15).map((a) => h("li", {},
        `${a.trait}: Effekt-Allel ${a.risk_allele}`,
        a.copies == null ? "" : ` (${a.copies} ${a.copies === 1 ? "Kopie" : "Kopien"})`,
        a.effect == null ? "" : `, ${a.is_beta ? "β" : "OR"} ${num(a.effect, 3)}`, `, p = ${sci(a.p_value)} – `,
        ext(`${a.author} ${a.year}`, "https://pubmed.ncbi.nlm.nih.gov/" + a.pubmed_id)))),
      s.gwas.entries.length > 15 ? h("p", { class: "muted" }, `und ${s.gwas.entries.length - 15} weitere Assoziationen`) : null,
      s.gwas.hidden ? h("p", { class: "muted" }, `${s.gwas.hidden} Assoziationen gehören zu verdeckten Themen.`) : null,
    ] : null,
    h("p", { class: "kv" }, "Nachschlagen (öffnet externe Seiten): ",
      ext("dbSNP", "https://www.ncbi.nlm.nih.gov/snp/" + s.rsid), " · ",
      ext("SNPedia", "https://www.snpedia.com/index.php/" + s.rsid), " · ",
      ext("ClinVar", "https://www.ncbi.nlm.nih.gov/clinvar/?term=" + s.rsid)));
}

window.addEventListener("hashchange", () => { state.filter = "alle"; state.reliability = "alle"; render(); main.focus(); });
refresh().catch((e) => main.replaceChildren(h("div", { class: "notice error" }, "Fehler: " + e.message)));
