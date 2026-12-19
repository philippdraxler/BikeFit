// BikeFit Fit Studio: router and views.
import {
  $, $$, h, svg, icon, api, upload, toast, store, deg, mm, num0, pct, dateFmt, clock,
  reducedMotion, withLang, fix,
} from "./util.js";
import { poseAt, drawPose, fitCanvas, containRect } from "./overlay.js";
import { renderStrokeChart, chartTitle } from "./chart.js";
import { renderPosture, backStatus } from "./posture.js";
import { openLive, initLive, closeLive } from "./live.js";
import { logoAnim, loaderBlock } from "./logo.js";
import { createIntake } from "./intake.js";
import { renderSimulator, renderCalc } from "./calc.js";
import { compareTable, leftRightNotes, isLeftRight, openSideBySide, loadFit } from "./compare.js";
import { t, getLang, setLang, initI18n } from "./i18n.js";
import { renderProtocol, initProtocolSteps } from "./protocol.js";
import { showHistory } from "./history.js";
import { renderTraining } from "./training.js";

const app = {
  config: null,
  demo: null,
  wizard: { profile: null, flexibility: "average", pains: new Set(), file: null, sample: null },
  fit: null,          // current session data
  player: null,       // video/overlay controller
  pendingDelete: null,
};

// ======================================================================
// Router
// ======================================================================
const TITLES = { home: "BikeFit · Bike fit from a phone video", fits: "My measurements · BikeFit", new: "New measurement · BikeFit", analyzing: "Measuring · BikeFit", fit: "Finding report · BikeFit", history: "History · BikeFit" };

function parseHash() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [path, query = ""] = raw.split("?");
  const parts = path.split("/").filter(Boolean);
  return { view: parts[0] || "home", id: parts[1], params: new URLSearchParams(query) };
}

let firstRoute = true;
async function route() {
  const { view, id, params } = parseHash();
  const known = ["home", "fits", "new", "analyzing", "fit", "history"];
  const name = known.includes(view) ? view : "home";
  if (name !== "fit") app.player?.destroy();
  if (name !== "home") stopHero();
  closeLive();
  $$("[data-view]").forEach((s) => (s.hidden = s.dataset.view !== name));
  $$("[data-nav]").forEach((a) => a.toggleAttribute("aria-current", a.dataset.nav === name || ((name === "fit" || name === "history") && a.dataset.nav === "fits")));
  $$("[data-nav][aria-current]").forEach((a) => a.setAttribute("aria-current", "page"));
  $("#btn-new-fit").hidden = name === "new" || name === "analyzing";
  document.title = t(TITLES[name]);

  if (name === "home") await showHome();
  else if (name === "fits") await showFits();
  else if (name === "new") showWizard(params.get("step") || (store.get("onboarded") ? "rider" : "welcome"));
  else if (name === "analyzing") watchJob(id);
  else if (name === "fit") await showFit(id);
  else if (name === "history") await showHistory(app.config, params);

  if (!firstRoute) {
    window.scrollTo({ top: 0 });
    const heading = $(`[data-view="${name}"] h1:not([hidden])`);
    const panelHeading = name === "new" ? $(`[data-panel]:not([hidden]) h2`) : null;
    (panelHeading || heading || $("#main")).focus({ preventScroll: true });
  }
  firstRoute = false;
}

// ======================================================================
// Home & history
// ======================================================================
let hero = null;

function stopHero() {
  if (hero) {
    cancelAnimationFrame(hero.raf);
    hero.video.pause();
    hero.video.removeAttribute("src");
    hero.video.load();
  }
  hero = null;
}

function startHero(demo) {
  stopHero();
  const canvas = $("#hero-canvas");
  const track = demo?.track;
  if (!canvas || !track) return;
  // Frame the rider (all frames) inside the hero, cropping the source video around them
  let x0 = 1, y0 = 1, x1 = 0, y1 = 0;
  for (const arr of Object.values(track.joints)) for (const p of arr) if (p) {
    x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]);
  }
  const aspect = track.size[0] / track.size[1];
  const ball = track.joints.ball;
  const video = h("video", { muted: true, loop: true, playsinline: true, preload: "auto", src: demo.media_url });
  video.muted = true;
  hero = { raf: 0, video };
  const still = track.t[0] + (track.t[track.t.length - 1] - track.t[0]) * 0.31;

  const draw = () => {
    if (!hero) return;
    const { ctx, width, height } = fitCanvas(canvas);
    const bh = y1 - y0;
    const s = (height * 0.74) / bh;
    const rect = { w: s * aspect, h: s, x: 0, y: 0 };
    rect.x = width / 2 - (x0 + (x1 - x0) / 2) * rect.w;
    rect.y = height * 0.44 - (y0 + bh / 2) * rect.h;
    ctx.fillStyle = "#14151b";
    ctx.fillRect(0, 0, width, height);
    if (video.readyState >= 2) {
      ctx.globalAlpha = 0.85;
      ctx.drawImage(video, rect.x, rect.y, rect.w, rect.h);
      ctx.globalAlpha = 1;
      // Fade the frame edges into the panel so letterboxing never shows
      for (const [x, w, from] of [[0, width * 0.22, 1], [width * 0.78, width * 0.22, 0]]) {
        const g = ctx.createLinearGradient(x, 0, x + w, 0);
        g.addColorStop(from ? 0 : 1, "rgba(12,13,16,1)");
        g.addColorStop(from ? 1 : 0, "rgba(12,13,16,0)");
        ctx.fillStyle = g;
        ctx.fillRect(x, 0, w, height);
      }
      const gb = ctx.createLinearGradient(0, height * 0.6, 0, height);
      gb.addColorStop(0, "rgba(12,13,16,0)");
      gb.addColorStop(1, "rgba(12,13,16,0.9)");
      ctx.fillStyle = gb;
      ctx.fillRect(0, height * 0.6, width, height * 0.4);
    }
    const t = video.readyState >= 1 ? video.currentTime : still;
    const pose = poseAt(track, t);
    const trail = [];
    for (let k = Math.max(0, pose.index - 18); k <= pose.index; k++) if (ball[k]) trail.push(ball[k]);
    drawPose(ctx, pose, rect, { crank: track.crank, trail, backStatus: backStatus(pose.backIndex, track.back_thresholds) });
    $("#hero-crank").textContent = pose.theta == null ? "–" : `${Math.round(pose.theta)}°`;
    if (pose.theta != null) {
      const a = (pose.theta * Math.PI) / 180;
      $("#hero-arm").setAttribute("x2", (32 + 23 * Math.sin(a)).toFixed(1));
      $("#hero-arm").setAttribute("y2", (32 - 23 * Math.cos(a)).toFixed(1));
    }
    if (!reducedMotion()) hero.raf = requestAnimationFrame(draw);
  };
  if (reducedMotion()) {
    video.addEventListener("loadeddata", () => { video.currentTime = still; }, { once: true });
    video.addEventListener("seeked", draw);
  } else {
    video.addEventListener("loadeddata", () => video.play().catch(() => {}), { once: true });
  }
  hero.raf = requestAnimationFrame(draw);
}

