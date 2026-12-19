// Back & posture card: back roundness read from the rider's silhouette, plotted
// on a shared time axis (displacement, roundness map, average back shape) and
// synced to the video.
import { t as tr } from "./i18n.js";
import { h, svg, icon, statusBadge, num0, fix } from "./util.js";
import { frameIndex } from "./overlay.js";

const M = { t: 14, r: 12, b: 28, l: 44 };
const PAD = 38;
const H = 190;
const BADGE = { ok: "badge-ok", watch: "badge-watch", fix: "badge-fix" };

/** Status of a roundness index (%) against the backend's thresholds. */
export function backStatus(v, thresholds) {
  if (v == null || !thresholds) return null;
  return v < thresholds[0] ? "ok" : v < thresholds[1] ? "watch" : "fix";
}

/** Shared frame for the displacement chart: time axis and playback cursor. */
function timeChart(root, post, W, label) {
  const IW = W - M.l - M.r, IH = H - M.t - M.b;
  const { t0, t1 } = post.heat;
  const x = (t) => M.l + ((t - t0) / (t1 - t0 || 1)) * IW;
  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": label });
  const axis = svg("g", { class: "axis" });
  const step = [1, 2, 5, 10, 15, 30, 60].find((s) => (t1 - t0) / s <= (W < 420 ? 4 : 7)) || 60;
  for (let t = Math.ceil(t0 / step) * step; t <= t1 + 1e-6; t += step) {
    axis.append(svg("text", { x: x(t), y: H - 8, "text-anchor": "middle" }, `${t}s`));
  }
  chart.append(axis);
  const cursor = svg("line", { class: "cursor-line", y1: M.t, y2: M.t + IH, visibility: "hidden" });
  root.append(chart);
  return {
    chart, x, IW, IH,
    // Call after drawing so the cursor sits on top
    cursor() {
      chart.append(cursor);
      return (t) => {
        if (t == null) return cursor.setAttribute("visibility", "hidden");
        cursor.setAttribute("x1", x(t));
        cursor.setAttribute("x2", x(t));
        cursor.setAttribute("visibility", "visible");
      };
    },
    // Click anywhere on the plot to seek
    seekable(onSeek) {
      chart.addEventListener("click", (e) => {
        const r = chart.getBoundingClientRect();
        const sx = ((e.clientX - r.left) / r.width) * W;
        if (sx >= M.l && sx <= M.l + IW) onSeek?.(t0 + ((sx - M.l) / IW) * (t1 - t0));
      });
    },
  };
}

function displacementChart(root, post, W, onSeek) {
  const d = post.displacement;
  const top = Math.max(1, ...[...d.hip, ...d.shoulder].filter((v) => v != null));
  const hi = 4 * ([1, 2, 5, 10, 20, 50, 100].find((s) => 4 * s >= top) || Math.ceil(top / 4));
  const c = timeChart(root, post, W, tr("Hip and shoulder vertical displacement, up to {n} {u}.", { n: num0(hi), u: d.unit }));
  const y = (v) => M.t + c.IH - (v / hi) * c.IH;
  const grid = svg("g", { class: "grid" }), axis = c.chart.querySelector(".axis");
  for (let k = 0; k <= 4; k++) {
    const v = (hi * k) / 4;
    grid.append(svg("line", { x1: M.l, x2: M.l + c.IW, y1: y(v), y2: y(v) }));
    axis.append(svg("text", { x: M.l - 8, y: y(v) + 4, "text-anchor": "end" }, num0(v)));
  }
  c.chart.prepend(grid);
  for (const [key, cls] of [["shoulder", "series series-2"], ["hip", "series"]]) {
    const pts = d.t.map((t, i) => (d[key][i] == null ? null : `${c.x(t).toFixed(1)},${y(d[key][i]).toFixed(1)}`));
    c.chart.append(svg("polyline", { class: cls, points: pts.filter(Boolean).join(" ") }));
  }
  c.seekable(onSeek);
  return c.cursor();
}

const BIN = 15;

/**
 * Back roundness around the crank: how far the back bows (% of its length) at each crank angle,
 * drawn like the knee ring. The two threshold rings split it into neutral, slight and rounded, so
 * a rounding that belongs to one part of the stroke shows as a bulge there.
 */
