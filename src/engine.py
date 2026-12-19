"""
BikeFit analysis engine.

Pure functions that turn a video or photo into fit metrics, annotated frames and
recommendations. No GUI calls (cv2.imshow etc.) so it can power both the
FastAPI/Streamlit web apps and the command-line scripts.
"""
import os
import sys

import cv2
import numpy as np

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src import core  # noqa: E402
from src import fit_profiles as fp  # noqa: E402
from src import pose_backends as pb  # noqa: E402
from src import kinematics as kin  # noqa: E402
from src import posture  # noqa: E402
from src import frontal  # noqa: E402
from src import fitcalc  # noqa: E402
from src import befund  # noqa: E402
from src import validation  # noqa: E402
from src.i18n import t, tr_item  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

SKELETON = [('shoulder', 'elbow'), ('elbow', 'wrist'), ('shoulder', 'hip'),
            ('hip', 'knee'), ('knee', 'ankle'), ('ear', 'shoulder')]

# Brand palette (BGR), matching the web studio tokens
C_BONE = (247, 245, 244)       # near-white bones
C_JOINT = (255, 180, 157)      # light cobalt joints (#9DB4FF, BGR)
C_FOOT = (255, 180, 157)       # light cobalt foot triangle
C_OK = (167, 218, 81)          # in range
C_WATCH = (83, 185, 252)       # borderline
C_FIX = (139, 142, 249)        # adjust
STATUS_BGR = {'ok': C_OK, 'watch': C_WATCH, 'fix': C_FIX, 'na': (200, 200, 200)}


class AnalysisError(Exception):
    """Raised with a user-friendly message when analysis can't proceed."""


# --------------------------------------------------------------------------- #
# Drawing & Overlay
# --------------------------------------------------------------------------- #
def _pt(v):
    return int(round(v[0])), int(round(v[1]))