function fitListItem(s, grouped = false) {
  const thumb = h("img", { class: "fit-thumb", src: s.thumb, alt: "", loading: "lazy" });
  thumb.addEventListener("error", () => (thumb.style.visibility = "hidden"), { once: true });
  return h("li", {},
    h("a", { class: "fit-item", href: `#/fit/${s.id}` },
      thumb,
      h("div", { style: "min-width:0" },
        h("div", { class: "fit-item-title" }, grouped ? (app.config.profiles[s.profile]?.short || s.profile_name)
          : `${s.rider_name || s.title || t("Fit")}, ${app.config.profiles[s.profile]?.short || s.profile_name}`),
        h("div", { class: "fit-item-meta" }, h("span", {}, dateFmt(s.created)), h("span", {}, s.mode === "image" ? t("Photo") : t("Video")),
          s.parent ? h("span", {}, t("re-test")) : "")),
      h("span", { class: "score-pill", "aria-label": t("Score {s}", { s: s.score ?? t("not available") }) }, s.score ?? "–")));
}

async function loadSessions() {
  try {
    const { sessions } = await api("/api/sessions");
    return sessions.filter((s) => s.id !== app.pendingDelete);
  } catch {
    return [];
  }
}

function emptyFits() {
  return h("div", { class: "empty" },
    icon("history", "icon icon-xl"),
    h("p", { class: "t-h3", style: "color: var(--color-text)" }, "No fits yet"),
    h("p", {}, "Your analyses are saved here so you can compare them after each adjustment."),
    h("a", { class: "btn btn-primary", href: "#/new" }, icon("plus"), "Start your first fit"));
}

/** Returning riders open on their latest measurement: the knee ring and the score change since the one before. */
async function showLatest(sessions) {
  const last = sessions[0];
  const key = (v) => (v || "").trim().toLowerCase();
  const prev = sessions.slice(1).find((s) => key(s.rider_name) === key(last.rider_name) && s.mode === last.mode && s.profile === last.profile);
  $("#latest-name").textContent = `${last.rider_name || last.title || t("Fit")}, ${app.config.profiles[last.profile]?.short || last.profile_name}`;
  $("#latest-open").href = `#/fit/${last.id}`;
  const diff = last.score != null && prev?.score != null ? last.score - prev.score : null;
  $("#latest-delta").textContent = last.score == null ? dateFmt(last.created)
    : diff == null ? t("Score {s} of 100, {d}.", { s: last.score, d: dateFmt(last.created) })
    : diff === 0 ? t("Score {s} of 100, unchanged since the measurement before.", { s: last.score })
    : t("Score {s} of 100, {n} since the measurement before.", { s: last.score, n: `${diff > 0 ? "+" : "−"}${Math.abs(diff)}` });
  const ring = $("#latest-ring");
  ring.replaceChildren();
  try {
    const d = await api(`/api/sessions/${encodeURIComponent(last.id)}`);
    if (d.stroke) renderStrokeChart(ring, h("div"), h("div"), d.stroke, d.ranges, "knee");
  } catch { /* the ring is optional */ }
}

async function showHome() {
  const sessions = await loadSessions();
  const box = $("#home-recent");
  const returning = sessions.length > 0;
  $("#home-latest").hidden = !returning;
  $(".lab-intro").hidden = returning;
  $(".lab-protocol").hidden = returning;
  box.replaceChildren(returning ? h("ul", { class: "fit-list" }, sessions.slice(0, 6).map(fitListItem)) : emptyFits());
  if (returning) {
    stopHero();
    return showLatest(sessions);
  }
  if (!app.demo && app.config?.demo_available) {
    try { app.demo = await api("/api/sessions/demo"); } catch { /* demo optional */ }
  }
  $("#link-demo").hidden = !app.config?.demo_available;
  startHero(app.demo);
}

/** Fits grouped by rider, then bike, newest group first; each rider links to the history. */
function groupedFits(sessions) {
  const key = (v) => (v || "").trim().replace(/\s+/g, " ").toLowerCase();
  const riders = new Map();
  for (const s of sessions) {
    const r = riders.get(key(s.rider_name)) || { name: s.rider_name || "", bikes: new Map() };
    riders.set(key(s.rider_name), r);
    const b = r.bikes.get(key(s.bike)) || { name: s.bike || "", fits: [] };
    r.bikes.set(key(s.bike), b);
    b.fits.push(s);
  }
  return [...riders.values()].map((r) => {
    const count = [...r.bikes.values()].reduce((n, b) => n + b.fits.length, 0);
    const histHref = `#/history?rider=${encodeURIComponent(r.name)}`;
    return h("section", { class: "rider-group" },
      h("div", { class: "rider-group-head" },
        h("h2", { class: "t-h2" }, r.name || t("Unnamed")),
        h("span", { class: "t-muted" }, t("{n} fits", { n: count })),
        h("a", { class: "rider-group-link", href: histHref }, "History")),
      ...[...r.bikes.values()].map((b) => h("div", { class: "bike-group" },
        r.bikes.size > 1 || b.name ? h("h3", { class: "bike-name" }, b.name || t("No bike name")) : "",
        h("ul", { class: "fit-list" }, b.fits.map((f) => fitListItem(f, true))))));
  });
}

async function showFits() {
  const sessions = await loadSessions();
  const list = $("#fits-list");
  const demoItem = app.config?.demo_available
    ? h("p", { class: "t-small t-muted", style: "margin-top: var(--s-6)" }, "Looking for an example? ", h("a", { href: "#/fit/demo" }, "Open the example report"), ".")
    : null;
  list.replaceChildren(...(sessions.length ? groupedFits(sessions) : [emptyFits()]), demoItem || "");
}

// ======================================================================
// Wizard
// ======================================================================
const STEPS = ["rider", "setup", "video"];

/** Copy intake answers into the wizard state and the stored defaults. */
function applyIntake(ans) {
  const w = app.wizard;
  if (ans.profile) { w.profile = ans.profile; store.set("profile", ans.profile); }
  if (ans.flexibility) w.flexibility = ans.flexibility;
  w.pains = new Set(ans.pains || []);
  if ("height" in ans) store.set("height", ans.height ? String(ans.height) : "");
  if (ans.crank) store.set("crank", String(ans.crank));
  for (const k of ["inseam", "weight", "saddle", "sta"]) if (k in ans) store.set(k, ans[k] ? String(ans[k]) : "");
  if ("name" in ans) store.set("name", ans.name || "");
  if ("bike" in ans) store.set("bike", ans.bike || "");
}

function buildWizard() {
  app.wizard.profile = store.get("profile", app.config.default_profile);
  app.intake = createIntake({ config: app.config, onChange: applyIntake });
  applyIntake(app.intake.answers);
}

function showWizard(step) {
  if (step !== "welcome" && !STEPS.includes(step)) step = "rider";
  $("#stepper").hidden = step === "welcome";
  if (step === "welcome") $("#welcome-logo").replaceChildren(logoAnim({ mode: "draw", size: 156 }));
  // Protocol bar: part 1 (question) and part 2 (measurement: camera, then video) are filled in
  // here; findings, adjustment and follow-up follow once the analysis is done.
  const idx = STEPS.indexOf(step);
  $$("#stepper [data-steps]").forEach((li) => {
    const own = li.dataset.steps.split(" ").map((s) => STEPS.indexOf(s));
    li.dataset.state = own.includes(idx) ? "current" : Math.max(...own) < idx ? "done" : "todo";
    li.dataset.state === "current" ? li.setAttribute("aria-current", "step") : li.removeAttribute("aria-current");
  });
  $("#ws-sub").textContent = step === "setup" ? t("camera") : step === "video" ? t("video") : "";
  $$("[data-panel]").forEach((p) => (p.hidden = p.dataset.panel !== step));
  renderRoundBanner();
  // Replay the staged entrance on each step change (infrequent, so worth the motion)
  const panel = $(`[data-panel="${step}"]`);
  panel.querySelector("h2")?.setAttribute("tabindex", "-1");
  if (step === "rider") app.intake.start();
  panel.classList.remove("enter");
  void panel.offsetWidth;
  panel.classList.add("enter");
}

