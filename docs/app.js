"use strict";

const $ = (id) => document.getElementById(id);
const F = DATA.findings;
const SVG = "http://www.w3.org/2000/svg";
const dollars = (m) => m >= 1000 ? `$${(m / 1000).toFixed(1)}B` : m >= 10 ? `$${Math.round(m)}M` : `$${m.toFixed(1)}M`;
const percent = (v) => `${Math.round(v * 100)}%`;
const times = (v) => `${v.toFixed(1)}×`;

function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name === "class") node.className = value; else node.setAttribute(name, value);
  }
  node.append(...children);
  return node;
}
function svg(tag, attributes = {}, text) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

/* ---------- Planner ---------- */
DATA.genres.forEach((g) => $("genre").append(el("option", { value: g }, g)));
DATA.genres.forEach((g) => $("genre-2").append(el("option", { value: g }, g)));
const START = { genre: "Horror", budget: 38 };
Object.entries(START).forEach(([id, value]) => { $(id).value = value; });
[["directors", MODEL.directors], ["actors", MODEL.actors], ["earlier", MODEL.earlier]].forEach(([id, names]) =>
  $(id).append(...Object.keys(names).map((name) => el("option", { value: name }))));
// The slider runs from $1M to $400M, with equal steps for equal ratios.
const budgetValue = () => {
  const raw = 400 ** ($("budget").value / 100);
  return raw < 10 ? Math.round(raw * 2) / 2 : raw < 100 ? Math.round(raw) : Math.round(raw / 5) * 5;
};
let shown = [];

function dotPlot(host, films) {
  const width = Math.max(280, host.clientWidth);
  const radius = width < 480 ? 5 : 6;
  const LOW = 0.1, HIGH = 30;
  const x = (m) => 14 + (Math.log(Math.min(HIGH, Math.max(LOW, m)) / LOW) / Math.log(HIGH / LOW)) * (width - 28);
  // Stack each dot at the lowest height where it touches no other dot.
  const placed = [];
  for (const film of [...films].sort((a, b) => a.multiple - b.multiple)) {
    const cx = x(film.multiple);
    let level = 0;
    while (placed.some((p) => p.level === level && Math.abs(p.cx - cx) < radius * 2 + 2)) level += 1;
    placed.push({ film, cx, level });
  }
  const top = Math.max(...placed.map((p) => p.level));
  const base = 34 + top * (radius * 2 + 2) + radius;
  const height = base + radius + 28;
  const root = svg("svg", { viewBox: `0 0 ${width} ${height}`, width: "100%", tabindex: "0", role: "img",
    "aria-label": "Each dot is one film, placed by gross divided by budget. Use the left and right arrow keys to read each film. The same films are in the table below." });
  root.append(svg("line", { x1: x(1), x2: x(1), y1: 20, y2: base + radius + 6, class: "even" }));
  root.append(svg("text", { x: x(1) - 8, y: 14, "text-anchor": "end" }, width < 480 ? "Less than cost" : "Grossed less than cost"));
  root.append(svg("text", { x: x(1) + 8, y: 14 }, "More"));
  root.append(svg("line", { x1: 0, x2: width, y1: base + radius + 6, y2: base + radius + 6, class: "axis" }));
  [[0.1, "0.1×"], [0.3, "0.3×"], [1, "1×"], [3, "3×"], [10, "10×"], [30, "30×+"]].forEach(([m, name]) =>
    root.append(svg("text", { x: x(m), y: height - 4, "text-anchor": m === LOW ? "start" : m === HIGH ? "end" : "middle", class: "tick" }, name)));
  const dots = placed.map(({ film, cx, level }) => {
    const dot = svg("circle", { cx, cy: base - level * (radius * 2 + 2), r: radius, class: film.multiple < 1 ? "lost" : "made" });
    root.append(dot);
    return dot;
  });
  let current = -1;
  const pick = (i) => {
    if (current >= 0) dots[current].classList.remove("on");
    current = i;
    dots[i].classList.add("on");
    const f = placed[i].film;
    $("film-readout").replaceChildren(el("strong", {}, `${f.title} (${f.year})`),
      ` cost ${dollars(f.budget)} and grossed ${dollars(f.gross)}, ${times(f.multiple)} its budget.`);
  };
  root.addEventListener("pointermove", (event) => {
    const box = root.getBoundingClientRect();
    const px = (event.clientX - box.left) * (width / box.width), py = (event.clientY - box.top) * (height / box.height);
    let best = 0, bestDistance = Infinity;
    placed.forEach((p, i) => {
      const d = Math.hypot(p.cx - px, base - p.level * (radius * 2 + 2) - py);
      if (d < bestDistance) { best = i; bestDistance = d; }
    });
    if (bestDistance < 40) pick(best);
  });
  root.addEventListener("keydown", (event) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    event.preventDefault();
    pick(Math.max(0, Math.min(placed.length - 1, current + step)));
  });
  host.replaceChildren(root);
  pick(Math.floor(placed.length / 2));
}

