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
  ancestry: { status: null, axes: 0, timer: null, map: null, animate: false, open: new Set() },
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

// Bausteine der Abstammungsseite: erst das eigene Ergebnis in einem Satz, dann die Zahlen,
// und alles zum Nachlesen eingeklappt.
const takeaway = (...text) => h("div", { class: "takeaway" },
  h("span", { class: "takeaway-label" }, "Bei dir"), h("p", {}, text));

// Aufklappbarer Abschnitt, der beim Neuzeichnen der Seite offen bleibt
function more(id, title, ...content) {
  const open = state.ancestry.open;
  const el = h("details", { class: "more", open: open.has(id) }, h("summary", {}, title), h("div", {}, content));
  el.addEventListener("toggle", () => (el.open ? open.add(id) : open.delete(id)));
  return el;
}

const listText = (items) => (items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} und ${items.at(-1)}`);
const whole = (x) => `${Math.round(x * 100)} %`;

// Die Vergleichsgruppen, deren Anteile den eigenen am nächsten liegen
const closest = (own, rows, sharesOf, count) => rows.filter(sharesOf)
  .map((r) => ({ r, d: sharesOf(r).reduce((sum, x, i) => sum + Math.abs(x - (own[i] || 0)), 0) }))
  .sort((x, y) => x.d - y.d).slice(0, count).map((x) => x.r);

// Namen für die Herkunft einer Vergleichsgruppe (Land der Beprobung, auf Deutsch)
const PLACE_NAMES = { "Vereinigtes Königreich": "Großbritannien", "Bosnia-Herzegovina": "Bosnien und Herzegowina" };
const placeName = (p) => (p.group === "CEU" ? "Nordwesteuropäer (in den USA beprobt)" : PLACE_NAMES[p.country] || p.country);

// Länder, die im Deutschen einen Artikel tragen: [Artikel, Form nach „aus“/„in“]
const DATIVE = {
  "Vereinigtes Königreich": ["dem ", "Vereinigten Königreich"], "Niederlande": ["den ", "Niederlanden"],
  "Schweiz": ["der ", "Schweiz"], "Türkei": ["der ", "Türkei"], "Ukraine": ["der ", "Ukraine"],
  "Slowakei": ["der ", "Slowakei"], "Republik Moldau": ["der ", "Republik Moldau"], "USA": ["den ", "USA"],
  "Irak": ["dem ", "Irak"], "Iran": ["dem ", "Iran"], "Libanon": ["dem ", "Libanon"], "Jemen": ["dem ", "Jemen"],
};
const dative = (name) => (DATIVE[name] ? DATIVE[name].join("") : name);
// „in dem“ wird zu „im“, „in den/der“ bleibt
const inPlace = (name) => `in ${dative(name)}`.replace("in dem ", "im ");

// Die Herkunftsaussage aus ancestry_origin.py. Ein Land steht nur dort, wo es belegt ist:
// Gemessen an Ländern, die wie Deutschland keine eigene Vergleichsgruppe haben, trifft die
// Länderangabe sonst nur in 6 % der Fälle.
function originHeadline(s) {
  const o = s.origin;
  const fine = s.fine && s.fine.available ? s.fine : null;
  const r = s.result;
  const km = (x) => nf.format(Math.round(x / 10) * 10);
  const world = r.superpopulations.filter((x) => x.share >= 0.5);
  let headline, text;
  if (o && o.kind === "direkt") {
    const article = DATIVE[o.country] ? DATIVE[o.country][0] : "";
    const name = DATIVE[o.country] ? DATIVE[o.country][1] : o.country;
    headline = ["Dein Erbgut passt zu Herkunft aus ", article, h("span", { class: "gradient-text" }, name), "."];
    text = [
      `Du stehst der Vergleichsgruppe aus ${dative(o.closest.country)} so nah wie ihre eigenen Mitglieder `,
      `(${o.closest.group.replaceAll("_", " ")}). Das ist die deutlichste Aussage, die ein einzelnes Erbgut hergibt: `,
      "Wo es für eine Gegend eine eigene Vergleichsgruppe gibt und du ihr so nahestehst, stammst du mit großer ",
      `Wahrscheinlichkeit von dort. Der Schwerpunkt deiner Herkunft liegt ${inPlace(o.centre_country || o.country)}, `,
      `auf rund ${km(o.error_km)} km genau.`,
    ];
  } else if (o && o.kind === "dazwischen" && o.between.length >= 2) {
    headline = ["Dein Erbgut passt in den Raum zwischen ",
      h("span", { class: "gradient-text" }, listText(o.between.map(dative))), "."];
    text = [
      o.centre_country
        ? [`Der Schwerpunkt liegt dabei ${inPlace(o.centre_country)}`, o.region ? ` (${o.region.name})` : "", ". "]
        : "",
      "Ein Land kann dir das Tool trotzdem nicht zuschreiben, und es tut es bewusst nicht: Keine der ",
      "Vergleichsgruppen liegt dir so nah wie ihren eigenen Mitgliedern, du liegst zwischen ihnen. Für Deutschland, ",
      "Österreich, die Niederlande, Dänemark und die Schweiz gibt es in den frei verfügbaren Daten überhaupt keine ",
      "eigenen Gruppen – wer von dort stammt, erscheint immer so. Genau das zeigen die Abschnitte darunter.",
    ];
  } else if (o && o.region) {
    headline = ["Deine Herkunft liegt in ", h("span", { class: "gradient-text" }, o.region.name), "."];
    text = ["Genauer geben es die Daten nicht her: Die nächsten Vergleichsbevölkerungen liegen nicht so um deinen ",
      "Schwerpunkt herum, dass sich eine engere Gegend eingrenzen ließe."];
  } else if (world.length) {
    headline = ["Deine Herkunft liegt in ", h("span", { class: "gradient-text" }, listText(world.map((x) => x.name))), "."];
    text = ["Für eine feinere Einordnung innerhalb dieser Region fehlen passende Vergleichsdaten."];
  } else {
    return null;
  }
  const roots = o && o.roots && o.roots.length ? o.roots : [];
  return h("section", { class: "hero compact origin" },
    h("div", { class: "hero-text" },
      h("p", { class: "eyebrow" }, "Deine Herkunft"),
      h("h1", { class: "display" }, headline),
      h("p", { class: "lead" }, text),
      roots.length ? h("div", { class: "roots" },
        h("span", { class: "roots-label" }, "Historisch am nächsten"),
        h("ol", {}, roots.map((x) => h("li", {}, x.name))),
        h("p", { class: "muted" }, "Die Fundgruppen aus Eisenzeit und Mittelalter, deren Mischung aus Germanen, ",
          "Kelten, Slawen und Mittelmeerraum deiner am ähnlichsten ist. Auch hier gilt: ähnlich, nicht ",
          "„Vorfahren von dort“ – die Spannen sind breit, siehe unten.")) : null),
    o && (o.centre_country || o.country) && fine ? miniMap(s, o) : null);
}

// Kleine Karte im Kopf: nur der Schwerpunkt, ohne Legende (die große Karte folgt weiter unten)
function miniMap(s, o) {
  const place = s.fine.location, map = state.ancestry.map;
  if (!map) return null;
  const west = place.lon - 14, east = place.lon + 14, south = place.lat - 9, north = place.lat + 9, W = 300;
  const squeeze = Math.cos((place.lat * Math.PI) / 180);
  const k = W / ((east - west) * squeeze), H = Math.round((north - south) * k);
  const X = (lon) => (lon - west) * squeeze * k, Y = (lat) => (north - lat) * k;
  const path = (ring) => "M" + ring.map(([lon, lat]) => `${X(lon).toFixed(1)},${Y(lat).toFixed(1)}`).join("L") + "Z";
  const radius = (o.error_km / 111.2) * k;
  return svgEl("svg", { viewBox: `0 0 ${W} ${H}`, class: "mini-map", role: "img",
    "aria-label": `Karte: Schwerpunkt deiner Herkunft in ${o.country || o.centre_country}` },
    svgEl("defs", {}, svgEl("clipPath", { id: "mini-clip" }, svgEl("rect", { x: 0, y: 0, width: W, height: H, rx: 18 }))),
    svgEl("g", { "clip-path": "url(#mini-clip)" },
      svgEl("rect", { x: 0, y: 0, width: W, height: H, class: "sea" }),
      ...map.countries.map((c) => svgEl("path", { d: c.rings.map(path).join(""),
        class: c.name === (o.country || o.centre_country) ? "land home" : "land" })),
      svgEl("circle", { cx: X(place.lon), cy: Y(place.lat), r: radius.toFixed(1), class: "reach" }),
      svgEl("circle", { cx: X(place.lon), cy: Y(place.lat), r: 6, class: "you" })));
}

function ancestrySummary(s) {
  const r = s.result;
  const deep = s.deep && s.deep.available ? s.deep : null;
  const historic = s.historic && s.historic.available ? s.historic : null;
  const fine = s.fine && s.fine.available ? s.fine : null;
  const regions = r.superpopulations.filter((x) => x.share >= 0.02).sort((x, y) => y.share - x.share);
  const near = fine ? [...new Set(fine.nearest.filter((p) => p.group !== "CEU").map(placeName))].slice(0, 4) : [];
  const ranked = historic ? [...historic.components].sort((x, y) => y.share - x.share) : [];
  const y = s.lineage && s.lineage.y && s.lineage.y.available ? s.lineage.y : null;
  const row = (label, ...text) => h("li", {}, h("span", { class: "summary-label" }, label), h("span", {}, text));
  return h("section", { class: "panel summary" },
    h("h2", {}, "Alle Ergebnisse in Kürze"),
    h("ul", {},
      row("Erdteil", regions.map((x) => `${x.name} ${pct(x.share, 0)}`).join(" · ")),
      near.length ? row("Heute am ähnlichsten", listText(near)) : null,
      historic ? row("Germanen, Kelten, Slawen", ranked.map((c) => `${c.name} ${whole(c.share)}`).join(" · ")) : null,
      deep ? row("Vorgeschichte", deep.components.map((c) => `${c.name} ${whole(c.share)}`).join(" · ")) : null,
      y ? row("Vaterlinie", `Haplogruppe ${y.by_snp}`, y.origin ? ` – heute am häufigsten in ${y.origin}` : "") : null));
}

function ancestryView() {
  const a = state.ancestry;
  const head = [
    h("h1", {}, "Abstammung"),
    h("p", { class: "lead" },
      "Woher deine Vorfahren stammen – im Vergleich mit heutigen Menschen aus aller Welt und mit Erbgut aus ",
      "Skelettfunden der letzten 45.000 Jahre."),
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
  // Die zweite Ansicht hat eine eigene Adresse (#abstammung/methode), damit „Zurück“ funktioniert
  const view = location.hash.slice(1).split("/")[1] === "methode" ? "methode" : "ergebnis";
  const tabs = h("div", { class: "filters", role: "group", "aria-label": "Ansicht" },
    [["Ergebnis", "ergebnis"], ["So wird gerechnet", "methode"]].map(([label, id]) =>
      h("button", { "aria-pressed": String(view === id), onclick: () => showAncestry(id) }, label)));
  if (view === "methode" && s.method) return [...head, tabs, methodView(s)];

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
  const regions = r.superpopulations.filter((x) => x.share >= 0.001).sort((x, y) => y.share - x.share);
  const clear = regions.filter((x) => x.share >= 0.02);
  const faint = regions.filter((x) => x.share < 0.02);

  return [
    ...head,
    s.method ? [tabs, methodTeaser(s.method)] : null,
    mismatch > 0.02 ? h("div", { class: "notice error" },
      `${pct(mismatch, 1)} der Chip-SNPs passen nicht zu den Allelen des Referenzpanels. `,
      "Build oder Strang der Datei stimmen womöglich nicht; das Ergebnis ist dann unzuverlässig.") : null,
    originHeadline(s),
    ancestrySummary(s),

    h("h2", {}, "Weltregionen"),
    takeaway(
      clear.length === 1
        ? ["Dein Erbgut weist auf Vorfahren aus einem einzigen Erdteil: ", h("strong", {}, clear[0].name), "."]
        : ["Dein Erbgut weist auf Vorfahren aus mehreren Erdteilen: ",
           h("strong", {}, listText(clear.map((x) => `${x.name} (${pct(x.share, 0)})`))), "."],
      faint.length ? ` Die kleinen Anteile darunter (${listText(faint.map((x) => x.name))}) liegen im Bereich des Rauschens ` +
        "und bedeuten für sich genommen nichts." : " Hinweise auf andere Erdteile gibt es nicht."),
    h("div", { class: "panel" }, bars(regions, (x) => REGION_COLORS[x.id])),
    more("welt-zahlen", "Wie diese Zahlen entstehen",
      h("p", {}, "Dein Erbgut wird mit 2.504 Menschen aus 26 Bevölkerungen aller Kontinente verglichen ",
        "(1000-Genomes-Projekt). Gesucht sind die Anteile, mit denen es sich am besten als Mischung dieser ",
        "Bevölkerungen erklären lässt. Die Zahl hinter ± ist der Standardfehler: Rechnet man ohne je ein ",
        "Chromosom neu, schwankt der Anteil um diesen Wert."),
      h("p", { class: "kv" },
        `Grundlage: ${nf.format(r.snps)} voneinander unabhängige SNPs, ${nf.format(r.reference_samples)} Referenzpersonen. `,
        `Allel-Abweichungen zum Panel: ${nf.format(r.mismatches.mismatched)} von ${nf.format(r.mismatches.compared)}.`)),
    more("welt-karte", "Genetische Karte der Welt ansehen",
      h("p", {}, "Jeder Punkt ist eine Referenzperson; je näher zwei Punkte, desto ähnlicher das Erbgut. Der schwarze ",
        "Ring bist du. Die Achsen sind die Richtungen, in denen sich die Menschen am stärksten unterscheiden ",
        "(Hauptkomponenten)."),
      h("div", { class: "filters" }, [["Erste und zweite Achse", 0], ["Dritte und vierte Achse", 2]].map(([label, ax]) =>
        h("button", { "aria-pressed": String(a.axes === ax), onclick: () => { a.axes = ax; render(); } }, label))),
      scatter(r.pca, a.axes, "Alle Referenzpersonen", (p) => REGION_COLORS[p.superpop],
        Object.entries(REGION_COLORS).map(([id, color]) => ({ color,
          label: r.superpopulations.find((x) => x.id === id)?.name || id }))),
      r.pca_regional ? scatter(r.pca_regional, a.axes, `Nur ${r.pca_regional.name}`,
        (p, i) => SERIES_COLORS[i % SERIES_COLORS.length],
        r.pca_regional.populations.map((p, i) => ({ color: SERIES_COLORS[i % SERIES_COLORS.length], label: p.name }))) : null),
    more("welt-populationen", "Aufteilung auf die 26 Populationen des Panels (grob)",
      h("div", { class: "panel" }, bars(pops, (x) => REGION_COLORS[x.superpop])),
      h("p", {},
        "Diese Zahlen sind keine Herkunftsangaben. Das Panel enthält für Europa nur fünf Populationen ",
        "(Nordwesteuropäer, Briten, Finnen, Iberer, Toskaner) und keine aus Mittel- oder Osteuropa. Wer aus ",
        "Deutschland stammt, liegt genetisch zwischen ihnen und wird deshalb rechnerisch aus allen fünf ",
        "zusammengesetzt – auch aus Toskanern und Iberern, ohne Vorfahren von dort."),
      h("p", {}, "Genetisch am nächsten liegen: ", r.nearest.map((p) => p.name).join(", "), ".")),

    locationSection(s.fine && s.fine.available ? s.fine.location : null, a.map),
    fineAncestry(s.fine, a.axes),
    historicAncestry(s.historic),
    deepAncestry(s.deep),
    lineageSection(s.lineage),
  ];
}

// ---------- So wird gerechnet ----------

// Zählt eine Zahl beim ersten Anzeigen hoch. Ohne Animation (Druck, reduzierte Bewegung,
// Test ohne Browser) steht sofort der Endwert da.
function counter(value, animate, format = (x) => nf.format(Math.round(x))) {
  const el = h("span", { class: "figure" }, format(value));
  const still = typeof requestAnimationFrame !== "function" || typeof matchMedia !== "function" ||
    matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!animate || still || !value) return el;
  const start = performance.now(), duration = 1100;
  const step = (now) => {
    const t = Math.min(1, (now - start) / duration);
    el.textContent = format(value * (1 - (1 - t) ** 3));
    if (t < 1) requestAnimationFrame(step);
  };
  el.textContent = format(0);
  requestAnimationFrame(step);
  return el;
}

const million = (x) => `${(x / 1e6).toLocaleString("de-DE", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} Mio.`;

// Schmaler Hinweis über dem Ergebnis: die Größenordnung der Rechnung und der Weg zur Erklärung
function showAncestry(view) {
  state.ancestry.animate = view === "methode";
  location.hash = view === "methode" ? "#abstammung/methode" : "#abstammung";
}

function methodTeaser(m) {
  const facts = [
    m.chip ? [nf.format(m.chip), "gemessene Stellen"] : null,
    m.imputation ? [million(m.imputation.imputed), "erschlossene Stellen"] : null,
    [nf.format(m.people), "heutige Vergleichsmenschen"],
    m.finds ? [nf.format(m.finds), "Skelettfunde aus 45.000 Jahren"] : null,
  ].filter(Boolean);
  return h("button", { class: "panel teaser", onclick: () => showAncestry("methode") },
    h("span", { class: "teaser-facts" }, facts.map(([value, label]) =>
      h("span", {}, h("strong", {}, value), h("small", {}, label)))),
    h("span", { class: "teaser-link" }, "So wird gerechnet", h("span", { "aria-hidden": "true" }, " ›")));
}

function methodView(s) {
  const m = s.method, a = state.ancestry;
  const animate = a.animate;
  a.animate = false;   // nur beim Öffnen der Ansicht, nicht bei jedem Neuzeichnen
  const r = s.result, fine = s.fine && s.fine.available ? s.fine : null;
  const deep = s.deep && s.deep.available ? s.deep : null;
  const historic = s.historic && s.historic.available ? s.historic : null;
  const people = m.people;
  const stat = (figure, label, sub) => h("div", { class: "panel stat" }, figure,
    h("span", { class: "label" }, label), sub ? h("span", { class: "sub" }, sub) : null);
  const step = (n, title, ...text) => h("li", { class: "panel step" },
    h("span", { class: "step-number" }, n), h("strong", {}, title), h("p", {}, text));
  const method = (icon, tint, title, question, rows) => h("article", { class: "panel method-card" },
    h("header", {}, appIcon({ icon, tint }), h("div", {}, h("strong", {}, title), h("span", { class: "muted" }, question))),
    h("dl", {}, rows.filter(Boolean).flatMap(([term, text]) => [h("dt", {}, term), h("dd", {}, text)])));
  const used = (x) => (x ? `${nf.format(x.snps)} Stellen deines Erbguts` : "noch nicht berechnet");
  const uses = { deep: "Tiefe Abstammung", historic: "Historische Abstammung" };

  return [
    h("section", { class: "hero compact" },
      h("div", { class: "hero-text" },
        h("p", { class: "eyebrow" }, "So wird gerechnet"),
        h("h1", { class: "display" }, "Dein Erbgut, gemessen an ",
          h("span", { class: "gradient-text" }, "45.000 Jahren Menschheit.")),
        h("p", { class: "lead" },
          "Jede Zahl auf dieser Seite entsteht auf deinem Rechner: aus deinen Messwerten, aus frei zugänglichen ",
          "Daten der Forschung und mit Verfahren, die in Fachzeitschriften veröffentlicht sind."),
        h("p", { class: "privacy-pill" }, icon("lock", 15), "Nichts verlässt diesen Rechner")),
      helix()),

    h("div", { class: "stats" },
      m.chip ? stat(counter(m.chip, animate), "Stellen hat der Chip gelesen",
        `${pct(m.chip_share, 2)} deines Erbguts – gezielt die Stellen, an denen sich Menschen unterscheiden`) : null,
      m.imputation ? stat(counter(m.imputation.imputed, animate, million), "Stellen daraus erschlossen",
        "aus dem Muster der Nachbarstellen, mit Angabe der Sicherheit für jede einzelne") : null,
      stat(counter(people, animate), "heutige Vergleichsmenschen",
        `${nf.format(m.panel.people)} vollständig sequenzierte Genome aller Kontinente` +
        (m.modern ? ` und ${nf.format(m.modern.people - m.modern.in_panel)} weitere Menschen aus Westeurasien` : "")),
      m.finds ? stat(counter(m.finds, animate), "Skelettfunde",
        "Erbgut aus Knochen und Zähnen, von der Eiszeit bis ins Mittelalter") : null),

    h("h2", {}, "Vom Messwert zum Ergebnis"),
    h("ol", { class: "steps" },
      step(1, "Messen",
        m.chip ? `Der Chip deines Anbieters hat ${nf.format(m.chip)} Stellen gelesen, an denen sich Menschen häufig ` +
          "unterscheiden (SNPs). Das ist ein winziger Teil des Erbguts, aber der aussagekräftige."
          : "Der Chip deines Anbieters liest einige hunderttausend Stellen, an denen sich Menschen häufig unterscheiden."),
      step(2, "Ergänzen",
        "Benachbarte Stellen werden gemeinsam vererbt. Aus den Genomen von ", nf.format(m.panel.people),
        " vollständig sequenzierten Menschen lässt sich deshalb erschließen, was zwischen den gemessenen Stellen steht",
        m.imputation ? ` – bei dir ${million(m.imputation.imputed)} weitere.` : ".",
        " In die Abstammung gehen nur Werte ein, die zu mindestens 99 % sicher sind."),
      step(3, "Vergleichen",
        `Dein Erbgut wird Stelle für Stelle neben das von ${nf.format(people)} heutigen Menschen` +
        (m.finds ? ` und ${nf.format(m.finds)} Skelettfunden` : "") +
        " gelegt. Vier Verfahren beantworten vier Fragen, von der Weltregion bis zu den Wurzeln in der Steinzeit."),
      step(4, "Absichern",
        "Keine Zahl ohne Spanne: Das Genom wird in Abschnitte zerlegt und die Rechnung ohne je einen davon wiederholt. ",
        "Aus der Streuung ergibt sich, wie sicher ein Wert ist. Jedes Verfahren wurde außerdem an Menschen geprüft, ",
        "deren Herkunft bekannt ist.")),

    h("h2", {}, "Vier Fragen, vier Verfahren"),
    h("div", { class: "method-grid" },
      method("globe", "#0a84ff", "Weltregionen", "Aus welchen Erdteilen stammen deine Vorfahren?", [
        ["Vergleich", `${nf.format(m.panel.people)} Menschen aus ${m.panel.populations} Bevölkerungen (1000-Genomes-Projekt)`],
        ["Verfahren", "Mischungsmodell: Gesucht sind die Anteile, mit denen sich deine Genotypen am wahrscheinlichsten " +
          "aus den Allelhäufigkeiten der Bevölkerungen ergeben."],
        ["Grundlage", `${nf.format(r.snps)} voneinander unabhängige Stellen`],
        ["Spanne", "Die Rechnung wird ohne je ein Chromosom wiederholt (Jackknife)."],
      ]),
      method("search", "#30b0c7", "Schwerpunkt und Herkunftsregionen", "Wo in Europa liegt deine Herkunft?", [
        ["Vergleich", fine ? `${nf.format(fine.reference_samples)} Menschen aus ${fine.populations} Bevölkerungen ` +
          "(Human Origins, ergänzt um Polen, Schweden, Slowaken, Slowenen und weitere aus dem Estonian Biocentre)"
          : "Menschen aus über 100 Bevölkerungen Westeurasiens (Human Origins, Estonian Biocentre)"],
        ["Verfahren", "Hauptkomponentenanalyse: Aus allen Stellen entsteht eine genetische Karte, auf der Nähe " +
          "Verwandtschaft bedeutet. Dein Ort wird zwischen den nächsten Bevölkerungen interpoliert."],
        ["Grundlage", fine ? `${nf.format(fine.snps)} Stellen im Abstand von mindestens 25.000 Basen` : "noch nicht berechnet"],
        ["Geprüft", "Jede Bevölkerung wurde einmal ganz herausgenommen und wie eine fremde Probe verortet: " +
          "typische Abweichung rund 300 km."],
      ]),
      method("people", "#bf5af2", "Historische Abstammung", "Germanen, Kelten, Slawen – wem ähnelst du?", [
        ["Vergleich", m.historic ? `${nf.format(m.historic.finds)} Skelettfunde von der Eisenzeit bis ins Mittelalter`
          : "Referenz nicht geladen"],
        ["Verfahren", "qpAdm: f4-Statistiken messen, mit wem du mehr Varianten teilst als erwartet. Gesucht ist die " +
          `Mischung der Quellen, die gegenüber allen ${m.historic ? m.historic.outgroups : 22} Bezugsgruppen aufgeht.`],
        ["Grundlage", used(historic)],
        ["Spanne", "Block-Jackknife über Genomabschnitte von 5 Millionen Basen, dazu die Abhängigkeit von der " +
          "Auswahl der Bezugsgruppen."],
        ["Geprüft", "Chip-Daten gegen das vollständig sequenzierte Erbgut derselben Person: 2,8 und 3,3 Prozentpunkte " +
          "Abweichung."],
      ]),
      method("book", "#ff9f0a", "Tiefe Abstammung", "Welche Wurzeln aus der Vorgeschichte trägst du?", [
        ["Vergleich", m.deep ? `${nf.format(m.deep.finds)} Skelettfunde, die ältesten 45.000 Jahre alt` : "Referenz nicht geladen"],
        ["Verfahren", `Ebenfalls qpAdm, mit ${m.deep ? m.deep.outgroups : 17} Bezugsgruppen aus der Altsteinzeit bis zur ` +
          "Bronzezeit. Verwendet werden nur Transversionen, weil sie von den typischen Schäden alter DNA frei sind."],
        ["Grundlage", used(deep)],
        ["Geprüft", "An Gruppen mit bekannter Zusammensetzung (erste Bauern Mitteleuropas: 97 % Bauern) und an drei " +
          "Referenzpersonen: 0,6 bis 1,4 Prozentpunkte Abweichung zum vollständigen Genom."],
      ])),

    m.timeline.length ? [
      h("h2", {}, "Mit wem du verglichen wirst"),
      h("p", { class: "muted", style: "max-width:76ch" },
        "Jeder Eintrag steht für Menschen, deren Erbgut aus Knochen oder Zähnen gewonnen und veröffentlicht wurde ",
        "(Allen Ancient DNA Resource, Harvard). Die Zahl nennt die Funde, die in die Rechnung eingehen."),
      h("ol", { class: "timeline" },
        m.timeline.map((t) => h("li", { class: t.use },
          h("span", { class: "when" }, t.when),
          h("div", { class: "panel" },
            h("div", { class: "timeline-head" }, h("strong", {}, t.title),
              h("span", { class: "pill" }, `${nf.format(t.finds)} ${t.finds === 1 ? "Fund" : "Funde"}`)),
            h("p", {}, t.text),
            h("span", { class: "tag" }, uses[t.use])))),
        h("li", { class: "modern" },
          h("span", { class: "when" }, "heute"),
          h("div", { class: "panel" },
            h("div", { class: "timeline-head" }, h("strong", {}, "Menschen der Gegenwart"),
              h("span", { class: "pill" }, `${nf.format(people)} Menschen`)),
            h("p", {}, `${nf.format(m.panel.people)} vollständig sequenzierte Menschen aus ${m.panel.populations} Bevölkerungen ` +
              "aller Kontinente (1000-Genomes-Projekt)" +
              (m.modern ? ` und ${nf.format(m.modern.people)} Menschen aus ${m.modern.populations} Bevölkerungen Europas, ` +
                `des Kaukasus, des Nahen Ostens und Nordafrikas (Human Origins; ${nf.format(m.modern.in_panel)} davon gehören ` +
                "auch zum 1000-Genomes-Projekt)." : ".")),
            h("span", { class: "tag" }, "Weltregionen, Schwerpunkt, Herkunftsregionen"))),
        h("li", { class: "you" },
          h("span", { class: "when" }, "jetzt"),
          h("div", { class: "panel" }, h("strong", {}, "Du"),
            h("p", {}, "Dein Erbgut trägt Spuren aus all diesen Zeiten. Die Verfahren messen, wie viel von welcher.")))),
    ] : null,

    h("h2", {}, "Gemessen, nicht behauptet"),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Ob die Rechnung stimmt, lässt sich prüfen: Referenzpersonen der Forschung wurden so behandelt, als hätten sie ",
      "einen Chip-Test gemacht, und das Ergebnis wurde mit dem aus ihrem vollständig sequenzierten Erbgut verglichen."),
    h("div", { class: "stats" },
      stat(h("span", { class: "figure" }, "99,7 %"), "der Genotypen richtig",
        "an den Stellen, die in die Abstammung eingehen – gemessen und erschlossen zusammen"),
      stat(h("span", { class: "figure" }, "0,6–1,4"), "Punkte Abweichung, tiefe Abstammung",
        "Chip-Daten gegen vollständiges Genom, drei Referenzpersonen"),
      stat(h("span", { class: "figure" }, "2,8–3,3"), "Punkte Abweichung, historische Abstammung",
        "Chip-Daten gegen vollständiges Genom, zwei Referenzpersonen"),
      stat(h("span", { class: "figure" }, "≈ 300 km"), "typische Abweichung des Ortes",
        "bei Menschen, deren eigene Bevölkerung aus dem Vergleich herausgenommen wurde")),
    h("div", { class: "notice" },
      "Wo ein Verfahren nicht trägt, sagt das Tool es: Passt ein Modell nicht zu einem Erbgut – etwa bei Vorfahren aus ",
      "Weltregionen, für die Quellen fehlen –, erscheint eine Meldung statt einer Zahl. Und jede Spanne zeigt, wie viel ",
      "ein einzelnes Erbgut hergibt: bei der tiefen Abstammung wenige Prozentpunkte, bei den einander sehr ähnlichen ",
      "Germanen, Kelten und Slawen deutlich mehr."),
    h("p", { class: "kv" },
      "Vergleichsdaten: 1000 Genomes Project (Nature 526:68), Allen Ancient DNA Resource (Mallick et al. 2024, ",
      "Sci Data 11:182). Verfahren: Imputation mit Beagle (Browning et al. 2018, Am J Hum Genet 103:338), qpAdm (Haak ",
      "et al. 2015, Nature 522:207; Harney et al. 2021, Genetics 217), Ortsschätzung nach Novembre et al. 2008 ",
      "(Nature 456:98). Der Quelltext des Programms liegt offen."),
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
  const km = nf.format(Math.round(place.error_km / 10) * 10);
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
    takeaway("Der Schwerpunkt deiner Herkunft liegt in ", h("strong", {}, place.country || "Europa (auf See)"),
      `. Deine Vorfahren verteilen sich um diesen Ort; der Kreis auf der Karte zeigt, wie genau er sich bestimmen lässt (rund ${km} km).`),
    chart ? h("figure", { class: "panel chart map" }, chart,
      h("div", { class: "legend" },
        h("span", {}, h("i", { class: "you-key" }), "dein Schwerpunkt"),
        h("span", {}, h("i", { class: "reach-key" }), `Unsicherheit (rund ${km} km)`),
        h("span", {}, h("i", { class: "sampled-key" }), "Vergleichsbevölkerungen"))) : null,
    h("p", { style: "max-width:76ch" },
      "Was das bedeutet: Innerhalb Europas ähneln sich Menschen umso mehr, je näher ihre Vorfahren beieinander lebten. ",
      "Deine Ähnlichkeit zu den Vergleichsbevölkerungen (graue Punkte) lässt sich deshalb in einen Ort übersetzen. ",
      "Stammen deine Vorfahren aus verschiedenen Gegenden, liegt er dazwischen: Ein Schwerpunkt in Mitteldeutschland ",
      "kann auch aus Vorfahren von der Nordsee und aus Böhmen entstehen."),
    more("ort-genau", "Wie genau ist das?",
      h("p", {}, "Zur Probe wurde jede Vergleichsbevölkerung einmal ganz herausgenommen und ihre Personen wurden wie ",
        `Fremde verortet. Bei ${nf.format(place.checked)} Prüfpersonen aus dem Umkreis deines Schwerpunkts lag die Schätzung in der `,
        `Hälfte der Fälle näher als ${km} km am tatsächlichen Ort, in der anderen Hälfte weiter weg. Eine Stadt oder ein `,
        "Bundesland lässt sich so nicht bestimmen; genauer geht es mit einem einzelnen Erbgut und frei verfügbaren ",
        "Vergleichsdaten nicht."),
      h("p", { class: "kv" }, `Koordinaten des Schwerpunkts: ${where}.`)),
  ];
}

// Zeile „Du“ plus Vergleichsgruppen: Anteile nebeneinander
function compareTable(columns, ownShares, rows, sharesOf, unit) {
  return h("div", { class: "table-wrap" }, h("table", { class: "results static" },
    h("thead", {}, h("tr", {}, ["", ...columns].map((t) => h("th", {}, t)))),
    h("tbody", {},
      h("tr", { class: "own" }, h("td", {}, h("strong", {}, "Du")),
        ownShares.map((x) => h("td", { class: "num" }, x == null ? "–" : h("strong", {}, whole(x))))),
      rows.map((r) => h("tr", {},
        h("td", {}, r.name, h("span", { class: "muted" }, ` · ${r.n} ${unit(r)}${r.array ? " (Array)" : ""}`)),
        sharesOf(r).map((x) => h("td", { class: "num" }, whole(x))))))));
}

// Balken mit Spanne für die Quellen eines Mischungsmodells
const sourceBars = (components) => h("div", { class: "panel bars" }, components.flatMap((c) => [
  h("span", {}, c.name, h("small", { class: "muted" }, ` · ${c.period}`)),
  h("span", { class: "track" }, h("span", { class: "fill", style: `width:${100 * c.share}%;background:var(--accent)` })),
  h("span", { class: "num" }, whole(c.share)),
  h("span", { class: "num muted" }, `${Math.round(c.low * 100)}–${Math.round(c.high * 100)} %`),
]));

function historicAncestry(d) {
  const head = [
    h("h2", {}, "Historische Abstammung: Germanen, Kelten, Slawen"),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Wem ähnelst du unter den Bevölkerungen, die Europa zwischen Eisenzeit und Mittelalter prägten? Verglichen wird ",
      "mit Erbgut aus Skelettfunden dieser Zeit."),
  ];
  if (!d) {
    return [...head, h("p", { class: "muted", style: "max-width:76ch" },
      "Noch nicht berechnet. Server beenden und ", h("code", {}, "dnareader build-reference"),
      " ausführen; fehlt die Referenz, lädt ", h("code", {}, "dnareader fetch-reference"), " sie nach (rund 0,5 GB).")];
  }
  if (!d.available) return [...head, h("div", { class: "notice" }, d.reason)];
  const own = Object.fromEntries(d.components.map((c) => [c.id, c.share]));
  const short = { north: "Nordgermanen", central: "Mitteleuropa (Kelten)", slavic: "Slawen", med: "Mittelmeerraum" };
  const sources = d.reference.sources;
  const columns = sources.map((id) => short[id] || id);
  const ownRow = sources.map((id) => (id in own ? own[id] : null));
  const all = [...d.reference.historic, ...d.reference.populations];
  const similar = (d.similar || []).map((name) => all.find((g) => g.name === name)).filter(Boolean);
  const ranked = [...d.components].sort((x, y) => y.share - x.share);
  const main = ranked.filter((c) => c.share >= 0.15), minor = ranked.filter((c) => c.share < 0.15);
  const extras = d.components.filter((c) => c.id === "med");
  const widest = Math.max(...d.components.map((c) => (c.high - c.low) / 2));
  const funde = () => "Funde", personen = (r) => (r.n === 1 ? "Person" : "Personen");
  return [
    ...head,
    takeaway("Den größten Anteil an deinem Erbgut haben: ",
      h("strong", {}, listText(main.map((c) => `${c.name} mit ${whole(c.share)}`))), ".",
      minor.length ? ` Kaum ins Gewicht fällt: ${listText(minor.map((c) =>
        `${c.name} mit ${whole(c.share)} (höchstens ${whole(c.high)})`))}.` : "",
      similar.length ? [" Am ähnlichsten sind dir damit: ", h("strong", {}, listText(similar.map((g) => g.name))), "."] : null),
    sourceBars(d.components),
    h("p", { class: "muted", style: "max-width:76ch" },
      "So liest du die Balken: Die fette Zahl ist der wahrscheinlichste Anteil, dahinter steht die Spanne, in der der ",
      `wahre Wert mit 90 % Sicherheit liegt. Sie ist breit (bei dir bis zu ±${Math.round(widest * 100)} Punkte), weil sich diese `,
      "Bevölkerungen sehr ähnlich waren. Verlässlich ist deshalb, welche Quelle überwiegt und welche kaum vorkommt – ",
      "nicht die einzelne Prozentzahl."),
    similar.length ? [
      h("h3", {}, "Du neben den Gruppen, denen du am meisten ähnelst"),
      compareTable(columns, ownRow, similar, (g) => g.shares, (g) => (d.reference.historic.includes(g) ? "Funde" : personen(g))),
    ] : null,
    h("h3", {}, "Was das bedeutet"),
    h("p", { style: "max-width:76ch" },
      "Die Anteile zeigen, wo dein Erbgut zwischen den Bezugsgruppen liegt. Sie sind keine Stammeszugehörigkeit: ",
      "„Nordgermanen“ heißt hier „wie die Menschen in Dänemark zur Römerzeit“. Die germanischen Stämme des Festlands – ",
      "Sachsen, Franken, Alamannen, Bajuwaren – trugen selbst viel vom Erbe der mitteleuropäischen Eisenzeit. Wer den ",
      "Sachsen ähnelt, ist im landläufigen Sinn germanischer Herkunft, auch wenn der Balken „Nordgermanen“ kurz ist."),
    extras.length ? h("div", { class: "notice" },
      "Bei dir kommt der römische Mittelmeerraum als vierte Quelle hinzu, weil er einen deutlichen Beitrag leistet. ",
      d.simple ? "Mit nur den drei anderen Quellen ergäbe sich: " +
        d.components.filter((c) => c.id !== "med").map((c, i) => `${c.name} ${whole(d.simple[i])}`).join(", ") +
        ". Diese Zahlen beschreiben dein Erbgut schlechter." : "") : null,
    more("hist-quellen", "Wer waren diese Bevölkerungen?",
      h("dl", { class: "glossary" }, d.components.flatMap((c) => [h("dt", {}, c.name), h("dd", {}, c.text)]))),
    more("hist-vergleich", `Alle Vergleichswerte: ${d.reference.historic.length} historische Gruppen und ${d.reference.populations.length} heutige Bevölkerungen`,
      h("p", {}, "Dieselbe Rechnung für ganze Gruppen. So siehst du, wo zwischen den Quellen ein Stamm oder ein heutiges ",
        "Volk liegt – und wo du im Vergleich stehst."),
      h("h4", {}, "Historische Gruppen"),
      compareTable(columns, ownRow, d.reference.historic, (g) => g.shares, funde),
      h("h4", {}, "Heutige Bevölkerungen"),
      compareTable(columns, ownRow, d.reference.populations, (g) => g.shares, personen),
      h("p", { class: "kv" },
        "Die Vergleichswerte sind Mittel ganzer Gruppen und deshalb scharf. Der Mittelmeerraum zählt bei ihnen ab 10 %, ",
        "bei einer Einzelperson wird er erst ab etwa 20 % erkannt. „Array“ heißt: aus einem Datensatz mit rund einem ",
        "Viertel der SNPs. Deutschland ist unter den heutigen Bevölkerungen der Datensätze nicht vertreten.")),
    more("hist-sicher", "Wie sicher ist das, und wo liegen die Grenzen?",
      h("p", {},
        "Die breiten Spannen liegen nicht an zu wenig Daten: Germanen, Kelten und Slawen unterscheiden sich im Erbgut ",
        "rund zehnmal weniger als Europäer und Ostasiaten. Aus einem einzelnen Erbgut lässt sich die Lage zwischen ihnen ",
        "nur grob bestimmen. Unterschiede von zehn Punkten zu einer Vergleichsgruppe bedeuten nichts."),
      h("p", {},
        "Geprüft wurde das Verfahren an Fundgruppen, die aus den Quellen herausgenommen und wie eine fremde Probe ",
        "geschätzt wurden: Funde der dänischen Kaiserzeit kamen auf 82 bis 106 % Nordgermanen, mittelalterliche Polen ",
        "auf 80 bis 110 % Slawen. Chip-Daten und vollständig sequenziertes Erbgut derselben Person ergaben bis auf ",
        "2,8 und 3,3 Prozentpunkte dasselbe."),
      h("p", {},
        "Drei Grenzen: Aus Norddeutschland gibt es vor dem Mittelalter kein Erbgut, weil die Toten verbrannt wurden; ",
        "die Germanen sind deshalb nur über ihre Nachbarn im Norden vertreten. Die Menschen der Hallstatt- und ",
        "La-Tène-Kultur waren untereinander verschieden, die Quelle ist ihr Mittel. Für baltische, finno-ugrische, ",
        "kaukasische und außereuropäische Herkunft fehlen Quellen; das Tool meldet dann, dass das Modell nicht passt."),
      h("p", { class: "kv" },
        `Grundlage: ${nf.format(d.snps)} SNPs` +
        (d.snps_imputed ? ", großteils aus der Imputation (nur Genotypen mit mindestens 99 % Sicherheit)" : "") +
        `; Skelettfunde: ${d.components.map((c) => `${c.individuals} ${c.name}`).join(", ")}. `,
        "Verfahren: qpAdm mit benachbarten Fundgruppen als Bezug. Quellen: Antonio et al. 2019 (Science 366:708), ",
        "Patterson et al. 2022 (Nature 601:588), Gretzinger et al. 2022 (Nature 610:112), Stolarek et al. 2023 ",
        "(Genome Biol 24:173), Speidel et al. 2025 (Nature 637:118); Daten: Mallick et al. 2024 (Sci Data 11:182).")),
  ];
}

function deepAncestry(d) {
  const head = [
    h("h2", {}, "Tiefe Abstammung: Vorfahren aus der Vorgeschichte"),
    h("p", { class: "muted", style: "max-width:76ch" },
      "Fast alle heutigen Europäer stammen von drei Gruppen ab, die nacheinander nach Europa kamen. Wie stark ist jede ",
      "dieser Wurzeln in deinem Erbgut vertreten?"),
  ];
  if (!d) {
    return [...head, h("p", { class: "muted", style: "max-width:76ch" },
      "Noch nicht berechnet. Server beenden und ", h("code", {}, "dnareader build-reference"), " ausführen.")];
  }
  if (!d.available) return [...head, h("div", { class: "notice" }, d.reason)];
  // Vergleichswerte sind im selben Modell gerechnet wie die eigene Probe (d.model nennt die
  // Zusatzquellen); ältere Ergebnisse kennen nur das Modell mit drei Gruppen.
  const extras = d.components.slice(3);
  const sharesOf = (p) => (p.models ? p.models[d.model || ""] : p.shares);
  const columns = d.components.map((c) => c.name), ownRow = d.components.map((c) => c.share);
  const populations = d.reference.populations.filter(sharesOf).sort((a, b) => sharesOf(a)[2] - sharesOf(b)[2]);
  const similar = closest(ownRow, populations, sharesOf, 3);
  const ranked = [...d.components].sort((x, y) => y.share - x.share);
  const personen = (r) => (r.n === 1 ? "Person" : "Personen");
  const checks = h("div", { class: "table-wrap" }, h("table", { class: "results static" },
    h("thead", {}, h("tr", {}, ["", ...columns.slice(0, 3), "Aus der Forschung"].map((t) => h("th", {}, t)))),
    h("tbody", {}, d.reference.checks.map((r) => h("tr", {},
      h("td", {}, r.name, h("span", { class: "muted" }, ` · ${r.n} Funde`)),
      r.shares.map((x) => h("td", { class: "num" }, whole(x))),
      h("td", { class: "muted" }, r.known))))));
  return [
    ...head,
    takeaway("Deine Wurzeln aus der Vorgeschichte, nach Stärke geordnet: ",
      h("strong", {}, listText(ranked.map((c) => `${c.name} mit ${whole(c.share)}`))), ".",
      similar.length ? [" Unter den heutigen Bevölkerungen kommen dem am nächsten: ",
        h("strong", {}, listText(similar.map((p) => p.name))), "."] : null),
    sourceBars(d.components),
    h("p", { class: "muted", style: "max-width:76ch" },
      "So liest du die Balken: Die fette Zahl ist der wahrscheinlichste Anteil, dahinter steht die Spanne, in der der ",
      "wahre Wert mit 90 % Sicherheit liegt. Hier ist sie schmal, weil sich die drei Gruppen stark unterschieden."),
    similar.length ? [
      h("h3", {}, "Du neben den Bevölkerungen, denen du am meisten ähnelst"),
      compareTable(columns, ownRow, similar, sharesOf, personen),
    ] : null,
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
    more("tief-vergleich", `Alle Vergleichswerte: ${populations.length} heutige Bevölkerungen`,
      compareTable(columns, ownRow, populations, sharesOf, personen),
      h("p", { class: "kv" },
        "Die Vergleichswerte sind mit denselben Quellen gerechnet wie deine. ",
        populations.some((p) => p.array) ? "„Array“ heißt: aus einem Datensatz mit rund einem Viertel der SNPs, " +
          "daher etwas ungenauer. " : "",
        "Deutschland ist in den Datensätzen nicht vertreten.")),
    more("tief-sicher", "Wie sicher ist das, und wo liegen die Grenzen?",
      h("p", {},
        "Die Spanne hinter jedem Balken umfasst die statistische Unsicherheit und die Abhängigkeit von der Auswahl der ",
        "Vergleichsgruppen. Andere vertretbare Rechenwege verschieben die Werte um ein bis zwei Prozentpunkte; ",
        "Unterschiede von wenigen Punkten zu einer Vergleichsbevölkerung bedeuten deshalb nichts. Das Verfahren ",
        "(qpAdm) ist das in der Forschung übliche. Geprüft wurde es hier an vorgeschichtlichen Gruppen, deren ",
        "Zusammensetzung bekannt ist:"),
      checks,
      h("p", {},
        "Das Modell ist eine bewährte Vereinfachung. Die Gruppen sind selbst aus älteren hervorgegangen, und nicht ",
        "jede spätere Wanderung hat eine eigene Quelle. Für Menschen mit Vorfahren aus Afrika, Asien oder Amerika gilt ",
        "es nicht; das Tool meldet dann, dass das Modell nicht passt, statt Zahlen auszugeben."),
      h("p", { class: "kv" },
        `Grundlage: ${nf.format(d.snps)} SNPs` +
        (d.snps_imputed ? ", großteils aus der Imputation (nur Genotypen mit mindestens 99 % Sicherheit)" : "") +
        `; Skelettfunde: ${d.components.map((c) => `${c.individuals} ${c.name}`).join(", ")}. `,
        "Quellen: Lazaridis et al. 2014 (Nature 513:409), Haak et al. 2015 (Nature 522:207), ",
        "Lazaridis et al. 2016 (Nature 536:419), Lamnidis et al. 2018 (Nat Commun 9:5018); Daten: Mallick et al. 2024 ",
        "(Sci Data 11:182).")),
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
  const head = h("h2", {}, "Wem du heute am meisten ähnelst");
  if (!f) {
    return [head, h("p", { class: "muted", style: "max-width:76ch" },
      "Noch nicht berechnet. Server beenden und ", h("code", {}, "dnareader build-reference"),
      " ausführen; fehlt die Human-Origins-Referenz, lädt ", h("code", {}, "dnareader fetch-reference"), " sie nach.")];
  }
  if (!f.available) return [head, h("div", { class: "notice" }, f.reason)];
  const place = f.location;
  const near = f.nearest.slice(0, 8);
  const countries = [...new Set(near.filter((p) => p.group !== "CEU").map(placeName))].slice(0, 4);
  // In welcher Himmelsrichtung vom eigenen Schwerpunkt liegen die ähnlichsten Bevölkerungen?
  const sides = new Map();
  if (place) {
    for (const p of near.slice(0, 5)) {
      const q = place.populations.find((x) => x.group === p.group);
      if (!q) continue;
      const dx = (q.lon - place.lon) * Math.cos((place.lat * Math.PI) / 180), dy = q.lat - place.lat;
      const side = Math.abs(dx) >= Math.abs(dy) ? (dx > 0 ? "Osten" : "Westen") : (dy > 0 ? "Norden" : "Süden");
      sides.set(side, (sides.get(side) || new Set()).add(placeName(p)));
    }
  }
  const compass = [...sides].map(([side, names]) => `im ${side} ${listText([...names])}`);
  // Gibt es für das Land des Schwerpunkts eine eigene Vergleichsgruppe? Dann stünde sie vorn.
  const home = place && place.country;
  const represented = home && f.nearest.some((p) => {
    const name = PLACE_NAMES[p.country] || p.country;
    return name === home || p.country === home || home.includes(p.country) || p.country.includes(home);
  });
  // Nähe in Worten: gemessen an der Streuung der Referenzpersonen um ihre eigene Bevölkerung
  const closeness = (p) => {
    const ratio = p.distance / f.spread;
    return ratio <= 1.15 ? "so nah wie ein Mitglied dieser Gruppe" : ratio <= 1.45 ? "sehr nah" : ratio <= 1.9 ? "nah" : "entfernter";
  };
  const regions = f.origin ? f.origin.regions.filter((x) => x.share >= 0.01) : [];
  const groupNames = (x) => x.populations.join(", ").replaceAll("_", " ");
  const span = (x) => (x.high - x.low < 0.005 ? "" : `${Math.round(x.low * 100)}–${Math.round(x.high * 100)} %`);
  return [
    head,
    h("p", { class: "muted", style: "max-width:76ch" },
      `Vergleich mit ${nf.format(f.reference_samples)} heutigen Menschen aus ${f.populations} Bevölkerungen Europas, des Kaukasus, `,
      "des Nahen Ostens und Nordafrikas."),
    takeaway("Am ähnlichsten bist du den Vergleichsgruppen aus ", h("strong", {}, listText(countries)), ".",
      compass.length >= 2 ? ` Um deinen Schwerpunkt herum liegen ${compass.join(", ")} – du liegst dazwischen.` : "",
      home && !represented ? [" Für ", h("strong", {}, home), " gibt es in den frei verfügbaren Daten keine eigene ",
        "Vergleichsgruppe. Wer von dort stammt, erscheint deshalb nicht unter eigenem Namen, sondern zwischen den ",
        "Nachbarn", compass.length >= 2 ? " – genau dieses Bild zeigt sich bei dir." : "."] : null),
    h("div", { class: "panel closeness" }, near.flatMap((p, i) => [
      h("span", { class: "rank" }, `${i + 1}.`),
      h("span", {}, placeName(p), p.group === "CEU" ? null : h("small", { class: "muted" }, ` · ${p.group.replaceAll("_", " ")}`)),
      h("span", { class: "track" }, h("span", { class: "fill", style: `width:${Math.min(100, (100 * f.spread) / p.distance)}%` })),
      h("span", { class: "muted" }, closeness(p)),
    ])),
    h("p", { class: "muted", style: "max-width:76ch" },
      "So liest du die Liste: Der Balken zeigt, wie nah du einer Bevölkerung im Erbgut stehst. Ein voller Balken heißt: ",
      "so nah wie ihre eigenen Mitglieder. Liegen mehrere fast gleichauf, stammst du aus einer Gegend zwischen ihnen ",
      "oder hast Vorfahren aus mehreren – das Erbgut allein kann beides nicht unterscheiden. Ähnlich heißt nicht, ",
      "dass Vorfahren von dort kamen."),
    regions.length ? [
      h("h3", {}, "Herkunftsregionen"),
      regions.length === 1
        ? h("p", { style: "max-width:76ch" },
            "Fasst man die Bevölkerungen zu Regionen zusammen, passt dein Erbgut als Ganzes am besten zu ",
            h("strong", {}, regions[0].name), ` (Vergleichsgruppen: ${groupNames(regions[0])}). `,
            regions[0].low < 0.9
              ? `Eindeutig ist das nicht: Mit anderen Vergleichspersonen gerechnet, bleiben mindestens ${whole(regions[0].low)} ` +
                "dort; der Rest kann ebenso gut aus Nachbarregionen stammen. Die Liste oben zeigt, welche das sind."
              : "Eine Mischung mehrerer Regionen beschreibt es nicht besser.")
        : [h("p", { class: "muted", style: "max-width:76ch" },
            "Zu Regionen zusammengefasst lässt sich dein Erbgut am besten als diese Mischung beschreiben:"),
           h("div", { class: "panel bars" }, regions.flatMap((x) => [
             h("span", {}, x.name, h("small", { class: "muted" }, ` · ${groupNames(x)}`)),
             h("span", { class: "track" }, h("span", { class: "fill", style: `width:${100 * x.share}%;background:var(--accent)` })),
             h("span", { class: "num" }, pct(x.share, 0)),
             h("span", { class: "num muted" }, span(x)),
           ]))],
    ] : null,
    more("fein-karte", "Genetische Karte Westeurasiens ansehen",
      h("p", {}, "Jeder Punkt ist eine Referenzperson; je näher zwei Punkte, desto ähnlicher das Erbgut. Der schwarze ",
        "Ring bist du."),
      scatter(f.pca, axes, "Westeurasien", (p, i) => SERIES_COLORS[i % SERIES_COLORS.length],
        f.pca.populations.map((p, i) => ({ color: SERIES_COLORS[i % SERIES_COLORS.length], label: p.name })))),
    more("fein-sicher", "Wie das berechnet und geprüft wurde",
      h("p", {}, "Aus allen Stellen entsteht eine genetische Karte (Hauptkomponentenanalyse). Der Abstand zu einer ",
        "Bevölkerung ist die Entfernung zu ihrem Mittelpunkt auf dieser Karte; Referenzpersonen liegen im Mittel ",
        `${num(f.spread, 4)} vom Mittelpunkt ihrer eigenen Bevölkerung entfernt. Deine Abstände: `,
        near.map((p) => `${p.group.replaceAll("_", " ")} ${num(p.distance, 4)}`).join(", "), "."),
      f.origin ? h("p", {},
        "Die Herkunftsregionen wurden an Referenzpersonen geprüft, die wie Fremde eingeordnet wurden: Im Mittel wurden ",
        `ihnen ${pct(f.origin.accuracy.own_region, 0)} ihrer eigenen Region und ${pct(f.origin.accuracy.own_macro, 0)} ihrem `,
        "Großraum zugeschrieben. Das Verfahren nimmt eine zweite Region nur hinzu, wenn sie die Lage deutlich besser ",
        "trifft; sonst entstünden aus dem Rauschen einer Einzelperson Scheinanteile ferner Regionen.") : null,
      h("p", {},
        "Anbieter wie MyHeritage vergleichen mit eigenen, nicht öffentlichen Kundendaten und anderen Kategorien; ihre ",
        "Prozentzahlen sind deshalb nicht direkt vergleichbar und ebenfalls Schätzungen."),
      h("p", { class: "kv" },
        `Grundlage: ${nf.format(f.snps)} SNPs im Abstand von mindestens 25.000 Basen` +
        (f.snps_imputed ? ", teils aus der Imputation (nur Genotypen mit mindestens 99 % Sicherheit). " : ". "),
        "Vergleichsdaten: Human Origins aus der Allen Ancient DNA Resource (Mallick et al. 2024, Sci Data 11:182); ",
        "Polen, Schweden, Slowaken, Slowenen und weitere aus dem freien Archiv des Estonian Biocentre ",
        "(Kushniarevich et al. 2015, PLoS ONE 10:e0135820; Behar et al. 2013, Human Biology 85:859).")),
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