function goStep(step) {
  const cur = parseHash().params.get("step") || (store.get("onboarded") ? "rider" : "welcome");
  if (cur === "rider" && step !== "rider" && step !== "welcome") applyIntake(app.intake.finalize());
  location.hash = `#/new?step=${step}`;
}

function setVideoError(msg) {
  const el = $("#video-error");
  el.hidden = !msg;
  el.replaceChildren(...(msg ? [icon("triangle-alert", "icon icon-sm"), msg] : []));
}

function setFile(file, sample = null) {
  const w = app.wizard;
  w.file = file;
  w.sample = sample;
  setVideoError("");
  $("#file-empty").hidden = !!(file || sample);
  $("#file-chosen").hidden = !(file || sample);
  if (!file && !sample) return;

  const isImage = file ? file.type.startsWith("image/") : /\.(jpe?g|png|webp)$/i.test(sample);
  const src = file ? URL.createObjectURL(file) : `/api/samples/${sample}`;
  const name = file ? file.name : "Sample ride (road bike on a trainer)";
  $("#file-name").textContent = name;
  const checks = $("#file-checks");
  checks.replaceChildren();
  const addCheck = (ok, text) => checks.append(h("li", { class: ok ? "ok" : "warn" }, icon(ok ? "circle-check" : "triangle-alert"), text));
  const media = isImage ? h("img", { src, alt: t("Preview of {n}", { n: name }) }) : h("video", { src, muted: true, playsinline: true, controls: true, preload: "metadata" });
  $("#file-media").replaceChildren(media);
  const size = file ? `${fix(file.size / 1e6)} MB` : "";

  if (isImage) {
    media.addEventListener("load", () => {
      $("#file-meta").textContent = [`${media.naturalWidth} × ${media.naturalHeight}`, size].filter(Boolean).join(" · ");
      addCheck(media.naturalWidth >= media.naturalHeight, media.naturalWidth >= media.naturalHeight ? "Landscape photo" : "Portrait photo. Landscape frames the bike better");
      addCheck(false, "A photo gives a static check only. Use a video for the full pedal-stroke analysis.");
    }, { once: true });
  } else {
    media.addEventListener("loadedmetadata", () => {
      const d = media.duration;
      $("#file-meta").textContent = [isFinite(d) ? `${fix(d)} s` : null, media.videoWidth ? `${media.videoWidth} × ${media.videoHeight}` : null, size].filter(Boolean).join(" · ");
      if (isFinite(d)) addCheck(d >= 8, d >= 8 ? "Long enough for 10+ pedal strokes" : "Short clip. 20–30 s gives tighter results");
      if (isFinite(d) && d > 60) addCheck(false, "Only the first 45 seconds are analysed");
      if (media.videoWidth) addCheck(media.videoWidth >= media.videoHeight, media.videoWidth >= media.videoHeight ? "Landscape orientation" : "Portrait video. The bike may be cut off. Landscape works best");
    }, { once: true });
    media.addEventListener("error", () => {
      $("#file-meta").textContent = size;
      addCheck(true, "This browser can't preview the file, but the studio can still analyse it");
    }, { once: true });
  }
}

async function submitFit(e) {
  e.preventDefault();
  const w = app.wizard;
  if (!w.file && !w.sample) {
    setVideoError("Choose a video, record one, or use the sample ride to continue.");
    $("#dropzone").focus();
    return;
  }
  const form = new FormData();
  if (w.file) {
    form.append("file", w.file);
    // Modification time of the file: the training-data import uses it to find the clip in a FIT file
    if (w.file.lastModified) form.append("media_mtime", String(w.file.lastModified));
  } else form.append("sample_id", w.sample);
  form.append("profile", w.profile);
  form.append("flexibility", w.flexibility);
  form.append("pains", [...w.pains].join(","));
  form.append("crank_mm", store.get("crank", "172.5"));
  form.append("backend", store.get("engine", "auto"));
  const height = store.get("height", "");
  if (height) form.append("rider_height", height);
  form.append("rider_name", store.get("name", ""));
  form.append("bike_name", store.get("bike", ""));
  form.append("view", $("#view-choices input:checked")?.value || "side");
  form.append("analysis", $("#analysis-choices input:checked")?.value || "standard");
  form.append("lang", getLang());
  for (const [k, field] of [["inseam", "inseam_cm"], ["weight", "weight_kg"], ["saddle", "saddle_height_mm"], ["sta", "seat_tube_deg"]]) {
    const v = store.get(k, "");
    if (v) form.append(field, v);
  }
  const round = currentRound();
  if (round) {
    form.append("parent_id", round.parent);
    form.append("adjustment", round.adjustment || "");
  }

  const btn = $("#btn-analyze");
  btn.disabled = true;
  location.hash = "#/analyzing/upload";
  try {
    const { job_id } = await upload("/api/jobs", form, (f) => setProgress(f * 0.05, t("Uploading · {p}%", { p: Math.round(f * 100) }), "upload"));
    location.replace(`#/analyzing/${job_id}`);
    setFile(null);
    app.sentRound = round && { job: job_id, round };
    clearRound();
  } catch (err) {
    showJobError(err.message);
  } finally {
    btn.disabled = false;
  }
}

function initWizard() {
  $$("[data-next]").forEach((b) => b.addEventListener("click", () => {
    if (b.hasAttribute("data-onboarded")) store.set("onboarded", "1");
    goStep(b.dataset.next);
  }));
  $("#fit-form").addEventListener("submit", submitFit);
  $("#btn-intake-continue").addEventListener("click", () => goStep("setup"));
  $("#btn-rider-reset").addEventListener("click", () => app.intake.restart());
  const input = $("#in-file");
  input.addEventListener("change", () => input.files[0] && setFile(input.files[0]));
  const dz = $("#dropzone");
  dz.tabIndex = 0;
  dz.addEventListener("keydown", (e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), input.click()));
  ["dragenter", "dragover"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.add("is-over"); }));
  ["dragleave", "drop"].forEach((t) => dz.addEventListener(t, () => dz.classList.remove("is-over")));
  dz.addEventListener("drop", (e) => {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (!f) return;
    if (!/^(video|image)\//.test(f.type) && !/\.(mp4|mov|m4v|webm|avi|mkv|jpe?g|png|webp)$/i.test(f.name)) {
      setVideoError("That file isn't a video or photo. Use MP4, MOV, WebM, JPG or PNG.");
      return;
    }
    setFile(f);
  });
  $("#btn-change-file").addEventListener("click", () => { setFile(null); input.value = ""; input.click(); });
  $("#btn-use-sample").addEventListener("click", () => setFile(null, "videos/testvideo2.mp4"));
  $("#btn-live").addEventListener("click", () => openLive((file) => { setFile(file); toast("Recording ready. Check it, then analyse.", { tone: "success" }); }));
}

// ======================================================================
// Job progress
// ======================================================================
const STAGES = ["upload", "detect", "track", "model", "report"];
let pollTimer = null;