const PEOPLE = [["director", MODEL.directors], ["actor-1", MODEL.actors], ["actor-2", MODEL.actors], ["follows", MODEL.earlier]];
const typed = (id) => $(id).value.trim();
function readPlan() {
  const minutes = Number($("minutes").value);
  return {
    genres: [...new Set([$("genre").value, $("genre-2").value].filter(Boolean))],
    budget: budgetValue(),
    months: $("season").value ? $("season").value.split(",").map(Number) : null,
    rating: $("rating").value,
    minutes: minutes >= 60 && minutes <= 240 ? minutes : 110,
    director: [typed("director")].filter((name) => MODEL.directors[name]),
    cast: [typed("actor-1"), typed("actor-2")].filter((name) => MODEL.actors[name]),
    follows: typed("follows"),
  };
}
function showEffects(idea, parts) {
  const films = (role, name) => `${name}, ${RECORDS[role][name][1]} films here`;
  const rows = [
    [idea.director.map((n) => films("director", n)).join(""), parts.director],
    [idea.cast.map((n) => films("cast", n)).join("; "), parts.cast],
    [MODEL.earlier[idea.follows] === undefined ? "" : `Follows ${idea.follows}`, parts.follows],
    [idea.minutes === 110 ? "" : `${idea.minutes} minutes long, instead of 110`, parts.length],
  ].filter(([name]) => name);
  $("effects").replaceChildren(...(rows.length ? [el("table", {}, el("caption", {}, "What your details change"),
    el("tbody", {}, ...rows.map(([name, log]) => {
      const change = Math.round((10 ** log - 1) * 100);
      return el("tr", {}, el("th", { scope: "row" }, name), el("td", {}, change ? `${change > 0 ? "+" : "\u2212"}${Math.abs(change)}%` : "No change"));
    })))] : []));
}