def _label(img, text, org, color, scale=0.6):
    """Text with a frosted dark rounded background pill for legibility."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    th = max(1, int(round(scale * 2)))
    (w, h), base = cv2.getTextSize(text, font, scale, th)
    x, y = org
    x = max(2, min(x, img.shape[1] - w - 8))
    y = max(h + 6, min(y, img.shape[0] - 6))
    cv2.rectangle(img, (x - 6, y - h - 6), (x + w + 6, y + base + 3), (16, 13, 12), -1)
    cv2.rectangle(img, (x - 6, y - h - 6), (x + w + 6, y + base + 3), (45, 50, 65), 1, cv2.LINE_AA)
    cv2.putText(img, text, (x, y), font, scale, color, th, cv2.LINE_AA)


def posture_panel(res, lang='en'):
    """Back & posture crank-ring panel (BGR image) for the key frames and PDF, None without a crank track."""
    return posture.render_ring_panel(res['posture'], res.get('track') or {}, lang=lang)


def draw_overlay(img, lm, angles=None, statuses=None, title=None, back=None, kops=None):
    """Draw skeleton, foot polygon, back contour and joint angle labels onto img (in place)."""
    angles = angles or {}
    statuses = statuses or {}
    # Size from the longer side so portrait phone clips get legible labels
    scale = max(0.5, min(1.4, max(img.shape[:2]) / 1100.0))
    thick = max(2, int(3 * scale))

    if back is not None:
        contour, index = back
        col = STATUS_BGR.get(posture.VERDICTS[posture.verdict_for(index) or 'neutral'][0], C_OK)
        pts = np.round(contour[np.isfinite(contour[:, 0])]).astype(np.int32)
        cv2.polylines(img, [pts], False, (16, 13, 12), 2 * thick + 4, cv2.LINE_AA)
        cv2.polylines(img, [pts], False, col, 2 * thick, cv2.LINE_AA)

    if all(k in lm for k in ('ankle', 'heel', 'toe')):
        pts = np.array([_pt(lm['ankle']), _pt(lm['heel']), _pt(lm['toe'])], np.int32)
        overlay = img.copy()
        cv2.fillPoly(overlay, [pts], C_FOOT)
        cv2.addWeighted(overlay, 0.35, img, 0.65, 0, img)
        cv2.polylines(img, [pts], True, C_FOOT, thick, cv2.LINE_AA)

    for a, b in SKELETON:
        if a in lm and b in lm:
            cv2.line(img, _pt(lm[a]), _pt(lm[b]), C_BONE, thick, cv2.LINE_AA)

    for k in ('ear', 'shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle'):
        if k in lm:
            cv2.circle(img, _pt(lm[k]), int(7 * scale), (16, 13, 12), -1, cv2.LINE_AA)
            cv2.circle(img, _pt(lm[k]), int(5 * scale), C_JOINT, -1, cv2.LINE_AA)

    # Angle labels next to joints
    joint_for = {'knee': ('knee', 'knee_ext'), 'hip': ('hip', 'hip_closed'),
                 'elbow': ('elbow', 'elbow'), 'arm_torso': ('shoulder', 'shoulder')}
    for akey, (joint, mkey) in joint_for.items():
        v = angles.get(akey, 0)
        if v and joint in lm:
            col = STATUS_BGR.get(statuses.get(mkey), (255, 255, 255))
            x, y = _pt(lm[joint])
            _label(img, f"{v:.0f}°", (x + int(14 * scale), y - int(10 * scale)), col, 0.55 * scale + 0.1)

    if kops is not None:  # plumb lines from the knee and the pedal axle, with the gap in mm
        (kx, ky), (bx, by), text = kops
        for x, y, col in ((kx, ky, C_JOINT), (bx, by, C_FOOT)):
            cv2.line(img, (int(round(x)), int(round(min(y, by)))), (int(round(x)), int(round(max(y, by) + 40 * scale))),
                     col, max(1, thick - 1), cv2.LINE_AA)
        _label(img, text, (int(min(kx, bx)), int(max(ky, by) + 70 * scale)), (255, 255, 255), 0.5 * scale + 0.1)

    if title:
        _label(img, title, (int(18 * scale), int(40 * scale)), (255, 255, 255), 0.8 * scale)
    return img


def _resize(frame, max_width):
    h, w = frame.shape[:2]
    if max_width and w > max_width:
        s = max_width / float(w)
        frame = cv2.resize(frame, (max_width, int(round(h * s))), interpolation=cv2.INTER_AREA)
    return frame


def _to_jpeg(img, width=640, quality=80):
    small = _resize(img, width)
    ok, buf = cv2.imencode('.jpg', small, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes() if ok else None


# --------------------------------------------------------------------------- #
# Video Analysis
# --------------------------------------------------------------------------- #
OVERLAY_JOINTS = ['ear', 'shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle', 'heel', 'toe', 'ball']


def resolve_backend(backend):
    avail = pb.available()
    if backend == 'auto':
        return 'mediapipe' if avail.get('mediapipe') else 'rtmpose'
    if not avail.get(backend):
        return 'mediapipe'
    return backend


CADENCE_LOW, CADENCE_HIGH = 70, 100
MODEL_VERSION = 2


def _model(res):
    """Rider linkage for what-if and crank maths, cached in the result (it only depends on the track)."""
    cached = res.get('fit_model')
    if cached and cached.get('v') == MODEL_VERSION:
        return cached
    m = fitcalc.build_model(res)
    if m:
        m['v'] = MODEL_VERSION
    res['fit_model'] = m
    return m


def render_warnings(res, lang='en'):
    """Warnings in the requested language: stored items plus checks that also apply to older fits."""
    if res.get('warning_items') is None:  # older fit: keep its original texts, 'warnings' is rewritten on every score
        res['warning_items'] = list(res.get('warnings') or [])
    out = [tr_item(lang, w) for w in res['warning_items']]
    cad = (res.get('biomech') or {}).get('cadence_rpm')
    if res.get('mode') == 'video' and cad and not CADENCE_LOW <= cad <= CADENCE_HIGH:
        out.append(t(lang, "Cadence was {c:.0f} rpm. Film at a steady {lo}–{hi} rpm: very low or very high cadence "
                           "changes hip rocking and upper-body movement, so those readings are less comparable.",
                     c=cad, lo=CADENCE_LOW, hi=CADENCE_HIGH))
    return out


def score_result(res, profile_key, flexibility='average', pains=(), lang='en'):
    """(Re)compute ranges, statuses, score, derived calculations and recommendations for a result in place."""
    res['lang'] = lang
    res['warnings'] = render_warnings(res, lang)
    if res.get('mode') == 'frontal':  # beta hints only: nothing to re-score
        res.update(profile=profile_key, profile_name=fp.localized(lang)['profiles'][profile_key]['name'])
        if res.get('frontal'):
            res['recommendations'] = frontal.recommendations(res['frontal'], lang)
            for f in res['frontal'].get('flags', []):
                if 'value' in f:
                    f.update(frontal.flag_text(f, lang))
        return res
    ranges, notes = fp.personalize(profile_key, flexibility, pains, lang)
    metrics = res['metrics']
    bio = res.get('biomech') or {}
    rider = res.get('rider') or {}
    res['profile'] = profile_key
    res['profile_name'] = fp.localized(lang)['profiles'][profile_key]['name']
    res['rider'] = dict(rider, flexibility=flexibility, pains=list(pains or ()))
    res['ranges'] = {k: list(v) for k, v in ranges.items()}
    res['range_notes'] = notes
    res['statuses'] = {k: fp.status_for(metrics.get(k), ranges[k]) for k in fp.METRICS}
    res['score'] = fp.fit_score(metrics, profile_key, ranges)

    m = _model(res) if res.get('mode') == 'video' else None
    sta = rider.get('seat_tube_deg') or fitcalc.DEFAULT_SEAT_TUBE_DEG
    saddle = None
    if res.get('mode') == 'video' and metrics.get('knee_ext'):
        lo, hi = ranges['knee_ext']
        ke = metrics['knee_ext']
        if not lo <= ke <= hi:
            target = lo + 1.5 if ke < lo else hi - 1.5
            if m:
                saddle = fitcalc.saddle_for_knee_ext(m, target - ke, sta=sta)
            if saddle is None:
                saddle = kin.saddle_change_mm(ke, target, bio.get('thigh_px'), bio.get('shank_px'),
                                              bio.get('mm_per_px'))
    bio['saddle_adj_mm'] = saddle
    src = bio.get('scale_source') or ''
    if src.startswith('crank circle'):
        bio['scale_label'] = t(lang, "the crank circle ({v})", v=src[src.find('(') + 1:-1])
    elif src.startswith('rider height'):
        bio['scale_label'] = t(lang, "your height ({v})", v=src[src.find('(') + 1:-1])
    res['biomech'] = bio

    calc = {'model': bool(m)}
    if m:
        calc['model_fit_rms'] = m.get('calib_rms')
        calc['crank'] = fitcalc.crank_options(res, ranges, m)
        calc['coords'] = fitcalc.fit_coordinates(res, m)
    elif rider.get('inseam_cm'):
        calc['coords'] = fitcalc.inseam_saddle(rider.get('inseam_cm'), rider.get('crank_mm') or 172.5)
    calc['ankle'] = fitcalc.ankle_profile(res)
    if calc['ankle']:
        calc['ankle']['guide'] = fp.localized(lang)['guide']['ankle']
    if rider.get('weight_kg') and metrics.get('torso'):
        calc['aero'] = fitcalc.aero_estimate(rider['weight_kg'], metrics['torso'], seat_tube_deg=sta)
    res['calc'] = calc

    crank = calc.get('crank') or {}
    sug = crank.get('suggest') or {}
    recs = fp.build_recommendations(
        metrics, profile_key,
        {'torso_range': (res.get('extra') or {}).get('torso_range'), 'mode': res.get('mode'),
         'saddle_adj_mm': saddle, 'hip_rock_mm': bio.get('hip_rock_mm'), 'kops_mm': bio.get('kops_mm'),
         'hip_sway_mm': bio.get('hip_sway_mm'), 'pains': pains,
         'plantar_bdc': (calc.get('ankle') or {}).get('bdc'),
         'crank_suggest_mm': crank.get('suggest_mm'),
         'crank_hip_gain': (sug.get('hip_closed') - metrics['hip_closed']) if sug and metrics.get('hip_closed') else None,
         'crank_saddle_mm': sug.get('saddle_mm'),
         'aero': calc.get('aero')},
        ranges=ranges, lang=lang)
    back = posture.back_recommendation(res.get('posture'), metrics, ranges, lang)
    if back:
        recs.append(back)
        recs.sort(key=lambda r: r['priority'])
    res['recommendations'] = recs
    res['posture_check'] = posture.posture_checks(res, lang)
    study = validation.load_for((res.get('rider') or {}).get('name'))
    res['study'] = {'scope': study['scope'], 'metrics': {k: {'sem': m.get('sem'), 'mdc95': m.get('mdc95')}
                                                          for k, m in (study.get('metrics') or {}).items()}} \
        if study else None
    res['befund'] = befund.build(res, study, lang, (CADENCE_LOW, CADENCE_HIGH))
    return res


def analyze_video(path, profile_key=fp.DEFAULT_PROFILE, progress_cb=None,
                  target_fps=30, max_seconds=45, max_width=1280, backend='auto', crank_mm=172.5, rider_height_cm=None,
                  flexibility='average', pains=(), lang='en', rider=None, start_s=0.0):
    """
    Analyse a side-on cycling video (max_seconds from start_s on; times stay relative to the file).

    progress_cb(fraction, message, stage) is called as work proceeds.
    Returns a JSON-friendly result dict (snapshots hold JPEG bytes).
    """
    def report(frac, msg, stage):
        if progress_cb:
            try:
                progress_cb(frac, msg, stage)
            except TypeError:
                progress_cb(frac, msg)

    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise AnalysisError("Unable to open this video. Export it as MP4 (H.264) and try again.")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if src_fps <= 1 or src_fps > 240:
        src_fps = 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    stride = max(1, int(round(src_fps / float(target_fps))))
    first_idx = 0
    if start_s and start_s > 0:
        first_idx = int(start_s * src_fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, first_idx)
        total = max(0, total - first_idx)
    max_src_frames = int(max_seconds * src_fps) if max_seconds else None
    if max_src_frames and total:
        total = min(total, max_src_frames)

    backend = resolve_backend(backend)
    report(0.02, f"Loading {pb.BACKENDS[backend]['name']}", 'detect')
    try:
        detector = pb.make_backend(backend, mode='video')
    except Exception:
        if backend == 'mediapipe':
            raise
        backend = 'mediapipe'
        detector = pb.make_backend(backend, mode='video')

    raw_frames, times, src_indices, back_profiles = [], [], [], []
    side_votes = {'left': 0, 'right': 0}
    processed = detected = 0
    frame_size = None

    src_idx = -1
    last_t = -1.0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        src_idx += 1
        if max_src_frames and src_idx >= max_src_frames:
            break
        if src_idx % stride:
            continue
        pos_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
        t = pos_ms / 1000.0 if pos_ms and pos_ms > 0 else (first_idx + src_idx) / src_fps
        if t <= last_t:  # variable-frame-rate files can report stale timestamps
            t = last_t + stride / src_fps
        last_t = t

        frame = _resize(frame, max_width)
        frame_size = frame.shape[1], frame.shape[0]
        processed += 1
        raw = detector.process(frame, ts_ms=int(t * 1000))
        prof = None
        if raw:
            detected += 1
            f_side = core.detect_side({k: v[:2] for k, v in raw.items()})
            side_votes[f_side] += 1
            prof = _back_profile(getattr(detector, 'last_mask', None), raw, f_side)
        back_profiles.append(prof)
        raw_frames.append(raw or {})
        times.append(t)
        src_indices.append(src_idx)

        if processed % 6 == 0:
            frac = (src_idx / total) if total else 0.5  # src_idx counts from the window start
            report(0.05 + 0.75 * min(frac, 1.0), f"Tracking rider · {t:.1f} s", 'track')

    cap.release()
    detector.close()

    duration = times[-1] - times[0] if len(times) > 1 else 0.0
    if processed == 0:
        raise AnalysisError("The video is empty or unreadable. Export it as MP4 (H.264) and try again.")
    if detected == 0:
        raise AnalysisError(
            "No rider found. Film from the side with the whole bike and rider in frame, "
            "in good light, then upload again.")

    facing = 'left' if side_votes['left'] >= side_votes['right'] else 'right'
    report(0.82, "Fixing left/right leg swaps", 'model')
    kin_res = kin.analyze(raw_frames, times, facing, crank_mm=crank_mm, rider_height_cm=rider_height_cm)
    report(0.9, "Modelling pedal strokes", 'model')

    ang = kin_res['angles']
    tracks = kin_res['tracks']
    knee = ang['knee']
    if np.isfinite(knee).sum() < 10:
        raise AnalysisError("The leg wasn't visible clearly enough to measure. Film from the side "
                            "with hip, knee and ankle in view, then upload again.")

    metrics = {k: kin_res['metrics'].get(k) for k in fp.METRICS}
    if kin_res['method'] != 'harmonic':
        # Robust percentile fallback when no stable crank phase was found
        def pct(a, q):
            a = a[np.isfinite(a)]
            return float(np.percentile(a, q)) if len(a) else None
        metrics = {'knee_ext': pct(knee, 97), 'knee_flex': pct(knee, 3), 'hip_closed': pct(ang['hip'], 3),
                   'torso': pct(ang['torso'], 50), 'shoulder': pct(ang['shoulder'], 50),
                   'elbow': pct(ang['elbow'], 50)}
    metrics = {k: (float(v) if v is not None and np.isfinite(v) else 0.0) for k, v in metrics.items()}

    torso = ang['torso'][np.isfinite(ang['torso'])]
    torso_range = float(np.percentile(torso, 95) - np.percentile(torso, 5)) if len(torso) > 5 else None
    knee_range = (metrics['knee_ext'] - metrics['knee_flex']) if metrics['knee_flex'] else None

    der = kin_res['derived']
    det_rate = detected / float(processed)
    warnings = []
    if det_rate < 0.6:
        warnings.append(["The rider was found in only {p:.0%} of frames. Brighter, even light "
                         "and a plain background will make results steadier.", {'p': det_rate}])
    if duration < 8:
        warnings.append("The clip is shorter than 8 s. Record 20–30 s of steady pedalling for tighter results.")
    if knee_range is not None and knee_range < 35:
        warnings.append("The knee barely changed angle. Pedal continuously while recording.")
    side_ratio = _shoulder_overlap(raw_frames)
    knee_sd = (kin_res.get('fit_quality') or {}).get('knee', {}).get('resid_sd')
    if knee_sd is not None and knee_sd > 5:
        warnings.append(["Tracking is noisy (knee scatter ±{sd:.0f}° around the model). Results are "
                         "approximate: film side-on, steady, in good light, with the rider seated and pedalling.",
                         {'sd': knee_sd}])
    if side_ratio is not None and side_ratio > 0.35:
        warnings.append("The camera doesn't look fully side-on (both shoulders are visible). "
                        "Place it square to the bike, at 90°.")
    if kin_res['method'] != 'harmonic':
        warnings.append("The pedal stroke couldn't be modelled, so angles use whole-clip percentiles. "
                        "Make sure the near foot and pedal are visible through the full stroke.")
    if not der.get('mm_per_px'):
        warnings.append("No millimetre scale: the crank circle wasn't clear and no rider height was given, "
                        "so adjustments are shown in degrees only.")

    # Key frames (from the phase model when available)
    theta = kin_res.get('theta')
    ev = kin_res.get('events') or {}
    key_targets = []
    if theta is not None and ev:
        key_targets = [('bdc', ev['knee_ext_at'], "Leg extension (bottom of stroke)"),
                       ('tdc', ev['knee_flex_at'], "Knee bend (top of stroke)"),
                       ('front', 90.0, "3 o'clock (power phase)")]
    snap_frames = {}
    for name, target, title in key_targets:
        diff = np.abs(((theta - target + 180) % 360) - 180)
        diff[~np.isfinite(knee)] = np.inf
        if np.isfinite(diff).any():
            snap_frames[name] = (int(np.nanargmin(diff)), title)
    if not snap_frames:
        snap_frames = {'bdc': (int(np.nanargmax(knee)), "Leg extension (bottom of stroke)"),
                       'tdc': (int(np.nanargmin(knee)), "Knee bend (top of stroke)")}

    report(0.94, "Rendering key frames", 'report')
    ranges0, _ = fp.personalize(profile_key, flexibility, pains)
    statuses0 = {k: fp.status_for(metrics.get(k), ranges0[k]) for k in fp.METRICS}
    snapshots = _grab_snapshots(path, src_indices, tracks, ang, snap_frames, max_width, back_profiles,
                                statuses0, der.get('kops_mm'), lang)

    # Compact per-frame track for the client-side overlay (normalised 0-1)
    fw, fh = frame_size
    joints_out = {}
    for j in OVERLAY_JOINTS:
        arr = tracks[j]
        joints_out[j] = [None if not np.all(np.isfinite(p)) else [round(p[0] / fw, 4), round(p[1] / fh, 4)]
                         for p in arr]
    angle_out = {k: [None if not np.isfinite(v) else round(float(v), 1) for v in ang[k]]
                 for k in ('knee', 'hip', 'elbow', 'shoulder', 'torso', 'ankle')}
    crank = der.get('crank_fit') if (der.get('crank_fit') or {}).get('ok') else None
    track = {
        'size': [fw, fh],
        't': [round(float(x), 3) for x in times],
        'theta': ([None if not np.isfinite(v) else round(float(v), 1) for v in theta]
                  if theta is not None else None),
        'joints': joints_out,
        'angles': angle_out,
        'crank': ({'cx': crank['cx'] / fw, 'cy': crank['cy'] / fh, 'r': crank['r'] / fw} if crank else None),
        'facing': der.get('facing', facing),
    }

    # Back roundness from the silhouette (MediaPipe only)
    post = posture.summarize(back_profiles, times, kin_res.get('stroke_id'), tracks,
                             der.get('mm_per_px'), kin_res['fps'])
    if post:
        idx = post.pop('frame_index')
        keep = np.arange(0, len(posture.STATIONS), 2)
        track['back'] = [None if p is None else [[round(q[0] / fw, 4), round(q[1] / fh, 4)]
                                                 for q in posture.fill_gaps(p[0])[keep]]
                         for p in back_profiles]
        track['back_index'] = idx
        track['back_thresholds'] = post['thresholds']
    elif backend != 'mediapipe':
        warnings.append("Back roundness needs the MediaPipe engine (it reads the rider's silhouette). "
                        "Re-run with MediaPipe to see the back and posture analysis.")

    if backend == 'yolo-pose' and os.environ.get('BIKEFIT_YOLO_MODEL') is None:
        warnings.append("The Ultralytics engine has no heel or toe points, so the foot is estimated from the shank. "
                        "Ankle and foot-angle readings are approximate; knee, hip and saddle height are unaffected.")

    # Stroke samples for the chart (decimated scatter + fitted curves)
    stroke = None
    if kin_res.get('curves'):
        idx = np.where(np.isfinite(theta) & np.isfinite(knee))[0]
        idx = idx[::max(1, len(idx) // 500)]
        stroke = {'curves': kin_res['curves'],
                  'samples': {'theta': [round(float(theta[i]), 1) for i in idx],
                              **{k: [None if not np.isfinite(ang[k][i]) else round(float(ang[k][i]), 1)
                                     for i in idx] for k in ('knee', 'hip', 'ankle', 'torso', 'elbow')}},
                  'events': ev}

    detail = kin_res.get('detail', {})
    res = {
        'mode': 'video',
        'backend': backend,
        'backend_name': pb.BACKENDS[backend]['name'],
        'method': kin_res['method'],
        'metrics': metrics,
        'metric_detail': {k: {kk: vv for kk, vv in v.items()} for k, v in detail.items()},
        'warning_items': warnings,
        'snapshots': snapshots,
        'track': track,
        'stroke': stroke,
        'biomech': {
            'cadence_rpm': der.get('cadence_rpm'),
            'kops_mm': der.get('kops_mm'),
            'hip_rock_mm': der.get('hip_rock_mm'),
            'hip_sway_mm': der.get('hip_sway_mm'),
            'ankle_range': kin_res['metrics'].get('ankle_range'),
            'hip_open': kin_res['metrics'].get('hip_open'),
            'knee_at_bdc': ev.get('knee_at_bdc'),
            'scale_source': der.get('scale_source'),
            'mm_per_px': der.get('mm_per_px'),
            'thigh_px': der.get('thigh_px'),
            'shank_px': der.get('shank_px'),
            'thigh_mm': der.get('thigh_mm'),
            'shank_mm': der.get('shank_mm'),
            'cycles_detected': der.get('strokes', 0),
            'per_stroke': kin_res.get('per_stroke', {}),
            'phase_method': kin_res.get('phase_method'),
        },
        'quality': {
            'grade': _quality_grade(det_rate, duration, side_ratio, knee_sd, kin_res['method']),
            'detection_rate': det_rate,
            'frames_analysed': processed,
            'fps': kin_res['fps'],
            'duration_s': duration,
            'swaps_fixed': kin_res['quality'].get('swaps_fixed', 0),
            'filter': kin_res['quality'].get('filter'),
            'side_overlap': side_ratio,
            'crank_fit_rms_pct': (100 * crank['rms'] / crank['r']) if crank else None,
            'knee_model_r2': (kin_res.get('fit_quality') or {}).get('knee', {}).get('r2'),
            'knee_model_sd': (kin_res.get('fit_quality') or {}).get('knee', {}).get('resid_sd'),
        },
        'extra': {
            'duration_s': duration, 'frames_analysed': processed, 'detection_rate': det_rate,
            'side': kin_res.get('near_side', facing), 'torso_range': torso_range, 'knee_range': knee_range,
        },
        'rider': {'crank_mm': crank_mm, 'height_cm': rider_height_cm,
                  **{k: v for k, v in (rider or {}).items() if v is not None}},
        'posture': post,
    }
    report(0.97, "Reading back shape", 'report')
    panel = posture_panel(res, lang) if post else None
    if panel is not None:
        res['snapshots']['posture'] = {'title': 'Back & posture analysis', 'angles': {},
                                       'jpg': _to_jpeg(panel, width=1400, quality=88)}
    score_result(res, profile_key, flexibility, pains, lang)
    report(1.0, "Done", 'report')
    return res


# --------------------------------------------------------------------------- #
# Fatigue: the start of a long clip against its end
# --------------------------------------------------------------------------- #
FATIGUE_WINDOW_S = 45.0
FATIGUE_MIN_S = 120.0


def video_duration(path):
    cap = cv2.VideoCapture(path)
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        n = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
        return float(n / fps) if fps > 1 else 0.0
    finally:
        cap.release()


def _window_summary(res, label, start_s):
    det = res.get('metric_detail') or {}
    post = res.get('posture') or {}
    q = res.get('quality') or {}
    return {
        'label': label, 'from_s': start_s, 'to_s': start_s + (q.get('duration_s') or 0),
        'metrics': {k: v for k, v in (res.get('metrics') or {}).items() if v},
        'ci': {k: d.get('ci') for k, d in det.items() if d.get('ci')},
        'cadence_rpm': (res.get('biomech') or {}).get('cadence_rpm'),
        'hip_rock_mm': (res.get('biomech') or {}).get('hip_rock_mm'),
        'roundness': post.get('roundness') if post.get('available') else None,
        'rounded_share': post.get('rounded_share') if post.get('available') else None,
        'grade': q.get('grade'),
    }


def analyze_fatigue(path, progress_cb=None, window_s=FATIGUE_WINDOW_S, **kw):
    """
    A long clip (2 min or more): the first window_s seconds give the regular result (fresh state),
    the last window_s seconds are analysed the same way and stored as result['fatigue'] for the
    start-vs-end comparison, which is judged against measurement noise at score time.
    """
    total = video_duration(path)
    if total < FATIGUE_MIN_S:
        raise AnalysisError(t(kw.get('lang') or 'en', "A fatigue analysis needs a clip of at least {m:.0f} minutes (this "
                                                      "one is {s:.0f} s). Film longer, or use the standard analysis.",
                              m=FATIGUE_MIN_S / 60, s=total))

    def part(lo, hi, final):
        # Both windows are "tracking" for the progress bar; only the end of the second one models and reports
        def cb(frac, msg, stage='track'):
            if not progress_cb:
                return
            st = stage if final and stage in ('model', 'report') else ('detect' if lo == 0 and stage == 'detect' else 'track')
            try:
                progress_cb(lo + (hi - lo) * frac, msg, st)
            except TypeError:
                progress_cb(lo + (hi - lo) * frac, msg)
        return cb
    first = analyze_video(path, progress_cb=part(0.0, 0.45, False), max_seconds=window_s, **kw)
    end_start = max(window_s, total - window_s - 1.0)
    last = analyze_video(path, progress_cb=part(0.45, 0.98, True), max_seconds=window_s, start_s=end_start, **kw)
    first['fatigue'] = {
        'clip_s': total,
        'windows': [_window_summary(first, 'start', 0.0), _window_summary(last, 'end', end_start)],
    }
    score_result(first, first['profile'], (kw.get('flexibility') or 'average'), kw.get('pains') or (),
                 kw.get('lang') or 'en')
    return first


def _back_profile(mask, raw, facing):
    """Back contour for one frame from the mid-line of both shoulders and hips."""
    if mask is None:
        return None

    def mid(name):
        pts = [raw[f'{s}_{name}'][:2] for s in ('left', 'right')
               if f'{s}_{name}' in raw and raw[f'{s}_{name}'][2] >= kin.CONF_MIN * 0.5]
        return np.mean(pts, axis=0) if pts else None
    return posture.back_profile(mask, mid('hip'), mid('shoulder'), facing)


def _quality_grade(det_rate, duration, side_ratio, knee_sd, method):
    """'good' | 'fair' | 'poor' capture grade shown next to the results."""
    pts = 0
    pts += det_rate < 0.8
    pts += duration < 8
    pts += 2 * (side_ratio is not None and side_ratio > 0.35)
    pts += 2 * (knee_sd is not None and knee_sd > 5) + (knee_sd is not None and 3.5 < knee_sd <= 5)
    pts += 2 * (method != 'harmonic')
    return 'good' if pts == 0 else 'fair' if pts <= 2 else 'poor'


def _shoulder_overlap(raw_frames):
    """Ratio of left/right shoulder separation to torso length (0 = perfect side view)."""
    vals = []
    for f in raw_frames[:: max(1, len(raw_frames) // 60)]:
        need = ('left_shoulder', 'right_shoulder', 'left_hip', 'right_hip')
        if all(k in f for k in need):
            sep = np.hypot(f['left_shoulder'][0] - f['right_shoulder'][0],
                           f['left_shoulder'][1] - f['right_shoulder'][1])
            mid_s = np.add(f['left_shoulder'][:2], f['right_shoulder'][:2]) / 2
            mid_h = np.add(f['left_hip'][:2], f['right_hip'][:2]) / 2
            torso = np.linalg.norm(mid_s - mid_h)
            if torso > 1:
                vals.append(sep / torso)
    return float(np.median(vals)) if vals else None


def _ascii(text):
    return (text.replace('ä', 'ae').replace('ö', 'oe').replace('ü', 'ue').replace('Ä', 'Ae')
            .replace('Ö', 'Oe').replace('Ü', 'Ue').replace('ß', 'ss'))


def _grab_snapshots(path, src_indices, tracks, ang, key, max_width, back_profiles=None, statuses=None,
                    kops_mm=None, lang='en'):
    """Annotated JPEG key frames drawn from the smoothed, identity-corrected tracks."""
    cap = cv2.VideoCapture(path)
    out = {}
    for name, (n, title) in key.items():
        cap.set(cv2.CAP_PROP_POS_FRAMES, src_indices[n])
        ok, img = cap.read()
        if not ok:
            continue
        img = _resize(img, max_width)
        lm = {j: tracks[j][n] for j in kin.SIDE_JOINTS if np.all(np.isfinite(tracks[j][n]))}
        angles = {'knee': ang['knee'][n], 'hip': ang['hip'][n], 'elbow': ang['elbow'][n],
                  'arm_torso': ang['shoulder'][n]}
        angles = {k: float(v) for k, v in angles.items() if np.isfinite(v)}
        prof = back_profiles[n] if back_profiles else None
        back = (prof[0], posture.roundness_index(prof[1])) if prof is not None else None
        # The knee/hip metrics belong to one crank position, so only colour them on that frame
        st = {'shoulder': statuses.get('shoulder'), 'elbow': statuses.get('elbow')} if statuses else {}
        if statuses and name == 'bdc':
            st['knee_ext'] = statuses.get('knee_ext')
        elif statuses and name == 'tdc':
            st.update(knee_ext=statuses.get('knee_flex'), hip_closed=statuses.get('hip_closed'))
        kops = None
        if name == 'front' and kops_mm is not None and np.all(np.isfinite(tracks['ball'][n])):
            txt = "Knee {mm:.0f} mm ahead of pedal axle" if kops_mm > 0 else "Knee {mm:.0f} mm behind pedal axle"
            # OpenCV's Hershey font has no umlauts, so the label is transliterated
            kops = (lm['knee'], tracks['ball'][n], _ascii(t(lang, txt, mm=abs(kops_mm)))) if 'knee' in lm else None
        draw_overlay(img, lm, angles, st, back=back, kops=kops)
        out[name] = {'title': title, 'jpg': _to_jpeg(img, width=1100, quality=88), 'angles': angles}
    cap.release()
    return out


# --------------------------------------------------------------------------- #
# Front / rear view (beta)
# --------------------------------------------------------------------------- #
def analyze_frontal(path, view='front', profile_key=fp.DEFAULT_PROFILE, progress_cb=None, target_fps=15,
                    max_seconds=45, max_width=960, backend='auto', flexibility='average', pains=(), lang='en', **_):
    """Analyse a front or rear view clip. Returns a result shaped like a side fit, with no scores."""
    def report(frac, msg):
        if progress_cb:
            progress_cb(frac, msg, 'track')

    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise AnalysisError("Unable to open this video. Export it as MP4 (H.264) and try again.")
    src_fps = cap.get(cv2.CAP_PROP_FPS)
    src_fps = src_fps if 1 < (src_fps or 0) <= 240 else 30.0
    stride = max(1, int(round(src_fps / float(target_fps))))
    max_src = int(max_seconds * src_fps)
    total = min(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or max_src, max_src)

    backend = resolve_backend(backend)
    detector = pb.make_backend(backend, mode='video')
    rows, raws, src_idx_list, times = [], [], [], []
    i = -1
    try:
        while True:
            ok, img = cap.read()
            if not ok or i + 1 >= max_src:
                break
            i += 1
            if i % stride:
                continue
            t = i / src_fps
            raw = detector.process(_resize(img, max_width), ts_ms=int(t * 1000))
            rows.append(frontal.frame_metrics(raw) if raw else None)
            raws.append(raw or {})
            src_idx_list.append(i)
            times.append(t)
            if len(rows) % 10 == 0:
                report(0.05 + 0.85 * min(i / max(total, 1), 1.0), f"Tracking rider · {t:.1f} s")
    finally:
        cap.release()
        detector.close()

    if not rows:
        raise AnalysisError("The video is empty or unreadable. Export it as MP4 (H.264) and try again.")
    summary = frontal.summarize(rows, view)
    if summary is None:
        raise AnalysisError("Both legs weren't visible often enough. Film from straight in front of or behind "
                            "the bike with the whole rider in frame, in good light.")
    if summary['hip_sep_ratio'] < frontal.SIDE_ON_RATIO:
        raise AnalysisError("This looks like a side-on clip. Front/rear analysis needs the camera straight in "
                            "front of or behind the bike. Choose the side view instead, or re-film.")

    det_rate = sum(r is not None for r in rows) / float(len(rows))
    duration = times[-1] - times[0] if len(times) > 1 else 0.0
    warnings = ["Front/rear analysis is a beta. The hints come from published ranges and haven't been "
                "checked against real clips yet. Treat them as a prompt to look closer, not as a verdict."]
    if det_rate < 0.6:
        warnings.append(["Both legs were found in only {p:.0%} of frames. Better light and a plain "
                         "background will help.", {'p': det_rate}])
    if duration < 8:
        warnings.append("The clip is shorter than 8 s. Record 20–30 s of steady pedalling.")

    # Key frame: the moment with the biggest knee drift, drawn with the hip line and both legs
    worst = max(range(len(rows)), key=lambda n: max(abs(rows[n]['img_left']), abs(rows[n]['img_right']))
                if rows[n] else -1)
    snapshots = {}
    cap = cv2.VideoCapture(path)
    cap.set(cv2.CAP_PROP_POS_FRAMES, src_idx_list[worst])
    ok, img = cap.read()
    cap.release()
    if ok and rows[worst]:
        img = _resize(img, max_width)
        snapshots['frontal'] = {'title': "Largest knee drift (front/rear view)",
                                'jpg': _to_jpeg(_draw_frontal(img, raws[worst], rows[worst], summary), 1100, 88),
                                'angles': {}}

    ranges, notes = fp.personalize(profile_key, flexibility, pains, lang)
    res = {
        'mode': 'frontal', 'view': view, 'backend': backend, 'backend_name': pb.BACKENDS[backend]['name'],
        'profile': profile_key, 'profile_name': fp.PROFILES[profile_key]['name'],
        'metrics': {k: 0.0 for k in fp.METRICS}, 'statuses': {k: 'na' for k in fp.METRICS},
        'ranges': {k: list(v) for k, v in ranges.items()}, 'range_notes': notes, 'score': None,
        'recommendations': frontal.recommendations(summary, lang), 'warning_items': warnings, 'snapshots': snapshots,
        'biomech': {}, 'posture': None, 'frontal': summary, 'extra': {'view': view},
        'quality': {'grade': 'good' if det_rate >= 0.8 and duration >= 8 else 'fair' if det_rate >= 0.6 else 'poor',
                    'detection_rate': det_rate, 'frames_analysed': len(rows), 'duration_s': duration},
        'rider': {'flexibility': flexibility, 'pains': list(pains or ())},
    }
    return score_result(res, profile_key, flexibility, pains, lang)


def _draw_frontal(img, raw, row, summary):
    """Both legs coloured by whether that knee is over the flag, plus the hip line."""
    scale = max(0.5, min(1.4, max(img.shape[:2]) / 1100.0))
    thick = max(2, int(3 * scale))
    a, b = sorted(('left', 'right'), key=lambda s: raw[f'{s}_hip'][0])
    cv2.line(img, _pt(raw[f'{a}_hip']), _pt(raw[f'{b}_hip']), C_BONE, thick, cv2.LINE_AA)
    for side, key in ((a, 'img_left'), (b, 'img_right')):
        dev = row[key]
        flag = frontal.KNEE_FLAG_DEG
        col = C_FIX if abs(dev) > flag else C_WATCH if abs(dev) > 0.7 * flag else C_OK
        pts = [_pt(raw[f'{side}_{j}']) for j in ('hip', 'knee', 'ankle')]
        cv2.polylines(img, [np.array(pts, np.int32)], False, col, thick + 1, cv2.LINE_AA)
        for p in pts:
            cv2.circle(img, p, int(5 * scale), C_JOINT, -1, cv2.LINE_AA)
        _label(img, f"{dev:+.0f}°", (pts[1][0] + int(12 * scale), pts[1][1]), col, 0.55 * scale + 0.1)
    _label(img, f"Pelvis rock {summary['pelvis_rock']:.0f}°", (int(18 * scale), int(40 * scale)),
           (255, 255, 255), 0.7 * scale)
    return img


# --------------------------------------------------------------------------- #
# Photo Analysis
# --------------------------------------------------------------------------- #
def load_image(path_or_bytes):
    if isinstance(path_or_bytes, (bytes, bytearray)):
        arr = np.frombuffer(path_or_bytes, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    else:
        img = cv2.imread(path_or_bytes)
    if img is None:
        raise AnalysisError("Couldn't read this image. Use JPG, PNG or WEBP.")
    return img


def analyze_image(path_or_bytes, profile_key=fp.DEFAULT_PROFILE, crank_position='auto',
                  max_width=1600, backend='auto', flexibility='average', pains=(), lang='en'):
    """
    Analyse a single side-on photo.

    backend: 'auto', 'rtmpose', or 'mediapipe'.
    crank_position: 'bottom' (6 o'clock), 'top' (12 o'clock), 'other' or 'auto'.
    """
    img = _resize(load_image(path_or_bytes), max_width)

    backend = resolve_backend(backend)
    detector = pb.make_backend(backend, mode='image')
    try:
        raw = detector.process(img)
    finally:
        detector.close()
    if not raw:
        raise AnalysisError("No rider detected. Use a side-on photo with the whole body in frame.")

    raw_xy = {k: [v[0], v[1]] for k, v in raw.items()}
    side = core.detect_side(raw_xy)
    lm = core.get_primary_landmarks(raw_xy, side)
    angles = core.analyze_posture(lm)
    knee = angles.get('knee', 0)

    if crank_position == 'auto':
        crank_position = 'bottom' if knee >= 125 else ('top' if 0 < knee <= 95 else 'other')

    metrics = {'torso': angles.get('back', 0), 'shoulder': angles.get('arm_torso', 0),
               'elbow': angles.get('elbow', 0), 'knee_ext': 0, 'knee_flex': 0, 'hip_closed': 0}
    if crank_position == 'bottom':
        metrics['knee_ext'] = knee
    elif crank_position == 'top':
        metrics['knee_flex'] = knee
        metrics['hip_closed'] = angles.get('hip', 0)

    warnings = []
    if crank_position == 'other':
        warnings.append("Pedals aren't at 6 o'clock (BDC) or 12 o'clock (TDC). "
                        "For saddle height measurement, take a photo with the pedal nearest the camera at 6 o'clock.")
    elif crank_position == 'top':
        warnings.append("Pedal is at TDC (12 o'clock). For complete saddle height verification, capture at 6 o'clock.")
    if not angles.get('knee'):
        warnings.append("Couldn't see the leg clearly (hip / knee / ankle).")
    warnings.append("A photo represents a static snapshot. For dynamic pedalling biomechanics, upload a 10–30s video.")

    ranges, _ = fp.personalize(profile_key, flexibility, pains)
    statuses = {k: fp.status_for(v, ranges[k]) for k, v in metrics.items()}
    vis = img.copy()
    draw_overlay(vis, lm, angles, statuses)

    res = {
        'mode': 'image',
        'backend': backend,
        'backend_name': pb.BACKENDS[backend]['name'],
        'profile': profile_key,
        'metrics': metrics,
        'raw_angles': angles,
        'statuses': statuses,
        'score': fp.fit_score(metrics, profile_key),
        'recommendations': fp.build_recommendations(metrics, profile_key, {'mode': 'image'}),
        'warning_items': warnings,
        'snapshots': {'photo': {'title': 'Your Position', 'jpg': _to_jpeg(vis, width=1400, quality=90),
                                'angles': angles}},
        'biomech': {},
        'quality': {},
        'extra': {'side': side, 'crank_position': crank_position},
    }
    return score_result(res, profile_key, flexibility, pains, lang)


def save_snapshots(result, out_dir):
    """Write snapshot JPEGs to disk (for PDF generation). Returns {key: path}."""
    os.makedirs(out_dir, exist_ok=True)
    paths = {}
    for k, s in result['snapshots'].items():
        if s.get('jpg'):
            p = os.path.join(out_dir, f"snap_{k}.jpg")
            with open(p, 'wb') as fh:
                fh.write(s['jpg'])
            paths[k] = p
    return paths