/** Server progress messages are English templates with a value after " · "; translate the part before it. */
function progressText(msg) {
  if (!msg) return "";
  const [head, ...rest] = msg.split(" · ");
  const loading = head.match(/^Loading (.+)$/);
  const base = loading ? t("Loading {m}", { m: loading[1] }) : t(head);
  const tail = rest.map((r) => (getLang() === "de" ? r.replace(/(\d)\.(\d)/g, "$1,$2") : r));
  return [base, ...tail].join(" · ");
}

const runLog = { start: 0, last: null };
function logStep(msg) {
  if (!msg) return;
  const head = msg.split(" · ")[0];
  const sec = Math.max(0, (performance.now() - runLog.start) / 1000);
  const stamp = `${String(Math.floor(sec / 60)).padStart(2, "0")}:${String(Math.floor(sec % 60)).padStart(2, "0")}`;
  const list = $("#run-log");
  if (runLog.last === head && list.lastElementChild) {
    list.lastElementChild.querySelector(".run-log-text").textContent = progressText(msg);
    return;
  }
  runLog.last = head;
  list.append(h("li", {}, h("span", { class: "run-log-time" }, stamp), h("span", { class: "run-log-text", "data-no-i18n": "" }, progressText(msg))));
}

/**
 * Progress as one segment per analysis stage. Segment widths follow the share of the progress
 * fraction the server gives each stage (tracking is about three quarters of the run), so the bar
 * shows honestly how much is left. Done stages are full, the running one fills live.
 */
const STAGE_SPAN = { upload: [0, 0.02], detect: [0.02, 0.05], track: [0.05, 0.8], model: [0.8, 0.92], report: [0.92, 1] };

function setProgress(frac, msg, stage) {
  const f = Math.max(0, Math.min(1, frac));
  const p = Math.round(f * 100);
  $("#progress-bar").setAttribute("aria-valuenow", String(p));
  $("#progress-pct").textContent = `${p}%`;
  const label = $(`#progress-bar [data-stage="${stage}"] .seg-label`)?.textContent;
  if (label) $("#progress-bar").setAttribute("aria-valuetext", `${p}%, ${label}`);
  if (msg) {
    $("#progress-msg").textContent = progressText(msg);
    logStep(msg);
  }
  const si = STAGES.indexOf(stage);
  $$("#progress-bar li").forEach((li, i) => {
    const [a, b] = STAGE_SPAN[li.dataset.stage];
    li.style.flexGrow = String(Math.round((b - a) * 100));
    const fill = i < si ? 1 : i > si ? 0 : stage === "report" && f >= 1 ? 1 : Math.max(0.04, Math.min(1, (f - a) / (b - a)));
    li.querySelector(".seg-fill").style.width = `${fill * 100}%`;
    li.dataset.state = i < si ? "done" : i === si ? "active" : "todo";
  });
}

function showJobError(msg) {
  clearTimeout(pollTimer);
  $("#progress-bar").classList.add("is-stopped");
  $("#progress-error").hidden = false;
  $("#progress-error-msg").textContent = msg;
  $("#progress-title").textContent = "Measurement stopped";
  logStep(t("Stopped: {m}", { m: msg }));
  $("#progress-error").querySelector("a").focus();
}

function watchJob(id) {
  clearTimeout(pollTimer);
  $("#progress-bar").classList.remove("is-stopped");
  $("#progress-error").hidden = true;
  $("#progress-title").textContent = "Measurement running";
  if (!id || id === "upload") {
    runLog.start = performance.now();
    runLog.last = null;
    $("#run-log").replaceChildren();
    setProgress(0, "Uploading", "upload");
    return;
  }
  const tick = async () => {
    if (parseHash().id !== id) return;
    try {
      const job = await api(`/api/jobs/${id}`);
      if (job.status === "error") {
        if (app.sentRound?.job === id) saveRound(app.sentRound.round);
        return showJobError(job.error);
      }
      setProgress(job.progress, job.message, job.stage === "done" ? "report" : job.stage);
      if (job.status === "done") {
        toast("Your finding report is ready.", { tone: "success" });
        location.replace(`#/fit/${job.session_id}`);
        return;
      }
    } catch (err) {
      return showJobError(err.message.includes("not found") ? "This analysis is no longer running. Start a new fit." : err.message);
    }
    pollTimer = setTimeout(tick, 400);
  };
  tick();
}

// ======================================================================
// Fit report
// ======================================================================
async function showFit(id) {
  let data;
  const page = $('[data-view="fit"] .page');
  page.classList.add("fit-loading");
  $("#fit-title").textContent = "Loading the finding report…";
  const msg = $("#stage-message");
  msg.hidden = false;
  msg.replaceChildren(loaderBlock("Loading the finding report"));
  try {
    data = await api(`/api/sessions/${encodeURIComponent(id)}`);
  } catch (err) {
    page.classList.remove("fit-loading");
    msg.replaceChildren(h("p", {}, "This fit couldn't be loaded."));
    $("#fit-title").textContent = "Finding report not found";
    $("#fit-meta").replaceChildren(h("span", {}, err.message), h("a", { href: "#/fits" }, "Back to my fits"));
    return;
  }
  app.fit = data;
  document.title = `${data.rider?.name || t("Fit report")} · ${data.profile_name} · BikeFit`;
  renderFitHeader(data);
  renderSide(data);
  renderSnapshots(data);
  setupPlayer(data);
  renderChart();
  page.classList.remove("fit-loading");
}

function renderFitHeader(d) {
  $("#fit-title").textContent = d.rider?.name ? t("Finding report for {n}", { n: d.rider.name }) : d.id === "demo" ? "Example finding report" : "Finding report";
  const q = d.quality?.grade;
  const qBadge = q ? h("span", { class: `badge ${q === "good" ? "badge-ok" : q === "fair" ? "badge-watch" : "badge-fix"}` },
    icon(q === "good" ? "circle-check" : "triangle-alert"), t({ good: "Good capture", fair: "Fair capture", poor: "Poor capture" }[q] || q)) : null;
  $("#fit-meta").replaceChildren(
    h("span", {}, dateFmt(d.created)),
    h("span", {}, d.mode === "image" ? "Photo" : t("{n} s video", { n: num0(d.quality?.duration_s) })),
    d.rider?.bike ? h("span", {}, d.rider.bike) : "",
    qBadge || "",
    d.id !== "demo" && d.mode !== "frontal" ? h("a", { href: `#/history?rider=${encodeURIComponent(d.rider?.name || "")}${d.rider?.bike ? `&bike=${encodeURIComponent(d.rider.bike)}` : ""}` }, "History") : "");
  const sel = $("#fit-profile");
  sel.replaceChildren(...Object.entries(app.config.profiles).map(([k, p]) => h("option", { value: k, selected: k === d.profile }, p.short)));
  $("#btn-pdf").href = withLang(`/api/sessions/${d.id}/report.pdf`);
  $("#btn-video").href = `/api/sessions/${d.id}/analysis.mp4`;
  $("#btn-video").hidden = !d.posture?.available;
  $("#btn-card").href = withLang(`/api/sessions/${d.id}/card.png`);
  $("#btn-card").hidden = !d.stroke?.curves?.knee;
  $("#btn-delete").hidden = d.id === "demo";
}

function scoreVerdict(score) {
  if (score == null) return ["Not enough data", "We couldn't score this position."];
  if (score >= 85) return ["Dialled in", "Your position sits inside the targets for this style."];
  if (score >= 70) return ["Close", "A couple of small changes will get you there."];
  if (score >= 50) return ["Worth adjusting", "Work through the plan below, one change at a time."];
  return ["Needs work", "Start with the first adjustment and re-test after each change."];
}

