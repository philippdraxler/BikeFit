// Joint angle around the crank: one pedal stroke is a circle, so the angle is drawn as the
// distance from the centre. Target bands are rings, the fitted curve closes on itself, and the
// playback cursor is the crank arm. Top = top dead centre, clockwise like the pedals.
import { t as tr } from "./i18n.js";
import { h, svg, deg } from "./util.js";

const PAD = 38;
const NAMES = { knee: "Knee angle", hip: "Hip angle", ankle: "Ankle angle" };
const SHORT = { knee: "Knee", hip: "Hip", ankle: "Ankle" };
const CLOCK = { 0: "TDC", 90: "3 o'clock", 180: "BDC", 270: "9 o'clock", 360: "TDC" };

function bandsFor(joint, ranges) {
  if (joint === "knee") {
    return [
      { range: ranges.knee_ext, label: "Extension target" },
      { range: ranges.knee_flex, label: "Bend target" },
    ];
  }
  if (joint === "hip") return [{ range: ranges.hip_closed, label: "Closed-hip target" }];
  return [];
}

export function renderStrokeChart(root, tableRoot, keyRoot, stroke, ranges, joint, ghost = null) {
  root.replaceChildren();
  tableRoot.replaceChildren();
  keyRoot.replaceChildren();
  const curve = stroke?.curves?.[joint];
  if (!curve) {
    root.append(h("p", { class: "t-small t-muted" }, "Not enough clear strokes to model this joint."));
    return { setCursor() {}, setGhost() {} };
  }
  const S = Math.round(Math.min(440, Math.max(300, root.clientWidth || 440)));
  const C = S / 2, R1 = C - PAD, R0 = R1 * 0.36;
  const theta = stroke.curves.theta;
  const st = stroke.samples.theta, sv = stroke.samples[joint] || [];
  const bands = bandsFor(joint, ranges).filter((b) => b.range);

  // Radial domain: data + bands, rounded out to 10°
  const vals = [...curve, ...sv.filter((v) => v != null), ...bands.flatMap((b) => b.range)];
  const lo = Math.floor((Math.min(...vals) - 4) / 10) * 10;
  const hi = Math.ceil((Math.max(...vals) + 4) / 10) * 10;
  const rad = (v) => R0 + ((v - lo) / (hi - lo)) * (R1 - R0);
  const px = (t, r) => C + r * Math.sin((t * Math.PI) / 180);
  const py = (t, r) => C - r * Math.cos((t * Math.PI) / 180);
  const at = (t, v) => `${px(t, rad(v)).toFixed(1)},${py(t, rad(v)).toFixed(1)}`;

  const i_max = curve.indexOf(Math.max(...curve));
  const i_min = curve.indexOf(Math.min(...curve));
  const label = tr("{j} across the pedal stroke: ranges from {a} at {ta}° crank to {b} at {tb}° crank.", { j: tr(NAMES[joint]), a: deg(curve[i_min]), ta: theta[i_min], b: deg(curve[i_max]), tb: theta[i_max] });
  const chart = svg("svg", { viewBox: `0 0 ${S} ${S}`, role: "img", "aria-label": label });

  // Value rings and the four crank spokes
  const grid = svg("g", { class: "grid" });
  const axis = svg("g", { class: "axis" });
  const step = hi - lo > 80 ? 20 : 10;
  for (let v = lo + step; v <= hi; v += step) {
    grid.append(svg("circle", { cx: C, cy: C, r: rad(v) }));
    axis.append(svg("text", { x: C + 4, y: C - rad(v) + 12, class: "halo" }, `${v}°`));
  }
  for (const t of [0, 90, 180, 270]) {
    grid.append(svg("line", { x1: px(t, R0), y1: py(t, R0), x2: px(t, R1), y2: py(t, R1) }));
    const anchor = t === 90 ? "start" : t === 270 ? "end" : "middle";
    axis.append(svg("text", { x: px(t, R1 + 10), y: py(t, R1 + 10) + (t === 0 ? 0 : t === 180 ? 9 : 4), "text-anchor": anchor }, tr(CLOCK[t])));
  }
  chart.append(grid);

  // Target bands are rings
  for (const b of bands) {
    const [r0, r1] = [rad(b.range[0]), rad(b.range[1])];
    const ring = (r) => `M${C},${C - r}A${r},${r} 0 1 1 ${C},${C + r}A${r},${r} 0 1 1 ${C},${C - r}Z`;
    chart.append(svg("path", { class: "band", "fill-rule": "evenodd", d: ring(r1) + ring(r0) }));
  }
  const maxT = theta[i_max], minT = theta[i_min];
  keyRoot.append(
    h("span", {}, h("i", { class: "line" }), "Fitted curve"),
    h("span", {}, h("i", { class: "dot" }), "Individual frames"),
    ...bands.map((b) => h("span", {}, h("i"), `${tr(b.label)} ${b.range[0]}–${b.range[1]}°`)),
    h("span", { class: "chart-key-note" }, tr("Largest {a} at {t}°, smallest {b} at {u}° crank", { a: deg(curve[i_max]), t: maxT, b: deg(curve[i_min]), u: minT })));

  // Per-frame samples (context), then the fitted curve (the data)
  const dots = svg("g", { class: "samples" });
  st.forEach((t, i) => {
    if (sv[i] != null) dots.append(svg("circle", { cx: px(t, rad(sv[i])), cy: py(t, rad(sv[i])), r: 1.6 }));
  });
  chart.append(dots);
  chart.append(svg("polygon", { class: "series", points: theta.map((t, i) => at(t, curve[i])).join(" ") }));
  // What-if ring from the simulator: dashed, clamped to the drawing so a big change can't leave it
  const ghostLine = svg("polygon", { class: "series ghost", visibility: "hidden" });
  const ghostKey = h("span", { hidden: true }, h("i", { class: "line ghost" }), "After the simulated change");
  keyRoot.append(ghostKey);
  const setGhost = (g) => {
    const show = joint === "knee" && g && g.some((v, i) => Math.abs(v - curve[i]) > 0.3);
    ghostLine.setAttribute("visibility", show ? "visible" : "hidden");
    ghostKey.hidden = !show;
    if (show) ghostLine.setAttribute("points", theta.map((t, i) => at(t, Math.max(lo, Math.min(hi, g[i])))).join(" "));
  };
  chart.append(ghostLine);
  setGhost(ghost);

  // Label only the extremes
  const ext = svg("g", { class: "extreme" });
  for (const [i, below] of [[i_max, false], [i_min, true]]) {
    const cx = px(theta[i], rad(curve[i])), cy = py(theta[i], rad(curve[i]));
    ext.append(svg("circle", { cx, cy, r: 4.5 }));
    // The label sits on the inner side of the curve so it never leaves the drawing
    const inward = rad(curve[i]) - 16;
    ext.append(svg("text", { class: "halo", x: px(theta[i], inward), y: py(theta[i], inward) + 4, "text-anchor": "middle" },
      `${below ? "Min" : "Max"} ${deg(curve[i])}`));
  }
  chart.append(ext);
  chart.append(axis);

  // Centre readout: follows the cursor or the pointer
  const centre = svg("g", { class: "centre" });
  const cName = svg("text", { x: C, y: C - 6, "text-anchor": "middle", class: "centre-name" }, tr(SHORT[joint]));
  const cVal = svg("text", { x: C, y: C + 16, "text-anchor": "middle", class: "centre-val" }, "");
  const cSub = svg("text", { x: C, y: C + 32, "text-anchor": "middle", class: "centre-sub" }, "");
  centre.append(cName, cVal, cSub);
  chart.append(centre);

  const valueAt = (t) => {
    const k = (((t % 360) + 360) % 360) / 5;
    const i0 = Math.floor(k) % curve.length, i1 = (i0 + 1) % curve.length;
    return curve[i0] + (curve[i1] - curve[i0]) * (k - Math.floor(k));
  };
  const spoke = (g, line, dot, t) => {
    const v = valueAt(t);
    line.setAttribute("x1", px(t, R0)); line.setAttribute("y1", py(t, R0));
    line.setAttribute("x2", px(t, R1)); line.setAttribute("y2", py(t, R1));
    dot.setAttribute("cx", px(t, rad(v))); dot.setAttribute("cy", py(t, rad(v)));
    g.setAttribute("visibility", "visible");
    return v;
  };
  const readout = (t) => {
    if (t == null) { cVal.textContent = ""; cSub.textContent = ""; return; }
    cVal.textContent = deg(valueAt(t));
    cSub.textContent = `${Math.round(t)}°`;
  };

  // Playback cursor: the crank arm, synced to the video
  const cursor = svg("g", { class: "cursor", visibility: "hidden" });
  const cLine = svg("line", {}), cDot = svg("circle", { r: 5 });
  cursor.append(cLine, cDot);
  chart.append(cursor);
  let playT = null;

  // Hover: snap to the 5° grid
  const hover = svg("g", { class: "hover", visibility: "hidden" });
  const hLine = svg("line", {}), hDot = svg("circle", { r: 4 });
  hover.append(hLine, hDot);
  chart.append(hover);
  const hit = svg("circle", { cx: C, cy: C, r: R1 + 6, fill: "transparent" });
  chart.append(hit);
  const show = (clientX, clientY) => {
    const r = chart.getBoundingClientRect();
    const dx = ((clientX - r.left) / r.width) * S - C, dy = ((clientY - r.top) / r.height) * S - C;
    const t = (Math.round(((Math.atan2(dx, -dy) * 180) / Math.PI + 360) / 5) * 5) % 360;
    spoke(hover, hLine, hDot, t);
    readout(t);
  };
  const hide = () => {
    hover.setAttribute("visibility", "hidden");
    readout(playT);
  };
  hit.addEventListener("pointermove", (e) => show(e.clientX, e.clientY));
  hit.addEventListener("pointerdown", (e) => show(e.clientX, e.clientY));
  hit.addEventListener("pointerleave", hide);

  root.append(h("div", { class: "ring" }, chart));
  root.querySelector(".ring").style.maxWidth = `${S}px`;

  // Table view (every 30°)
  const rows = theta.map((t, i) => [t, curve[i]]).filter(([t]) => t % 30 === 0);
  tableRoot.append(
    h("table", { class: "data-table" },
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Crank angle"), h("th", { scope: "col" }, NAMES[joint]))),
      h("tbody", {}, rows.map(([t, v]) => h("tr", {}, h("td", {}, `${t}°${CLOCK[t] ? ` (${CLOCK[t]})` : ""}`), h("td", {}, deg(v)))))),
  );

  return {
    setGhost,
    setCursor(t) {
      playT = t != null && isFinite(t) ? t : null;
      if (playT == null) cursor.setAttribute("visibility", "hidden");
      else spoke(cursor, cLine, cDot, playT);
      if (hover.getAttribute("visibility") !== "visible") readout(playT);
    },
  };
}

export const chartTitle = (joint) => tr("{j} through the pedal stroke", { j: tr(NAMES[joint]) });
