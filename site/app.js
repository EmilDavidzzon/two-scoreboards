// Charts for the dashboard. Reads the committed JSON files in data/ and nothing else.
const NS = "http://www.w3.org/2000/svg";
const INK = "#18202b", MUTED = "#5b6470", RULE = "#d6dbd4", SHADE = "#e6eae4", PAPER = "#f2f4f1";
const ARM = { political: { color: "#2a5fa5", name: "Political contracts" }, portwatch: { color: "#c7671a", name: "PortWatch contracts", dash: "7 4" } };
const DAY = 864e5, day = (s) => Date.parse(s.length > 10 ? s + ":00Z" : s + "T00:00Z");
const MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const nice = (t) => { const d = new Date(t); return `${d.getUTCDate()} ${MONTH[d.getUTCMonth()]}`; };
const num = (x, d = 3) => (Math.abs(x) < 0.5 * 10 ** -d ? 0 : x).toFixed(d).replace("-", "\u2212");

function el(tag, attrs = {}, parent, text) {
  const e = ["svg", "g", "path", "line", "rect", "circle", "text", "title"].includes(tag) ? document.createElementNS(NS, tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  if (parent) parent.append(e);
  return e;
}

function ticks(lo, hi, n) {
  const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= raw * 0.999);
  const out = [];
  for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + step * 1e-6; v += step) out.push(+v.toFixed(10));
  return out;
}

function mark(shape, x, y, color, parent, size = 5) {
  const a = { fill: color, stroke: PAPER, "stroke-width": 2 };
  if (shape === "square") return el("rect", { x: x - size, y: y - size, width: 2 * size, height: 2 * size, ...a }, parent);
  if (shape === "diamond") return el("path", { d: `M${x} ${y - size - 2}L${x + size + 2} ${y}L${x} ${y + size + 2}L${x - size - 2} ${y}Z`, ...a }, parent);
  return el("circle", { cx: x, cy: y, r: size, ...a }, parent);
}

function legend(box, items) {
  const ul = el("ul", { class: "legend" }, box);
  for (const it of items) {
    const li = el("li", {}, ul), s = el("svg", { viewBox: "0 0 26 12", "aria-hidden": "true" }, li);
    if (it.line !== false) el("line", { x1: 0, x2: 26, y1: 6, y2: 6, stroke: it.color, "stroke-width": it.width || 2, "stroke-dasharray": it.dash }, s);
    if (it.shape) mark(it.shape, 13, 6, it.color, s, 4);
    el("span", {}, li, it.name);
  }
}

function tooltip(box) {
  const t = el("div", { class: "tip", role: "status", "aria-live": "polite" }, box);
  t.hidden = true;
  return {
    show(x, y, when, rows) {
      t.replaceChildren();
      if (when) el("div", { class: "when" }, t, when);
      for (const r of rows) {
        const d = el("div", {}, t);
        if (r.color) el("i", { style: `background:${r.color}` }, d);
        el("b", {}, d, r.value);
        el("span", {}, d, r.name);
      }
      t.hidden = false;
      const w = box.clientWidth, tw = t.offsetWidth;
      t.style.left = `${Math.max(0, Math.min(w - tw, x + 14 + tw > w ? x - tw - 14 : x + 14))}px`;
      t.style.top = `${Math.max(0, y)}px`;
    },
    hide() { t.hidden = true; },
  };
}

// Draw now and again whenever the width changes.
function responsive(box, draw) {
  let w = 0;
  new ResizeObserver(() => { const n = Math.floor(box.clientWidth); if (n && n !== w) { w = n; draw(n); } }).observe(box);
}

// Pointer and arrow keys pick the nearest of `n` positions; `at` returns their x or y in pixels.
function pick(svg, n, at, axis, show, hide) {
  let i = -1;
  const go = (k) => { i = Math.max(0, Math.min(n - 1, k)); show(i); };
  svg.setAttribute("tabindex", "0");
  const near = (e) => {
    const b = svg.getBoundingClientRect(), p = axis === "x" ? e.clientX - b.left : e.clientY - b.top;
    let best = 0;
    for (let k = 1; k < n; k++) if (Math.abs(at(k) - p) < Math.abs(at(best) - p)) best = k;
    go(best);
  };
  svg.addEventListener("pointermove", near);
  svg.addEventListener("pointerdown", near);
  svg.addEventListener("pointercancel", hide);
  svg.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") hide(); });
  svg.addEventListener("blur", hide);
  svg.addEventListener("keydown", (e) => {
    const s = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1, PageDown: 10, PageUp: -10 }[e.key];
    if (e.key === "Escape") return hide();
    if (e.key === "Home") { e.preventDefault(); return go(0); }
    if (e.key === "End") { e.preventDefault(); return go(n - 1); }
    if (!s) return;
    e.preventDefault();
    go(i < 0 ? (s > 0 ? 0 : n - 1) : i + s);
  });
}