function renderFrontal(d) {
  const f = d.frontal;
  const row = (label, value, over) => h("div", { class: "readout" }, h("div", { class: "readout-label" }, label),
    h("div", { class: "readout-value", style: over ? "color: var(--color-fix, #c0392b)" : "" }, value));
  $("#score-card").replaceChildren(h("span", { class: "score-words" },
    h("strong", {}, d.view === "rear" ? t("Rear view (beta)") : t("Front view (beta)")),
    h("span", {}, "Hints only, no fit score. Not yet checked against real front or rear clips.")));
  const recs = d.recommendations || [];
  $("#plan").replaceChildren(recs.length
    ? h("ol", { class: "plan" }, recs.map((r, i) => h("li", { class: "plan-item", dataset: { priority: r.priority } },
        h("span", { class: "plan-num", "aria-hidden": "true" }, i + 1),
        h("div", {}, h("p", { class: "plan-title" }, r.title), h("p", { class: "plan-detail" }, r.detail)))))
    : h("div", { class: "plan-ok" }, icon("circle-check"), h("div", {}, h("p", { class: "t-h3" }, "No flags"))));
  $$("#simulator, #next-step, #calc-card, #before-after").forEach((el) => (el.hidden = true));
  $("#metrics").replaceChildren();
  $("#biomech").replaceChildren(
    ...["left", "right"].map((s) => row(t(s === "left" ? "Left knee, largest drift" : "Right knee, largest drift"),
      deg(Math.max(f.knee[s].medial_peak, f.knee[s].lateral_peak), 0), Math.max(f.knee[s].medial_peak, f.knee[s].lateral_peak) > f.thresholds.knee)),
    row("Pelvic rock", deg(f.pelvis_rock, 0), f.pelvis_rock > f.thresholds.pelvis),
    row("Left/right difference", deg(f.symmetry, 0), f.symmetry > f.thresholds.symmetry));
  const items = (d.warnings || []).map((w) => h("li", { class: "warn" }, icon("triangle-alert"), w));
  $("#quality").replaceChildren(...items);
  $("#quality-badge").replaceChildren();
  renderProtocol(d, app.config);
}

function renderSide(d) {
  renderTraining(d, () => showFit(d.id));
  if (d.mode === "frontal") return renderFrontal(d);
  // Score: secondary to the findings; the words come from the finding report's verdict
  const sm = d.befund?.summary;
  $("#score-card").replaceChildren(
    h("span", { class: "score-num" }, d.score ?? "–", h("small", {}, "/100")),
    h("span", { class: "score-words" }, h("strong", {}, sm ? sm.text : scoreVerdict(d.score)[0]),
      sm ? h("span", {}, t("{a} clearly in range, {u} at a limit, {o} outside", { a: sm.sure_in, u: sm.uncertain, o: sm.sure_out })) : ""));

  // Plan
  const recs = d.recommendations || [];
  $("#plan").replaceChildren(recs.length
    ? h("ol", { class: "plan" }, recs.map((r, i) => h("li", { class: "plan-item", dataset: { priority: r.priority } },
        h("span", { class: "plan-num", "aria-hidden": "true" }, i + 1),
        h("div", {}, h("p", { class: "plan-title" }, r.title), h("p", { class: "plan-detail" }, r.detail)))))
    : h("div", { class: "plan-ok" }, icon("circle-check"),
        h("div", {}, h("p", { class: "t-h3" }, "No changes needed"), h("p", { class: "t-small t-secondary" }, t("Every measured angle sits inside the {p} targets. If you're comfortable, leave it.", { p: d.profile_name })))));
  if (d.range_notes?.length) {
    $("#plan").append(h("p", { class: "t-caption", style: "margin-top: var(--s-3)" }, t("Targets personalised: ") + d.range_notes.join(" ")));
  }
  renderSimulator(d, $("#simulator"), (curve) => { app.ghost = { id: d.id, curve }; app.chart?.setGhost(curve); });
  renderCalc(d, $("#calc-card"), (rider) => rescore(d.profile, rider));
  renderNextStep(d);
  renderBeforeAfter(d);

  renderProtocol(d, app.config);

  // Pedalling
  const b = d.biomech || {};
  const kv = (label, value) => h("div", { class: "readout" }, h("div", { class: "readout-label" }, label), h("div", { class: "readout-value" }, value));
  $("#biomech").replaceChildren(
    kv("Cadence", b.cadence_rpm ? t("{n} rpm", { n: num0(b.cadence_rpm) }) : "–"),
    kv("Strokes modelled", num0(b.cycles_detected)),
    kv("Ankle range", deg(b.ankle_range, 0)),
    kv("Ankle at bottom", d.calc?.ankle?.bdc != null ? `${d.calc.ankle.bdc > 0 ? "+" : ""}${Math.round(d.calc.ankle.bdc)}°` : "–"),
    kv("Hip rock", mm(b.hip_rock_mm)),
    kv("Hip sway (fore-aft)", mm(b.hip_sway_mm)),
    kv("Knee vs pedal at 3 o'clock", mm(b.kops_mm, true)),
    kv("Knee at bottom (180°)", deg(b.knee_at_bdc)));
  if (d.mode === "video") {
    $("#biomech").append(h("p", { class: "t-caption", style: "grid-column: 1 / -1" },
      b.scale_source ? t("Millimetres scaled from {s}.", { s: b.scale_label || b.scale_source }) : "Add your height when starting a fit to see millimetre values."));
  }

  // Quality
  const q = d.quality || {};
  const qItems = [];
  if (q.detection_rate != null) qItems.push([q.detection_rate >= 0.8, t("Rider found in {p} of {n} frames", { p: pct(q.detection_rate), n: num0(q.frames_analysed) })]);
  if (q.knee_model_sd != null) qItems.push([q.knee_model_sd <= 3.5, t("Frame scatter around the stroke model: ±{n}°", { n: fix(q.knee_model_sd) })]);
  if (q.swaps_fixed) qItems.push([true, t("{n} left/right leg swaps corrected", { n: q.swaps_fixed })]);
  if (q.side_overlap != null) qItems.push([q.side_overlap <= 0.35, q.side_overlap <= 0.35 ? "Camera is side-on" : "Camera is angled: both shoulders are visible"]);
  (d.warnings || []).forEach((w) => qItems.push([false, w]));
  $("#quality").replaceChildren(...qItems.map(([ok, text]) => h("li", { class: ok ? "ok" : "warn" }, icon(ok ? "circle-check" : "triangle-alert"), text)));
  const g = q.grade;
  $("#quality-badge").replaceChildren(g ? h("span", { class: `badge ${g === "good" ? "badge-ok" : g === "fair" ? "badge-watch" : "badge-fix"}` }, `${g[0].toUpperCase()}${g.slice(1)}`) : "");
}

function renderSnapshots(d) {
  const snaps = Object.values(d.snapshots || {});
  const card = $("#snapshots").closest(".part");
  card.hidden = !snaps.length;
  $("#snapshots").replaceChildren(...snaps.map((s) => h("figure", { class: "snap" },
    h("img", { src: s.url, alt: `${s.title}, annotated with joint angles`, loading: "lazy" }),
    h("figcaption", {}, h("span", {}, s.title)))));
}

function currentJoint() {
  return $("#chart-joint input:checked")?.value || "knee";
}