function roundRing(root, post, track, S) {
  const C = S / 2, R1 = C - PAD, R0 = R1 * 0.36;
  const [thA, thB] = post.thresholds;
  const th = track.theta, bi = track.back_index;
  const vals = bi.filter((v) => v != null);
  const hi = Math.max(thB * 1.6, Math.ceil(Math.max(...vals) + 1)), lo = Math.min(0, Math.floor(Math.min(...vals)));
  const rad = (v) => R0 + ((Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * (R1 - R0);
  const px = (t, r) => C + r * Math.sin((t * Math.PI) / 180);
  const py = (t, r) => C - r * Math.cos((t * Math.PI) / 180);
  const chart = svg("svg", { viewBox: `0 0 ${S} ${S}`, role: "img",
    "aria-label": tr("Back curve around the crank: {a} % on average, {b} % at its worst.", { a: fix(post.roundness), b: fix(Math.max(...vals)) }) });

  const ringPath = (r) => `M${C},${C - r}A${r},${r} 0 1 1 ${C},${C + r}A${r},${r} 0 1 1 ${C},${C - r}Z`;
  const zone = (r0, r1, cls) => chart.append(svg("path", { class: `zone ${cls}`, "fill-rule": "evenodd", d: ringPath(r1) + ringPath(r0) }));
  zone(R0, rad(thA), "z-ok"); zone(rad(thA), rad(thB), "z-watch"); zone(rad(thB), R1, "z-fix");
  const grid = svg("g", { class: "grid" }), axis = svg("g", { class: "axis" });
  for (const t of [0, 90, 180, 270]) {
    grid.append(svg("line", { x1: px(t, R0), y1: py(t, R0), x2: px(t, R1), y2: py(t, R1) }));
    const anchor = t === 90 ? "start" : t === 270 ? "end" : "middle";
    axis.append(svg("text", { x: px(t, R1 + 10), y: py(t, R1 + 10) + (t === 0 ? 0 : t === 180 ? 9 : 4), "text-anchor": anchor },
      tr({ 0: "TDC", 90: "3 o'clock", 180: "BDC", 270: "9 o'clock" }[t])));
  }
  for (const v of [thA, thB]) {
    grid.append(svg("circle", { cx: C, cy: C, r: rad(v), class: "thr" }));
    axis.append(svg("text", { x: C + 4, y: C - rad(v) + 12, class: "halo" }, `${v}%`));
  }
  chart.append(grid);

  // Every frame as a faint dot, then the mean per 15° of crank
  const bins = Array.from({ length: 360 / BIN }, () => []);
  const dots = svg("g", { class: "samples" });
  th.forEach((t, i) => {
    if (t == null || bi[i] == null) return;
    bins[Math.floor((t % 360) / BIN)].push(bi[i]);
    dots.append(svg("circle", { cx: px(t, rad(bi[i])), cy: py(t, rad(bi[i])), r: 1.6 }));
  });
  chart.append(dots);
  const mean = bins.map((b, k) => (b.length >= 2 ? { t: k * BIN + BIN / 2, v: b.reduce((a, c) => a + c, 0) / b.length } : null));
  const ok = mean.filter(Boolean);
  if (ok.length > 2) {
    chart.append(svg("polygon", { class: "series", points: ok.map((m) => `${px(m.t, rad(m.v)).toFixed(1)},${py(m.t, rad(m.v)).toFixed(1)}`).join(" ") }));
    for (const m of ok) chart.append(svg("circle", { class: `pt s-${backStatus(m.v, post.thresholds)}`, cx: px(m.t, rad(m.v)), cy: py(m.t, rad(m.v)), r: 3.5 }));
  }
  chart.append(axis);

  const centre = svg("g", { class: "centre" });
  const cName = svg("text", { x: C, y: C - 4, "text-anchor": "middle", class: "centre-name" }, tr("Back shape"));
  const cVal = svg("text", { x: C, y: C + 18, "text-anchor": "middle", class: "centre-val" }, "");
  centre.append(cName, cVal);
  chart.append(centre);
  const cursor = svg("g", { class: "cursor", visibility: "hidden" });
  const cLine = svg("line", {}), cDot = svg("circle", { r: 5 });
  cursor.append(cLine, cDot);
  chart.append(cursor);
  root.append(h("div", { class: "ring", style: `max-width:${S}px` }, chart));

  return (t) => {
    const i = t == null ? -1 : frameIndex(track.t, t);
    const a = i < 0 ? null : th[i], v = i < 0 ? null : bi[i];
    if (a == null || v == null) { cursor.setAttribute("visibility", "hidden"); cVal.textContent = ""; return; }
    cLine.setAttribute("x1", px(a, R0)); cLine.setAttribute("y1", py(a, R0));
    cLine.setAttribute("x2", px(a, R1)); cLine.setAttribute("y2", py(a, R1));
    cDot.setAttribute("cx", px(a, rad(v))); cDot.setAttribute("cy", py(a, rad(v)));
    cursor.setAttribute("visibility", "visible");
    cVal.textContent = `${fix(v)} %`;
  };
}

/**
 * One back shape for the whole clip: the mean over every pedal stroke as a line, the spread
 * between the most arched and the most rounded stroke as a band, and the stroke on screen on top.
 */
function shapeChart(root, post, W) {
  const strokes = (post.strokes || []).filter((s) => s.shape?.length);
  const n = post.stations.length;
  const peak = Math.max(0, ...strokes.flatMap((x) => x.shape.filter((v) => v != null).map(Math.abs)));
  const lim = Math.max(1, post.thresholds[1] * 1.4, peak * 1.05);
  const IW = W - M.l - M.r, IH = H - M.t - M.b, cx = M.l + IW / 2;
  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": tr("Average back shape over {n} pedal strokes, with the spread between strokes.", { n: strokes.length }) });
  const X = (v) => cx + (v / lim) * (IW / 2 - 6);
  const Y = (i) => M.t + IH - 4 - (i / (n - 1)) * (IH - 8);
  const axis = svg("g", { class: "axis" });
  axis.append(svg("text", { x: M.l - 8, y: M.t + 10, "text-anchor": "end" }, "Shldr"), svg("text", { x: M.l - 8, y: M.t + IH, "text-anchor": "end" }, "Hips"),
    svg("text", { x: M.l, y: H - 8, "text-anchor": "start" }, `← ${tr("arched")}`), svg("text", { x: W - M.r, y: H - 8, "text-anchor": "end" }, `${tr("rounded")} →`));
  chart.append(svg("line", { class: "ref", x1: cx, x2: cx, y1: M.t + 4, y2: M.t + IH - 4 }));
  const stat = Array.from({ length: n }, (_, i) => {
    const v = strokes.map((s) => s.shape[i]).filter((x) => x != null);
    return v.length ? { lo: Math.min(...v), hi: Math.max(...v), mean: v.reduce((a, b) => a + b, 0) / v.length } : null;
  });
  const idx = stat.map((_, i) => i).filter((i) => stat[i]);
  if (idx.length > 1) {
    const up = idx.map((i) => `${X(stat[i].hi).toFixed(1)},${Y(i).toFixed(1)}`);
    const down = idx.slice().reverse().map((i) => `${X(stat[i].lo).toFixed(1)},${Y(i).toFixed(1)}`);
    chart.append(svg("polygon", { class: "spread", points: [...up, ...down].join(" ") }),
      svg("polyline", { class: "series", points: idx.map((i) => `${X(stat[i].mean).toFixed(1)},${Y(i).toFixed(1)}`).join(" ") }));
  }
  const live = svg("polyline", { class: "live", points: "", visibility: "hidden" });
  chart.append(live, axis);
  root.append(chart);
  let active = -1;
  return (t) => {
    const i = t == null ? -1 : strokes.findIndex((s) => t >= s.t0 && t <= s.t1 + 0.02);
    if (i === active) return;
    active = i;
    if (i < 0) return live.setAttribute("visibility", "hidden");
    live.setAttribute("points", strokes[i].shape.map((v, k) => (v == null ? null : `${X(v).toFixed(1)},${Y(k).toFixed(1)}`)).filter(Boolean).join(" "));
    live.setAttribute("visibility", "visible");
  };
}

/**
 * Fill the Back & posture card. Returns a setTime(t) for playback sync, or
 * null when the fit has no posture data (photos, RTMPose, pre-3.0 fits).
 */
export function renderPosture(card, d, onSeek) {
  const post = d.posture, check = d.posture_check;
  card.hidden = !post?.available && !check?.checks?.length;
  if (card.hidden) return null;
  const head = card.querySelector("[data-posture-badges]");
  const body = card.querySelector("[data-posture-body]");
  head.replaceChildren(
    post?.available ? h("span", { class: `badge ${BADGE[post.status]}` }, icon(post.status === "ok" ? "circle-check" : "triangle-alert"), post.label) : "",
    check ? h("span", { class: "badge" }, tr("Posture {s}/100", { s: check.score })) : "");
  body.replaceChildren();

  const kv = (label, value, sub) => h("div", { class: "readout" },
    h("div", { class: "readout-label" }, label), h("div", { class: "readout-value" }, value), h("div", { class: "readout-sub" }, sub || ""));
  if (post?.available) {
    const tm = post.timing;
    body.append(h("div", { class: "kv kv-5" },
      kv("Back curve", `${fix(post.roundness)} %`, post.bulge_mm ? tr("≈ {n} mm bulge", { n: num0(post.bulge_mm) }) : "of back length"),
      kv("Rounded frames", `${Math.round(post.rounded_share * 100)}%`, post.worst_stroke ? tr("worst: stroke {n}", { n: post.worst_stroke }) : ""),
      kv("Avg stroke", tm ? `${fix(tm.avg, 2)} s` : "–", tm ? tr("{n}% variation", { n: tm.cv_pct }) : ""),
      kv("Fastest", tm ? `${fix(tm.fastest.duration, 2)} s` : "–", tm ? tr("stroke {n}", { n: tm.fastest.n }) : ""),
      kv("Slowest", tm ? `${fix(tm.slowest.duration, 2)} s` : "–", tm ? tr("stroke {n}", { n: tm.slowest.n }) : "")));
  }
  if (check?.checks?.length) {
    body.append(h("ul", { class: "posture-checks" }, check.checks.map((c) => h("li", {}, statusBadge(c.status),
      h("div", {}, h("p", { class: "posture-check-title" }, c.label, h("span", { class: "num t-secondary" }, c.value)),
        h("p", { class: "t-small t-secondary" }, c.detail))))));
  }

  const setters = [];
  if (post?.available) {
    const grid = h("div", { class: "posture-charts" });
    body.append(grid);
    const wide = card.clientWidth > 760;
    const W = Math.max(280, Math.round((card.clientWidth || 700) / (wide ? 3 : 1) - (wide ? 24 : 48)));
    const sw = (cls, label) => h("span", {}, h("i", { class: `sw ${cls}` }), label);
    const panel = (title, sub, key) => {
      const c = h("div", { class: "chart-wrap" });
      grid.append(h("figure", { class: "posture-chart" },
        h("figcaption", {}, h("span", { class: "posture-chart-title" }, title), h("span", { class: "t-caption" }, sub)),
        c, key ? h("div", { class: "chart-key" }, ...key) : ""));
      return c;
    };
    if (post.displacement) {
      setters.push(displacementChart(panel("Vertical displacement", tr("Rise above lowest point ({u})", { u: post.displacement.unit }),
        [sw("sw-series", "Hip"), sw("sw-series-2", "Shoulder")]), post, W, onSeek));
    }
    const tk = d.track;
    if (tk?.theta && tk?.back_index?.some((v) => v != null)) {
      setters.push(roundRing(panel("Back curve around the crank", "Dots are single frames, the line is the mean per 15° of crank",
        [sw("sw-ok", "Neutral"), sw("sw-watch", "Slight"), sw("sw-fix", "Rounded")]), post, tk, Math.min(W, 340)));
    }
    setters.push(shapeChart(panel("Average back shape", "Band: most arched to most rounded stroke. The stroke on screen is drawn over it"), post, W));
  }
  body.append(h("p", { class: "t-caption" },
    "Back shape is traced from your silhouette, hips to shoulders, as how far it bows away from a straight line. A 2D estimate: loose clothing can add a little curve."));
  return (t) => setters.forEach((s) => s(t));
}