function plan() {
  const idea = readPlan();
  const { budget, months } = idea;
  shown = similarFilms(idea.genres[0], budget, months);
  const past = outlook(shown, budget);
  const result = estimate(idea);
  $("budget-text").textContent = dollars(budget);
  $("budget").setAttribute("aria-valuetext", `${budget} million dollars`);
  $("verdict").textContent = `About a ${percent(result.chance)} chance of grossing less than it costs`;
  $("range").textContent = `A film like this would typically gross about ${dollars(result.typical)} worldwide. `
    + `Four in five would land between ${dollars(result.low)} and ${dollars(result.high)}.`;
  showEffects(idea, result.parts);
  const unknown = PEOPLE.filter(([id, names]) => typed(id) && names[typed(id)] === undefined).map(([id]) => typed(id));
  $("unknown").textContent = unknown.length ? `Not counted, because there is no match here: ${unknown.join(", ")}. Pick from the list. People need at least two films in the data.` : "";
  $("similar-title").textContent = `${past.lost} of the ${shown.length} ${idea.genres[0].toLowerCase()} films closest in budget grossed less than they cost`;
  const costs = shown.map((f) => f.budget);
  $("similar-title").append(el("small", {}, `They cost from ${dollars(Math.min(...costs))} to ${dollars(Math.max(...costs))}.`));
  dotPlot($("dots"), shown);
  const body = el("tbody");
  [...shown].sort((a, b) => b.multiple - a.multiple).forEach((f) => body.append(el("tr", {},
    el("th", { scope: "row" }, f.title), ...[f.year, dollars(f.budget), dollars(f.gross), times(f.multiple)].map((v) => el("td", {}, String(v))))));
  $("films").replaceChildren(el("table", {}, el("caption", {}, "Amounts in 2020 dollars"),
    el("thead", {}, el("tr", {}, ...["Film", "Year", "Budget", "Worldwide gross", "Gross ÷ budget"].map((h) => el("th", { scope: "col" }, h)))), body));
}
$("plan").addEventListener("input", plan);
$("plan").addEventListener("submit", (event) => event.preventDefault());
$("plan").addEventListener("reset", () => setTimeout(() => {
  Object.entries(START).forEach(([id, value]) => { $(id).value = value; });
  plan();
}));
$("example").addEventListener("click", () => {
  Object.entries({ genre: "Horror", "genre-2": "Mystery", budget: 50, season: "8,9", rating: "R", minutes: 112,
    director: "James Wan", "actor-1": "Patrick Wilson", "actor-2": "Vera Farmiga", follows: "The Conjuring (2013)" })
    .forEach(([id, value]) => { $(id).value = value; });
  $("people").open = true;
  plan();
  if (window.innerWidth <= 760) $("verdict").scrollIntoView({ block: "start" });
});
$("films-csv").addEventListener("click", () => {
  const quote = (v) => `"${String(v).replaceAll('"', '""')}"`;
  const lines = [["film", "year", "budget_musd_2020", "gross_musd_2020", "gross_over_budget"],
    ...shown.map((f) => [f.title, f.year, f.budget, f.gross, f.multiple.toFixed(3)])].map((r) => r.map(quote).join(","));
  const url = URL.createObjectURL(new Blob([`${lines.join("\n")}\n`], { type: "text/csv" }));
  el("a", { href: url, download: "similar-films.csv" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

/* ---------- Story ---------- */
function bars(host, heads, rows, strong = []) {
  const max = Math.max(...rows.map((r) => r.value));
  host.replaceChildren(el("table", {},
    el("thead", {}, el("tr", {}, ...heads.map((h) => el("th", { scope: "col" }, h)))),
    el("tbody", {}, ...rows.map((r) => {
      const bar = el("i", { class: strong.includes(r.label) ? "strong" : "" });
      bar.style.width = `${(r.value / max) * 100}%`;
      return el("tr", {}, el("th", { scope: "row" }, r.label),
        el("td", { class: "bar" }, el("span", {}, bar), el("b", {}, r.text)),
        ...(r.extra ? [el("td", {}, r.extra)] : []));
    }))));
}
const lossRows = (rows) => rows.map((r) => ({ label: r.label, value: r.lost, text: percent(r.lost), extra: times(r.multiple) }));
const find = (rows, label) => rows.find((r) => r.label === label);
const HEADS = (name) => [name, "Films that grossed less than they cost", "Typical gross ÷ budget"];

$("overall").textContent = `One film in four released from 2000 to 2019 grossed less worldwide than it cost to make. The typical film grossed ${times(F.overall.multiple)} its budget.`;
const small = F.budget[0], big = F.budget.at(-1);
$("budget-story").textContent = `${percent(big.lost)} of films that cost over $100M grossed less than their budget, against ${percent(small.lost)} of films under $5M. The smallest films have the highest typical return, so they are the gamble with the most to win.`;
bars($("by-budget"), HEADS("Budget"), lossRows(F.budget), [big.label]);
const horror = find(F.genre, "Horror"), animation = find(F.genre, "Animation"), last = F.genre.at(-1);
$("genre-story").textContent = `Only ${percent(animation.lost)} of animated films fell short, but the typical one cost ${dollars(animation.budget)}. Horror films typically grossed ${times(horror.multiple)} a ${dollars(horror.budget)} budget. ${last.label} films fell short most often, at ${percent(last.lost)}.`;
bars($("by-genre"), HEADS("Genre"), lossRows(F.genre), ["Animation", "Horror"]);
const sep = find(F.month, "Sep"), oct = find(F.month, "Oct"), may = find(F.month, "May");
$("month-story").textContent = `${percent(sep.lost)} of September films and ${percent(oct.lost)} of October films grossed less than they cost, against ${percent(may.lost)} in May. Studios choose months on purpose, so part of this gap is the kind of film they put there.`;
bars($("by-month"), HEADS("Month"), lossRows(F.month), ["Sep", "Oct"]);
const c = F.careers;
$("career-story").textContent = `For ${c.actors} actors with at least four films both before and after 2010, the rank correlation between their average gain in each period was ${c.rank_correlation}. A value of 1 would mean the order stayed the same, and 0 means no link.`;
bars($("by-career"), ["Average gain per film", "Middle actor of the group"], [
  { label: "Top quarter, to 2009", value: c.top_before, text: dollars(c.top_before) },
  { label: "The same actors, from 2010", value: c.top_after, text: dollars(c.top_after) },
  { label: "All these actors, from 2010", value: c.all_after, text: dollars(c.all_after) },
], ["The same actors, from 2010"]);

const T = MODEL.test, now = T.recent.open, closed = T.recent.closed;
const recentCheck = `It was then tried, unchanged since 2019, on ${now.films} films from ${now.years[0]} to ${now.years[1]}: ${percent(now.planner.within_double)} were within double or half, and the typical miss was ${now.planner.typical_miss_factor.toFixed(2)} times, against ${now.baseline.typical_miss_factor.toFixed(2)} for the genre's usual return.`;
$("recent-story").textContent = `${percent(closed.lost)} of ${closed.films} films from 2020 and 2021 grossed less than they cost. Of ${now.films} films released since, ${percent(now.lost)} did, about the same as before. These groups are small, and films people write about are more likely to be in them.`;
bars($("by-period"), ["Release", "Films that grossed less than they cost"], [
  { label: "2000 to 2019", value: F.overall.lost, text: percent(F.overall.lost) },
  { label: "2020 and 2021", value: closed.lost, text: percent(closed.lost) },
  { label: `${now.years[0]} to ${now.years[1]}`, value: now.lost, text: percent(now.lost) },
], ["2020 and 2021"]);
$("trust").textContent = `The method was fitted on films to 2012 and scored on ${T.films} films from 2013 to 2019. ${percent(T.within_double)} of its estimates were within double or half of the real gross, against 50% for multiplying the budget by the genre's usual return. The four in five range held ${percent(T.held)} of the time, so treat it as slightly too narrow. ${recentCheck} The table splits the 2013 to 2019 films into four equal groups by the chance they were given.`;
$("groups").replaceChildren(el("table", {}, el("caption", {}, "Chance of grossing less than it cost"),
  el("thead", {}, el("tr", {}, ...["Group", "Average chance given", "Films that did", "Films"].map((h) => el("th", { scope: "col" }, h)))),
  el("tbody", {}, ...T.loss_groups.map((g, i) => el("tr", {}, el("th", { scope: "row" }, ["Lowest", "Second", "Third", "Highest"][i]),
    el("td", {}, percent(g.told)), el("td", {}, percent(g.lost)), el("td", {}, String(g.films)))))));
$("record-story").textContent = "Dollar gains favour whoever makes the largest films. The planner uses a fairer record: how far someone's films beat or missed what their budget, genre, rating and month would suggest. That helps a little.";

let lastWidth = window.innerWidth;
window.addEventListener("resize", () => {
  if (window.innerWidth === lastWidth) return;
  lastWidth = window.innerWidth;
  requestAnimationFrame(() => dotPlot($("dots"), shown));
});
plan();