function renderChart() {
  const d = app.fit;
  const card = $("#chart-card");
  app.posture = d ? renderPosture($("#posture-card"), d, (t) => app.player?.seekTo(t)) : null;
  card.hidden = !d?.stroke;
  if (!d?.stroke) return;
  const joint = currentJoint();
  $("#chart-title").textContent = chartTitle(joint);
  app.chart = renderStrokeChart($("#chart"), $("#chart-table"), $("#chart-key"), d.stroke, d.ranges, joint,
    app.ghost?.id === d.id ? app.ghost.curve : null);
  app.player?.redraw();
}

// ---------------------------------------------------------------- player
function setupPlayer(d) {
  app.player?.destroy();
  const video = $("#stage-video");
  const img = $("#stage-img");
  const canvas = $("#stage-canvas");
  const msg = $("#stage-message");
  const track = d.track;
  const layers = { skeleton: true, angles: true, crank: true, back: true };
  $$("#layer-toggles button").forEach((b) => (layers[b.dataset.layer] = b.getAttribute("aria-pressed") === "true"));
  msg.hidden = true;
  img.hidden = true;
  video.hidden = false;
  $("#transport").hidden = false;
  $("#layer-toggles").hidden = false;

  if (d.mode === "image" || !track) {
    // Photo: show the annotated still
    video.removeAttribute("src");
    video.hidden = true;
    img.hidden = false;
    img.src = Object.values(d.snapshots || {})[0]?.url || "";
    img.alt = "Your position, annotated with joint angles";
    $("#transport").hidden = true;
    $("#layer-toggles").hidden = true;
    $("#hud-chips").replaceChildren();
    const { ctx, width, height } = fitCanvas(canvas);
    ctx.clearRect(0, 0, width, height);
    app.player = { destroy() {}, redraw() {} };
    return;
  }

  let frameMode = false;   // server-decoded frames when the browser can't play the codec
  let fmTime = 0, fmTimer = null, raf = 0, vfc = 0;
  const duration = () => (frameMode ? track.t[track.t.length - 1] : video.duration || track.t[track.t.length - 1]);
  const now = () => (frameMode ? fmTime : video.currentTime);
  const scrub = $("#scrub");

  // Leg-extension events for scrubber ticks and the B shortcut
  const target = d.stroke?.events?.knee_ext_at;
  const bdcTimes = [];
  if (track.theta && target != null) {
    for (let i = 1; i < track.theta.length; i++) {
      const a = track.theta[i - 1], b = track.theta[i];
      if (a == null || b == null) continue;
      const da = (a - target + 360) % 360, db = (b - target + 360) % 360;
      if (da > 270 && db < 90) bdcTimes.push(track.t[i]);
    }
  }
  const marks = $("#scrub-marks");
  const total = track.t[track.t.length - 1] || 1;
  marks.replaceChildren(...bdcTimes.map((t) => h("i", { style: `left:${(t / total) * 100}%` })));

  function draw() {
    const t = now();
    const { ctx, width, height } = fitCanvas(canvas);
    ctx.clearRect(0, 0, width, height);
    const rect = containRect(track.size[0], track.size[1], width, height);
    const pose = poseAt(track, t);
    const bs = backStatus(pose.backIndex, track.back_thresholds);
    drawPose(ctx, pose, rect, { layers, crank: track.crank, backStatus: bs });
    app.chart?.setCursor(pose.theta);
    app.posture?.(t);
    const chip = (k, v, cls = "") => h("span", { class: `hud-chip ${cls}` }, h("span", { class: "k" }, k), v);
    const stroke = d.posture?.strokes?.find((s) => t >= s.t0 && t <= s.t1 + 0.02);
    $("#hud-chips").replaceChildren(chip("Knee", deg(pose.angles.knee, 0)), chip("Hip", deg(pose.angles.hip, 0)),
      pose.theta != null ? chip("Crank", `${Math.round(pose.theta)}°`) : "",
      stroke ? chip("Stroke", stroke.n) : "",
      bs ? chip("Back shape", `${fix(pose.backIndex)} %`, `hud-${bs}`) : "");
    const dur = duration();
    scrub.value = String(Math.round((t / dur) * 1000));
    $("#scrub-fill").style.width = `${(t / dur) * 100}%`;
    $("#time-label").textContent = `${clock(t)} / ${clock(dur)}`;
  }

  function setPlaying(on) {
    $("#btn-play").setAttribute("aria-label", on ? "Pause" : "Play");
    $(".i-play").dataset.show = String(!on);
    $(".i-pause").dataset.show = String(on);
  }

  function pumpVideo() {
    draw();
    if (!video.paused) {
      vfc = video.requestVideoFrameCallback ? video.requestVideoFrameCallback(pumpVideo) : (raf = requestAnimationFrame(pumpVideo));
    }
  }

  function seek(t) {
    t = Math.max(0, Math.min(duration(), t));
    if (frameMode) {
      fmTime = t;
      img.src = `/api/sessions/${d.id}/frame?t=${t.toFixed(3)}&w=1280`;
    } else {
      video.currentTime = t;
    }
    draw();
  }

  function play() {
    if (frameMode) {
      if (fmTimer) return;
      setPlaying(true);
      const rate = Number($('input[name="speed"]:checked').value);
      fmTimer = setInterval(() => seek(fmTime + 0.1 * rate >= duration() ? 0 : fmTime + 0.1 * rate), 100);
    } else {
      video.play();
    }
  }
  function pause() {
    if (frameMode) {
      clearInterval(fmTimer);
      fmTimer = null;
      setPlaying(false);
    } else {
      video.pause();
    }
  }
  const toggle = () => ((frameMode ? fmTimer : !video.paused) ? pause() : play());

  const onPlay = () => { setPlaying(true); pumpVideo(); };
  const onPause = () => { setPlaying(false); draw(); };
  const onError = () => {
    if (frameMode) return;
    frameMode = true;
    video.hidden = true;
    img.hidden = false;
    img.alt = "";
    img.onload = draw;
    seek(0);
  };
  video.addEventListener("play", onPlay);
  video.addEventListener("pause", onPause);
  video.addEventListener("seeked", draw);
  video.addEventListener("loadeddata", draw);
  video.addEventListener("error", onError);
  video.loop = true;
  video.playbackRate = Number($('input[name="speed"]:checked').value);
  video.src = d.media_url;

  const ro = new ResizeObserver(draw);
  ro.observe(canvas);

  scrub.oninput = () => { pause(); seek((Number(scrub.value) / 1000) * duration()); };
  $("#btn-play").onclick = toggle;
  const step = (dt) => { pause(); seek(now() + dt); };
  $("#btn-prev").onclick = () => step(-1 / 30);
  $("#btn-next").onclick = () => step(1 / 30);
  $$('input[name="speed"]').forEach((r) => (r.onchange = () => {
    video.playbackRate = Number(r.value);
    if (fmTimer) { pause(); play(); }
  }));
  $$("#layer-toggles button").forEach((b) => (b.onclick = () => {
    const on = b.getAttribute("aria-pressed") !== "true";
    b.setAttribute("aria-pressed", String(on));
    layers[b.dataset.layer] = on;
    draw();
  }));
  setPlaying(false);

  app.player = {
    toggle, step,
    seekTo(t) { pause(); seek(t); },
    nextBdc() {
      const t = now();
      const next = bdcTimes.find((x) => x > t + 0.05) ?? bdcTimes[0];
      if (next != null) { pause(); seek(next); }
    },
    redraw: draw,
    destroy() {
      pause();
      cancelAnimationFrame(raf);
      if (vfc && video.cancelVideoFrameCallback) video.cancelVideoFrameCallback(vfc);
      ro.disconnect();
      video.removeEventListener("play", onPlay);
      video.removeEventListener("pause", onPause);
      video.removeEventListener("seeked", draw);
      video.removeEventListener("loadeddata", draw);
      video.removeEventListener("error", onError);
      video.removeAttribute("src");
      video.load();
      app.player = null;
    },
  };
}