function frame(box, w, h, label) {
  box.querySelector(".plot")?.remove();
  const p = el("div", { class: "plot chart" }, box);
  const svg = el("svg", { width: w, height: h, viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": label }, p);
  return [p, svg, tooltip(p)];
}

/* One or more lines over time on a single axis. Gaps in the data stay gaps. */
function lines(box, o) {
  const plot = el("div", {}, box);
  if (o.legend !== false) legend(plot, o.legend || o.series);
  responsive(plot, (w) => {
    const [p, svg, tip] = frame(plot, w, o.height, o.label), L = 40, R = 10, T = o.top || 12, B = 24, H = o.height;
    const t0 = o.from, t1 = o.to, X = (t) => L + (t - t0) / (t1 - t0) * (w - L - R), Y = (v) => H - B - (v - o.min) / (o.max - o.min) * (H - B - T);
    if (o.shade) el("rect", { x: X(o.shade), y: T, width: X(t1) - X(o.shade), height: H - B - T, fill: SHADE }, svg);
    for (const v of ticks(o.min, o.max, 4)) {
      el("line", { x1: L, x2: w - R, y1: Y(v), y2: Y(v), stroke: RULE }, svg);
      el("text", { x: L - 8, y: Y(v) + 4, "text-anchor": "end" }, svg, num(v, 0) + (o.unit || ""));
    }
    const span = (t1 - t0) / DAY, a = new Date(t0), every = w < 480 && span > 200 ? 2 : 1;
    if (span > 45) {
      for (let y = a.getUTCFullYear(), m = a.getUTCMonth(), k = 0; ; m++, k++) {
        const t = Date.UTC(y, m, 1);
        if (t > t1) break;
        if (t < t0 || k % every) continue;
        el("text", { x: Math.min(X(t), w - 24), y: H - 6 }, svg, MONTH[new Date(t).getUTCMonth()]);
        el("line", { x1: X(t), x2: X(t), y1: H - B, y2: H - B + 4, stroke: MUTED }, svg);
      }
    } else for (let k = 0, n = Math.max(1, Math.min(3, Math.floor(span))); k <= n; k++) { const t = t0 + (t1 - t0) * k / n; el("text", { x: X(t), y: H - 6, "text-anchor": k === 0 ? "start" : k === n ? "end" : "middle" }, svg, nice(t)); }
    (o.events || []).forEach(([d], i) => {
      const x = X(day(d));
      el("line", { x1: x, x2: x, y1: T, y2: H - B, stroke: MUTED, "stroke-dasharray": "2 3" }, svg);
      if (o.eventNumbers) { el("circle", { cx: x, cy: T - 13, r: 9, fill: PAPER, stroke: MUTED }, svg); el("text", { x, y: T - 9, "text-anchor": "middle", class: "strong" }, svg, i + 1); }
    });
    for (const b of o.bars || []) {
      const y = Y(b.value), x0 = X(day(b.start)), x1 = Math.max(X(day(b.end) + DAY), x0 + 3);
      el("line", { x1: x0, x2: x1, y1: y, y2: y, stroke: b.color, "stroke-width": 4 }, svg);
      mark(b.shape, (x0 + x1) / 2, y, b.color, svg, 4);
    }
    for (const s of o.series) {
      let d = "", pen = false;
      s.points.forEach(([t, v]) => { if (v === null) pen = false; else { d += `${pen ? "L" : "M"}${X(t).toFixed(1)} ${Y(v).toFixed(1)}`; pen = true; } });
      el("path", { d, fill: "none", stroke: s.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": s.dash ? "butt" : "round", "stroke-dasharray": s.dash }, svg);
      const v = (k) => s.points[k]?.[1] ?? null;
      s.points.forEach(([t, y], k) => { if (y !== null && v(k - 1) === null && v(k + 1) === null) el("circle", { cx: X(t), cy: Y(y), r: 2.5, fill: s.color }, svg); });
    }
    const cross = el("line", { y1: T, y2: H - B, stroke: INK, "stroke-width": 1, visibility: "hidden" }, svg);
    const dots = o.series.map((s) => { const c = mark("circle", 0, 0, s.color, svg, 4); c.setAttribute("visibility", "hidden"); return c; });
    const pts = o.series[0].points;
    pick(svg, pts.length, (k) => X(pts[k][0]), "x", (k) => {
      const t = pts[k][0], x = X(t);
      cross.setAttribute("x1", x); cross.setAttribute("x2", x); cross.setAttribute("visibility", "visible");
      const rows = [];
      o.series.forEach((s, i) => {
        const v = s.points[k][1];
        dots[i].setAttribute("visibility", v === null ? "hidden" : "visible");
        if (v !== null) { dots[i].setAttribute("cx", x); dots[i].setAttribute("cy", Y(v)); }
        rows.push({ color: s.color, value: v === null ? "no price" : num(v, o.digits ?? 0) + (o.unit || ""), name: s.name });
      });
      for (const b of o.bars || []) if (t >= day(b.start) && t <= day(b.end)) rows.push({ color: b.color, value: num(b.value, 1), name: `estimated, ${b.name}` });
      tip.show(x, T, o.when ? o.when(t) : nice(t), rows);
    }, () => { tip.hide(); cross.setAttribute("visibility", "hidden"); dots.forEach((c) => c.setAttribute("visibility", "hidden")); });
  });
}

/* Rows of estimates with intervals on one shared axis. */
function intervals(box, o) {
  const plot = el("div", {}, box);
  if (o.legend) legend(plot, o.legend);
  responsive(plot, (w) => {
    const narrow = w < 560, L = narrow ? 8 : o.left || 210, R = 14, T = 8, B = 40, gap = o.rowGap || 14;
    const heights = o.rows.map((r) => (narrow ? 22 : 10) + r.marks.length * gap + 8), H = T + B + heights.reduce((a, b) => a + b, 0);
    const [p, svg, tip] = frame(plot, w, H, o.label), X = (v) => L + (v - o.min) / (o.max - o.min) * (w - L - R);
    for (const v of ticks(o.min, o.max, narrow ? 3 : 5)) {
      el("line", { x1: X(v), x2: X(v), y1: T, y2: H - B, stroke: RULE }, svg);
      el("text", { x: Math.max(16, Math.min(w - 14, X(v))), y: H - B + 16, "text-anchor": "middle" }, svg, num(v, o.tick));
    }
    el("text", { x: L, y: H - 6 }, svg, narrow && o.axisShort ? o.axisShort : o.axis);
    const flat = [];
    let y = T;
    el("line", { x1: X(0), x2: X(0), y1: T, y2: H - B, stroke: INK }, svg);
    o.rows.forEach((r, i) => {
      const mid = y + (narrow ? 22 : 10);
      el("text", { x: narrow ? L : L - 12, y: narrow ? y + 15 : y + heights[i] / 2 + 4, "text-anchor": narrow ? "start" : "end", class: "strong halo" }, svg, r.name);
      r.marks.forEach((m, k) => {
        const yy = mid + k * gap + (narrow ? 6 : gap / 2 - 2);
        el("line", { x1: X(m.v[1]), x2: X(m.v[2]), y1: yy, y2: yy, stroke: m.color, "stroke-width": 2 }, svg);
        mark(m.shape, X(m.v[0]), yy, m.color, svg);
        flat.push({ y: yy, x: X(m.v[0]), row: r.name, m });
      });
      y += heights[i];
    });
    const ring = el("rect", { x: L, width: w - L - R, height: gap, fill: INK, opacity: 0.06, visibility: "hidden" }, svg);
    pick(svg, flat.length, (k) => flat[k].y, "y", (k) => {
      const f = flat[k];
      ring.setAttribute("y", f.y - gap / 2); ring.setAttribute("visibility", "visible");
      tip.show(f.x, f.y + 10, f.row, [{ color: f.m.color, value: num(f.m.v[0], o.digits) + (o.unit || ""), name: f.m.name },
        { value: `${num(f.m.v[1], o.digits)} to ${num(f.m.v[2], o.digits)}`, name: o.band }]);
    }, () => { tip.hide(); ring.setAttribute("visibility", "hidden"); });
  });
}

function dots(box, o) {
  const plot = el("div", {}, box);
  legend(plot, [{ name: "Random date", color: MUTED, shape: "circle", line: false }, { name: "1 August, the registered date", color: ARM.portwatch.color, shape: "diamond", line: false }]);
  responsive(plot, (w) => {
    const H = 230, L = 46, R = 10, T = 10, B = 24, [p, svg, tip] = frame(plot, w, H, o.label);
    const X = (t) => L + (t - o.from) / (o.to - o.from) * (w - L - R), Y = (v) => H - B - v / o.max * (H - B - T);
    for (const v of ticks(0, o.max, 4)) { el("line", { x1: L, x2: w - R, y1: Y(v), y2: Y(v), stroke: v ? RULE : INK }, svg); el("text", { x: L - 8, y: Y(v) + 4, "text-anchor": "end" }, svg, num(v, 2)); }
    for (let m = 5; m < 10; m++) el("text", { x: X(Date.UTC(2026, m, 1)), y: H - 6, "text-anchor": "middle" }, svg, MONTH[m]);
    const pts = o.points.slice().sort((a, b) => a[0] - b[0]);
    for (const [t, v] of pts) el("circle", { cx: X(t), cy: Y(v), r: 3.5, fill: MUTED, opacity: 0.8 }, svg);
    mark("diamond", X(o.real[0]), Y(o.real[1]), ARM.portwatch.color, svg, 6);
    const all = [...pts, [...o.real, true]].sort((a, b) => a[0] - b[0]), c = el("circle", { r: 7, fill: "none", stroke: INK, "stroke-width": 2, visibility: "hidden" }, svg);
    pick(svg, all.length, (k) => X(all[k][0]), "x", (k) => {
      const [t, v, real] = all[k];
      c.setAttribute("cx", X(t)); c.setAttribute("cy", Y(v)); c.setAttribute("visibility", "visible");
      tip.show(X(t), Y(v) + 10, nice(t), [{ value: num(v), name: real ? "registered date" : "random date" }]);
    }, () => { tip.hide(); c.setAttribute("visibility", "hidden"); });
  });
}

function table(id, head, rows) {
  const box = document.getElementById(id), t = el("table", {}, box), h = el("tr", {}, el("thead", {}, t)), b = el("tbody", {}, t);
  head.forEach((x) => el("th", { scope: "col" }, h, x));
  for (const r of rows) {
    const tr = el("tr", {}, b);
    r.forEach((x, i) => { const c = el(i ? "td" : "th", i ? {} : { scope: "row" }, tr); if (x instanceof Node) c.append(x); else c.textContent = x; });
  }
}

const get = (n) => fetch(`data/${n}.json`).then((r) => { if (!r.ok) throw new Error(n); return r.json(); });
const $ = (id) => document.getElementById(id);

async function main() {
  const [ix, vis, res, con] = await Promise.all(["index", "visibility", "results", "contracts"].map(get));
  const from = day("2026-03-10"), to = day("2026-11-26"), aug = day("2026-08-01");

  const series = ["political", "portwatch"].map((k) => ({ ...ARM[k], points: ix.dates.map((d, i) => [day(d), ix[k][i]]) }));
  lines($("c-odds"), { series, from, to, min: 0, max: 100, height: 310, top: 26, unit: "%", shade: aug, events: ix.events, eventNumbers: true,
    label: "Line chart of the two odds indices from March to November 2026. The table below has the values." });
  lines($("c-brent"), { series: [{ name: "Dated Brent, US dollars", color: INK, points: ix.brent.dates.map((d, i) => [day(d), ix.brent.usd[i]]) }], legend: false, from, to, min: 60, max: 140, height: 170,
    digits: 1, shade: aug, events: ix.events, label: "Line chart of the dated Brent spot price in dollars, March to November 2026." });
  const brent = new Map(ix.brent.dates.map((d, i) => [d, ix.brent.usd[i]])), pc = (x) => (x === null ? "" : num(x, 0) + "%");
  table("t-odds", ["Date", "Political", "PortWatch", "Brent, USD"], ix.dates.map((d, i) => [nice(day(d)), pc(ix.political[i]), pc(ix.portwatch[i]), brent.has(d) ? num(brent.get(d), 1) : ""]));

  const shape = { IEA: "circle", EIA: "square", Kpler: "diamond", Windward: "circle" }, orange = ARM.portwatch.color;
  lines($("c-vis"), { series: [{ name: "Seen by PortWatch, 7-day average", color: INK, points: vis.dates.map((d, i) => [day(d), vis.visible[i]]) }], from: day("2026-02-01"), to: day("2026-11-30"), min: 0, max: 60, height: 300,
    digits: 1, shade: aug, bars: vis.estimates.map((e) => ({ ...e, value: e.tankers, name: e.publisher, color: orange, shape: shape[e.publisher] })),
    legend: [{ name: "Seen by PortWatch, 7-day average", color: INK }, { name: "Published estimate over its period (circle: IEA or Windward, square: EIA, diamond: Kpler)", color: orange, width: 4 }],
    label: "Tankers a day in the strait: PortWatch's count against published estimates. The table below has every estimate and its source." });
  table("t-vis", ["Period", "Publisher", "Estimated tankers", "Seen", "Share seen", "Source"], vis.estimates.map((e) => {
    const a = el("a", { href: e.source, rel: "noopener" }, null, new URL(e.source).hostname.replace("www.", ""));
    return [`${nice(day(e.start))} to ${nice(day(e.end))}`, e.publisher, num(e.tankers, 1), num(e.visible, 1), num(100 * e.ratio, 0) + "%", a];
  }));

  const arm = (k, v) => ({ v, color: ARM[k].color, shape: k === "political" ? "circle" : "square", name: ARM[k].name });
  const armLegend = [{ ...ARM.political, shape: "circle" }, { ...ARM.portwatch, dash: undefined, shape: "square" }];
  intervals($("c-arms"), { rows: [["Before 1 August", "early"], ["From 1 August", "late"]].map(([name, q]) => ({ name, marks: ["political", "portwatch"].map((k) => arm(k, res.arms[k][q])) })),
    legend: armLegend, min: -0.18, max: 0.02, tick: 2, digits: 3, rowGap: 22, left: 130, band: "95% interval", axis: "Change in log-odds when Brent rises by one standard deviation", axisShort: "Change in log-odds per unit of Brent return",
    label: "Response of each group's odds to oil before and after 1 August, with 95 percent intervals." });
  table("t-arms", ["Contracts", "Before 1 August", "95% interval", "From 1 August", "95% interval"], ["political", "portwatch"].map((k) => {
    const { early: a, late: b } = res.arms[k];
    return [ARM[k].name, num(a[0]), `${num(a[1])} to ${num(a[2])}`, num(b[0]), `${num(b[1])} to ${num(b[2])}`];
  }));

  for (const [id, key, name, min, max] of [["c-h1", "h1", "average gap", -0.06, 0.08], ["c-h2", "h2", "change in the gap", -0.1, 0.14]])
    intervals($(id), { rows: res.tests.map((t) => ({ name: t.name, marks: [{ v: t[key], color: t.name === "Main test" ? INK : MUTED, shape: "circle", name }] })), min, max, tick: 2, digits: 3, band: "95% interval", rowGap: 12,
      axis: "Log-odds per unit of return. Above zero: PortWatch odds respond less", axisShort: "Above zero: PortWatch odds respond less", label: `The ${name} in the main test and twelve other versions, with 95 percent intervals.` });
  const pv = (x) => (x <= 0.0005 ? "0.0005" : num(x, x < 0.1 ? 3 : 2));
  table("t-tests", ["Version", "Average gap", "95% interval", "p", "Change after the break", "95% interval", "p", "p after the correction for two tests", "Steps"],
    res.tests.map((t) => [t.name, num(t.h1[0]), `${num(t.h1[1])} to ${num(t.h1[2])}`, pv(t.h1_p), num(t.h2[0]), `${num(t.h2[1])} to ${num(t.h2[2])}`, pv(t.h2_p), pv(t.h2_two), t.steps]));
  table("t-placebo", ["Break date", "Change in the gap"], [["1 Aug (registered)", num(res.placebo.estimate)], ...res.placebo.dates.map((d, i) => [d, res.placebo.b2[i]]).sort((a, b) => a[0].localeCompare(b[0])).map(([d, v]) => [nice(day(d)), num(v)])]);
  dots($("c-placebo"), { points: res.placebo.dates.map((d, i) => [day(d), res.placebo.b2[i]]), real: [aug, res.placebo.estimate], from: day("2026-05-10"), to: day("2026-10-25"), max: 0.065,
    label: "Estimated change in the gap when the break is placed on 200 random dates, with 1 August in the middle of the cloud." });

  intervals($("c-favar"), { rows: res.favar.map((f) => ({ name: f.name, marks: ["political", "portwatch"].map((k) => arm(k, f[k])) })), legend: armLegend, min: 0, max: 25, tick: 0, digits: 1, unit: "%", rowGap: 20, left: 200, band: "90% band",
    axis: "Share of Brent's 10-day forecast error variance, %", axisShort: "Share of Brent's 10-day variance, %", label: "Share of Brent's variance explained by surprises in each group of odds, under four orderings." });
  table("t-favar", ["Order of the variables", "Political, %", "90% band", "PortWatch, %", "90% band", "Probability that political is larger"],
    res.favar.map((f) => [f.name, num(f.political[0], 1), `${num(f.political[1], 1)} to ${num(f.political[2], 1)}`, num(f.portwatch[0], 1), `${num(f.portwatch[1], 1)} to ${num(f.portwatch[2], 1)}`, f.prob < 0.005 ? "<0.01" : num(f.prob, 2)]));

  explorer(con);
}

function explorer({ rules, contracts }) {
  const sel = $("contract"), box = $("c-contract"), facts = $("facts");
  for (const [arm, label] of [["portwatch", "Settles on the PortWatch ship count"], ["political", "Settles on political events"]]) {
    const g = el("optgroup", { label }, sel);
    contracts.forEach((c, i) => { if (c.arm === arm) el("option", { value: i }, g, c.question + (c.main ? "" : " (low volume)")); });
  }
  const show = () => {
    const c = contracts[+sel.value], r = rules[c.family], t0 = Date.parse(c.start + ":00Z");
    box.replaceChildren(); facts.replaceChildren();
    const pts = c.hours.flatMap((h, i) => [...(i && h - c.hours[i - 1] > 12 ? [[t0 + (h - 12) * 36e5, null]] : []), [t0 + h * 36e5, c.price[i] * 100]]);
    lines(box, { series: [{ name: "Price of YES", color: ARM[c.arm].color, points: pts }], legend: false, from: pts[0][0], to: Math.max(pts[pts.length - 1][0], pts[0][0] + 2 * DAY), min: 0, max: 100, height: 240, unit: "%", digits: 1,
      when: (t) => `${nice(t)}, ${String(new Date(t).getUTCHours()).padStart(2, "0")}:00 UTC`, label: `Odds of: ${c.question} Last price ${num(pts[pts.length - 1][1], 1)} percent.` });
    const a = el("a", { href: `https://polymarket.com/market/${c.slug}`, rel: "noopener" }, null, "Full rules on Polymarket");
    for (const [k, v] of [["Question", c.question], ["Settles on", r.settles], ["Rule in short", r.rule], ["Deadline", `${nice(day(c.deadline))} ${c.deadline.slice(0, 4)}, end of day in New York`], ["Outcome", c.outcome === "Open" ? "Not settled when the data were frozen" : c.outcome],
      ["Volume", c.main ? `${(c.volume / 1e6).toFixed(2)} million US dollars` : `${c.volume.toLocaleString("en-US")} US dollars`], ["In the main test", !c.main ? "No, lifetime volume below 100,000 dollars" : c.used === false ? "No, too few usable prices" : "Yes"], ["Source", a]]) {
      el("dt", {}, facts, k); const d = el("dd", {}, facts); d.append(v);
    }
  };
  sel.addEventListener("change", show);
  const first = contracts.findIndex((c) => c.id === "2176270");
  sel.value = String(first < 0 ? 0 : first);
  show();
}

main().catch((e) => { document.querySelectorAll(".needs-js").forEach((x) => { x.textContent = "The chart data could not be loaded. The paper has the same figures."; }); throw e; });