// ---------------------------------------------------------------- fit actions
// Rendering takes a few seconds, so fetch with feedback instead of a bare link
async function exportVideo(e) {
  e.preventDefault();
  const btn = e.currentTarget;
  if (btn.getAttribute("aria-busy") === "true") return;
  btn.setAttribute("aria-busy", "true");
  toast("Rendering your analysis video…");
  try {
    const res = await fetch(btn.href);
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || `HTTP ${res.status}`);
    const url = URL.createObjectURL(await res.blob());
    h("a", { href: url, download: `bikefit-analysis-${app.fit.id}.mp4` }).click();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  } catch (err) {
    toast(t("Couldn't export the video: {e}", { e: err.message }), { tone: "error" });
  } finally {
    btn.removeAttribute("aria-busy");
  }
}

async function rescore(profile, rider = null) {
  const d = app.fit;
  const body = { profile, flexibility: d.rider?.flexibility || "average", pains: d.rider?.pains || [], lang: getLang() };
  if (rider) body.rider = rider;
  if (rider) {
    // Called from the details form, which reports success or failure itself
    const next = await api(`/api/sessions/${d.id}/rescore`, { method: "POST", body: JSON.stringify(body) });
    app.fit = { ...d, ...next };
    renderSide(app.fit);
    return;
  }
  try {
    const next = await api(`/api/sessions/${d.id}/rescore`, { method: "POST", body: JSON.stringify(body) });
    app.fit = { ...d, ...next };
    renderSide(app.fit);
    renderChart();
    toast(t("Scored against {p}.", { p: app.config.profiles[profile]?.short || next.profile_name }));
  } catch (err) {
    toast(t("Unable to re-score: {e}", { e: err.message }), { tone: "error" });
  }
}

function deleteFit() {
  const id = app.fit.id;
  app.pendingDelete = id;
  location.hash = "#/fits";
  let undone = false;
  const timer = setTimeout(async () => {
    if (undone) return;
    try {
      await api(`/api/sessions/${id}`, { method: "DELETE" });
    } catch (err) {
      toast(t("Unable to delete the fit: {e}", { e: err.message }), { tone: "error" });
    }
    if (app.pendingDelete === id) app.pendingDelete = null;
  }, 6000);
  toast("Fit deleted.", {
    action: {
      label: "Undo",
      run: () => {
        undone = true;
        clearTimeout(timer);
        app.pendingDelete = null;
        route();
      },
    },
    duration: 3000,
  });
}

async function openCompare() {
  const d = app.fit;
  const sessions = (await loadSessions()).filter((s) => s.id !== d.id);
  if (app.config.demo_available && d.id !== "demo") sessions.push({ id: "demo", title: "Sample fit", profile_name: "", created: null });
  const sel = $("#compare-with");
  if (!sessions.length) {
    toast(t("Save at least two fits to compare them. Make an adjustment, then record again."));
    return;
  }
  const sideName = (s) => (s.side ? ` · ${t(s.side === "left" ? "left side" : "right side")}` : "");
  // Default: the parent of a re-test, otherwise the newest other fit
  sel.replaceChildren(...sessions.map((s) => h("option", { value: s.id, selected: s.id === d.parent?.id },
    s.id === "demo" ? t("Sample fit") : `${dateFmt(s.created)} · ${app.config.profiles[s.profile]?.short || s.profile_name} · ${t("score {s}", { s: s.score ?? "–" })}${sideName(s)}`)));
  const draw = async () => {
    const other = await loadFit(sel.value);
    const note = other.backend && d.backend && other.backend !== d.backend
      ? h("p", { class: "field-error", style: "margin-bottom: var(--s-3)" }, icon("triangle-alert", "icon icon-sm"),
          t("These fits used different pose engines ({a} and {b}), which place joints slightly differently. Compare fits made with the same engine.", { a: other.backend_name, b: d.backend_name }))
      : "";
    const lr = isLeftRight(d, other);
    const lrBox = lr ? h("div", { class: "lr-box" }, h("p", { class: "t-h3" }, t("Left vs right")),
      ...leftRightNotes(app.config, d, other).map((n) => h("p", { class: "t-small" }, n))) : "";
    const sbs = d.mode === "video" && other.mode === "video"
      ? h("button", { class: "btn btn-secondary btn-sm", type: "button", style: "margin-top: var(--s-4)", onclick: () => { $("#dlg-compare").close(); openSideBySide(d, other); } },
          icon("film", "icon icon-sm"), t("Play side by side"))
      : "";
    $("#compare-table").replaceChildren(note, lrBox, compareTable(app.config, d, other), sbs);
  };
  sel.onchange = draw;
  await draw();
  $("#dlg-compare").showModal();
}

// ---------------------------------------------------------------- adjustment round
const ROUND_KEY = "bikefit.round";
function currentRound() {
  try { return JSON.parse(sessionStorage.getItem(ROUND_KEY) || "null"); } catch { return null; }
}
function clearRound() {
  try { sessionStorage.removeItem(ROUND_KEY); } catch { /* ignore */ }
}
function saveRound(round) {
  try { sessionStorage.setItem(ROUND_KEY, JSON.stringify(round)); } catch { /* ignore */ }
}
function startRound(d, rec) {
  saveRound({ parent: d.id, adjustment: rec?.title || "" });
  // Same rider and style as before: straight to the video step. The saddle height is left empty
  // because the adjustment may just have changed it.
  const r = d.rider || {};
  app.intake.load({ name: r.name || "", bike: r.bike || "", profile: d.profile, height: r.height_cm || null, crank: r.crank_mm || 172.5,
    flexibility: r.flexibility || "average", pains: r.pains || [], inseam: r.inseam_cm || null,
    weight: r.weight_kg || null, sta: r.seat_tube_deg || null, saddle: null });
  location.hash = "#/new?step=video";
}
function renderRoundBanner() {
  const box = $("#round-banner");
  if (!box) return;
  const r = currentRound();
  box.hidden = !r;
  if (!r) return;
  box.replaceChildren(icon("rotate-ccw"), h("div", {},
    h("strong", {}, t("Re-test after an adjustment")),
    h("p", { class: "t-small t-secondary" }, r.adjustment ? t("Changed: {a}. Film the same way as last time so the two fits compare cleanly.", { a: r.adjustment })
      : t("Film the same way as last time so the two fits compare cleanly."))),
  h("button", { class: "link-btn", type: "button", onclick: () => { clearRound(); renderRoundBanner(); } }, t("Not a re-test")));
}

function renderNextStep(d) {
  const box = $("#next-step");
  const recs = d.recommendations || [];
  box.hidden = d.id === "demo" || !recs.length || d.mode === "frontal";
  if (box.hidden) return;
  const r = recs[0];
  box.replaceChildren(
    h("p", { class: "t-caption" }, t("Adjustment round · one change at a time")),
    h("p", { class: "t-small" }, t("Make step 1 (“{r}”), ride a few minutes, then film again with the same camera position. BikeFit compares the two fits and tells you whether the change is larger than measurement noise.", { r: r.title })),
    h("button", { class: "btn btn-primary btn-sm", type: "button", onclick: () => startRound(d, r) }, icon("camera", "icon icon-sm"), t("Done: record again")));
}

async function renderBeforeAfter(d) {
  const card = $("#before-after");
  card.hidden = !d.parent?.id;
  if (card.hidden) return;
  const body = $("#before-after-body");
  body.replaceChildren(loaderBlock(t("Loading the earlier fit")));
  let other;
  try {
    other = await loadFit(d.parent.id);
  } catch {
    body.replaceChildren(h("p", { class: "t-small t-muted" }, t("The earlier fit is no longer available.")));
    return;
  }
  if (app.fit?.id !== d.id) return;
  const changes = Object.keys(app.config.metrics).filter((k) => d.metrics?.[k] && other.metrics?.[k]);
  const better = d.score != null && other.score != null ? d.score - other.score : null;
  body.replaceChildren(
    d.parent.adjustment ? h("p", { class: "t-small" }, t("Change made: {a}", { a: d.parent.adjustment })) : "",
    better != null ? h("p", { class: "t-small t-secondary" }, better > 0 ? t("Fit score up by {n}.", { n: better }) : better < 0 ? t("Fit score down by {n}.", { n: -better }) : t("Fit score unchanged.")) : "",
    changes.length ? compareTable(app.config, d, other) : "",
    h("div", { class: "row", style: "margin-top: var(--s-3)" },
      h("a", { class: "btn btn-ghost btn-sm", href: `#/fit/${other.id}` }, t("Open earlier fit")),
      d.mode === "video" && other.mode === "video" ? h("button", { class: "btn btn-secondary btn-sm", type: "button", onclick: () => openSideBySide(d, other) }, icon("film", "icon icon-sm"), t("Play side by side")) : ""));
}

// ======================================================================
// Settings, theme, shortcuts
// ======================================================================
function applyTheme(pref) {
  const dark = pref === "dark" || (pref === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  // Suppress transitions so every colour doesn't animate at once
  const css = document.createElement("style");
  css.textContent = "*,*::before,*::after{transition:none!important}";
  document.head.append(css);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  void getComputedStyle(document.body).opacity;
  requestAnimationFrame(() => css.remove());
  $('meta[name="theme-color"]').content = dark ? "#14151b" : "#f5f7f9";
  $("#btn-theme use").setAttribute("href", dark ? "#i-sun" : "#i-moon");
  $("#btn-theme").setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
  app.player?.redraw();
}

function openSettings() {
  const dlg = $("#dlg-settings");
  const theme = store.get("theme", "system");
  $$('#theme-choices input').forEach((r) => (r.checked = r.value === theme));
  const engine = store.get("engine", "auto");
  const avail = app.config.available_backends || {};
  const engines = [["auto", "Automatic"], ["mediapipe", "MediaPipe"], ["rtmpose", "RTMPose"], ["yolo-pose", "Ultralytics YOLO"]].filter(([k]) => k === "auto" || avail[k]);
  $$('#lang-choices input').forEach((r) => (r.checked = r.value === getLang()));
  $("#engine-choices").replaceChildren(...engines.map(([k, label]) => h("label", {}, h("input", { type: "radio", name: "engine", value: k, checked: k === engine }), h("span", {}, label))));
  const hint = () => {
    const k = $('#engine-choices input:checked')?.value || "auto";
    $("#engine-hint").textContent = k === "auto" ? "MediaPipe Pose Heavy: bundled, fast, and gives depth cues for leg tracking." : app.config.backends[k]?.desc || "";
  };
  $$("#engine-choices input").forEach((r) => r.addEventListener("change", hint));
  hint();
  dlg.showModal();
}

function initSettings() {
  $("#btn-settings").addEventListener("click", openSettings);
  $("#dlg-settings").addEventListener("close", () => {
    if ($("#dlg-settings").returnValue !== "save") return;
    store.set("theme", $('#theme-choices input:checked')?.value || "system");
    store.set("engine", $('#engine-choices input:checked')?.value || "auto");
    applyTheme(store.get("theme", "system"));
    const lang = $('#lang-choices input:checked')?.value;
    if (lang && lang !== getLang()) {
      setLang(lang);
      location.reload();
      return;
    }
    toast("Settings saved.", { tone: "success" });
  });
  $("#btn-theme").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    store.set("theme", next);
    applyTheme(next);
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => store.get("theme", "system") === "system" && applyTheme("system"));
  $("#btn-shortcuts").addEventListener("click", () => $("#dlg-shortcuts").showModal());
}

function initShortcuts() {
  document.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target.closest("input, select, textarea, [contenteditable]") || $("dialog[open]")) return;
    const view = parseHash().view;
    if (e.key === "?") { e.preventDefault(); $("#dlg-shortcuts").showModal(); return; }
    if (e.key === "n" || e.key === "N") { location.hash = "#/new"; return; }
    if (view !== "fit" || !app.player) return;
    if (e.key === " " && !e.target.closest("button, a")) { e.preventDefault(); app.player.toggle?.(); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); app.player.step?.(e.shiftKey ? -1 : -1 / 30); }
    else if (e.key === "ArrowRight") { e.preventDefault(); app.player.step?.(e.shiftKey ? 1 : 1 / 30); }
    else if (e.key === "b" || e.key === "B") app.player.nextBdc?.();
    else if (e.key === "e" || e.key === "E") $("#btn-pdf").click();
  });
}

// ======================================================================
// Boot
// ======================================================================
function startSplash() {
  const splash = $("#splash");
  if (document.documentElement.classList.contains("no-splash")) return () => splash.remove();
  $("#splash-inner").prepend(logoAnim({ mode: "draw", size: 180 }));
  const started = performance.now();
  return () => {
    // Let the mark finish drawing once, then fade the splash away
    const wait = reducedMotion() ? 0 : Math.max(0, 1150 - (performance.now() - started));
    setTimeout(() => {
      splash.classList.add("is-done");
      try { sessionStorage.setItem("bikefit.splash", "1"); } catch { /* ignore */ }
      setTimeout(() => splash.remove(), 400);
    }, wait);
  };
}

async function boot() {
  initI18n();
  applyTheme(store.get("theme", "system"));
  const endSplash = startSplash();
  try {
    app.config = await api("/api/config");
  } catch (err) {
    endSplash();
    toast(t("Unable to load the studio: {e}", { e: err.message }), { tone: "error" });
    return;
  }
  buildWizard();
  initWizard();
  initLive();
  initProtocolSteps();
  // The fatigue analysis is for side-view videos only
  $("#view-choices")?.addEventListener("change", () => {
    const side = ($("#view-choices input:checked")?.value || "side") === "side";
    $("#analysis-field").hidden = !side;
    if (!side) $('#analysis-choices input[value="standard"]').checked = true;
  });
  initSettings();
  initShortcuts();
  $("#fit-profile").addEventListener("change", (e) => rescore(e.target.value));
  $("#btn-delete").addEventListener("click", deleteFit);
  $("#btn-video").addEventListener("click", exportVideo);
  $("#btn-compare").addEventListener("click", openCompare);
  $$('#chart-joint input').forEach((r) => r.addEventListener("change", renderChart));
  window.addEventListener("hashchange", route);
  endSplash();
  let lastW = 0;
  new ResizeObserver(([e]) => {
    const w = Math.round(e.contentRect.width);
    if (w !== lastW && app.fit && parseHash().view === "fit") { lastW = w; renderChart(); }
  }).observe($("#chart"));
  await route();
}

boot();
