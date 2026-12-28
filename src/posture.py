"""
BikeFit posture: back roundness and riding-posture checks.

Pose models give only two points on the trunk (shoulder and hip), so they can't
see whether the back is flat or hunched. BikeFit reads the back from the
rider's silhouette instead (MediaPipe's person segmentation mask):

  hip -> shoulder chord, split into N stations
    -> from each station, march along the dorsal normal until leaving the mask
    -> back contour (one point per station)
    -> signed offset of each contour point from the straight line joining the
       contour's ends, as % of back length (+ = bulging out = rounded)
    -> roundness index = peak offset of the curve, per frame
    -> per-stroke medians, heat map (time x back position), average shapes

Conventions match kinematics.py: image pixels, x right, y down.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.i18n import t

STATIONS = np.linspace(0.18, 0.94, 15)  # fraction of hip->shoulder; skips glutes and neck
MASK_ON = 0.5
MAX_REACH = 0.75                        # search up to this x chord length from the bone line

# Roundness index (% of back length) thresholds, calibrated on the bundled clips:
# an upright, flat back reads ~2% (jersey folds, shoulder blades); visibly hunched
# road and TT positions read 7-10%.
NEUTRAL_MAX = 4.0
ROUNDED_MIN = 6.5
VERDICTS = {
    'neutral': ('ok', 'Neutral back'),
    'slight': ('watch', 'Slight rounding'),
    'rounded': ('fix', 'Rounded back'),
}


def verdict_for(index):
    if index is None or not np.isfinite(index):
        return None
    return 'neutral' if index < NEUTRAL_MAX else 'slight' if index < ROUNDED_MIN else 'rounded'


def dorsal_normal(hip, shoulder, facing):
    """Unit normal to hip->shoulder pointing out of the rider's back."""
    u = np.asarray(shoulder, float) - np.asarray(hip, float)
    L = np.linalg.norm(u)
    if L < 1:
        return None, 0.0
    u /= L
    # Facing right, rotating u by -90 deg on screen points backwards/upwards
    n = np.array([u[1], -u[0]]) if facing == 'right' else np.array([-u[1], u[0]])
    return n, L


def back_profile(mask, hip, shoulder, facing):
    """
    Back contour for one frame.
    Returns (contour[N,2] px, offset[N] as fraction of back length) or None.
    """
    if mask is None or hip is None or shoulder is None:
        return None
    n, L = dorsal_normal(hip, shoulder, facing)
    if n is None or L < 20:
        return None
    hgt, wid = mask.shape[:2]
    hip = np.asarray(hip, float)
    base = hip[None, :] + STATIONS[:, None] * (np.asarray(shoulder, float) - hip)[None, :]
    steps = np.arange(0, MAX_REACH * L, 1.0)
    pts = base[:, None, :] + steps[None, :, None] * n[None, None, :]          # N x S x 2
    xi = np.clip(np.round(pts[..., 0]).astype(int), 0, wid - 1)
    yi = np.clip(np.round(pts[..., 1]).astype(int), 0, hgt - 1)
    inside = mask[yi, xi] >= MASK_ON
    contour = np.full((len(STATIONS), 2), np.nan)
    for i, row in enumerate(inside):
        if not row[: max(2, int(0.15 * len(row)))].any():
            continue  # the bone line isn't inside the silhouette here
        out = np.where(~row)[0]
        first_in = np.argmax(row)
        out = out[out > first_in]
        if not len(out) or out[0] >= len(row) - 1:
            continue  # never left the mask: merged with background or bike
        contour[i] = pts[i, out[0] - 1]
    ok = np.isfinite(contour[:, 0])
    if ok.sum() < 0.7 * len(STATIONS) or not ok[0] or not ok[-1]:
        return None
    return contour, _offsets(contour, facing)


def fill_gaps(contour):
    """Stations without a silhouette edge are NaN; interpolate them (the ends are always finite) for storing/drawing."""
    out = contour.copy()
    i = np.arange(len(out))
    for c in range(out.shape[1]):
        ok = np.isfinite(out[:, c])
        out[:, c] = np.interp(i, i[ok], out[ok, c])
    return out


def _offsets(contour, facing):
    """Signed distance of each contour point from its end-to-end line, / line length."""
    a, b = contour[0], contour[-1]
    n, L = dorsal_normal(a, b, facing)
    if n is None:
        return np.full(len(contour), np.nan)
    return ((contour - a) @ n) / L


def roundness_index(offset):
    """Peak outward bulge of the back curve, % of back length."""
    if offset is None or not np.isfinite(offset).any():
        return np.nan
    return float(100.0 * max(0.0, np.nanmax(offset)))


def _smooth_rows(M, k=5):
    """Centred moving median along time for each station (robust to mask flicker)."""
    out = M.copy()
    T = M.shape[0]
    for t in range(T):
        seg = M[max(0, t - k // 2): t + k // 2 + 1]
        with np.errstate(all='ignore'):
            ok = np.isfinite(seg).any(axis=0)
            out[t, ok] = np.nanmedian(seg[:, ok], axis=0)
    return out


def summarize(profiles, times, stroke_id=None, tracks=None, mm_per_px=None, fps=30.0):
    """
    Per-frame profiles -> JSON-friendly posture summary.
    profiles: list of (contour, offset) or None, one per analysed frame.
    """
    times = np.asarray(times, float)
    T, N = len(profiles), len(STATIONS)
    offs = np.full((T, N), np.nan)
    backlen = np.full(T, np.nan)
    for t, p in enumerate(profiles):
        if p is not None:
            offs[t] = p[1]
            backlen[t] = np.linalg.norm(p[0][-1] - p[0][0])
    valid = np.isfinite(offs).any(axis=1)
    if valid.sum() < max(5, 0.2 * T):
        return None
    offs = _smooth_rows(offs, k=max(3, int(round(fps * 0.15)) | 1))
    index = np.array([roundness_index(o) for o in offs])
    idx_ok = index[np.isfinite(index)]
    overall = float(np.median(idx_ok))
    blen = float(np.nanmedian(backlen))

    # Strokes: per-stroke median roundness and shape, plus timing
    strokes = []
    if stroke_id is not None:
        for s in sorted(set(int(x) for x in stroke_id if x >= 0)):
            sel = np.where(stroke_id == s)[0]
            if len(sel) < 3:
                continue
            ri = index[sel][np.isfinite(index[sel])]
            with np.errstate(all='ignore'):
                shape = np.nanmedian(offs[sel], axis=0)
            # Light [1 2 1] smoothing along the back for display; ends stay anchored
            shape[1:-1] = (shape[:-2] + 2 * shape[1:-1] + shape[2:]) / 4
            strokes.append({
                'n': len(strokes) + 1,
                't0': round(float(times[sel[0]]), 3), 't1': round(float(times[sel[-1]]), 3),
                'duration': round(float(times[sel[-1]] - times[sel[0]] + 1.0 / fps), 3),
                'roundness': round(float(np.median(ri)), 2) if len(ri) else None,
                'shape': [None if not np.isfinite(v) else round(float(v) * 100, 2) for v in shape],
            })
            strokes[-1]['verdict'] = verdict_for(strokes[-1]['roundness'])
    timing = None
    # Strokes cut off by the start or end of the clip aren't real revolutions
    whole = [s for s in strokes if s['duration'] >= 0.8 * np.median([x['duration'] for x in strokes])]
    if len(whole) >= 2:
        durs = [s['duration'] for s in whole]
        fast, slow = whole[int(np.argmin(durs))], whole[int(np.argmax(durs))]
        timing = {'avg': round(float(np.mean(durs)), 3),
                  'fastest': {'n': fast['n'], 'duration': fast['duration']},
                  'slowest': {'n': slow['n'], 'duration': slow['duration']},
                  'cv_pct': round(float(100 * np.std(durs) / np.mean(durs)), 1)}
    worst = max((s for s in strokes if s['roundness'] is not None), key=lambda s: s['roundness'], default=None)

    # Heat map: offsets binned to <= 160 time columns, in % of back length
    cols = min(160, T)
    edges = np.linspace(0, T, cols + 1).astype(int)
    heat = []
    for a, b in zip(edges[:-1], edges[1:]):
        with np.errstate(all='ignore'):
            col = np.nanmean(offs[a:max(b, a + 1)], axis=0)
        heat.append([None if not np.isfinite(v) else round(float(v) * 100, 2) for v in col])
    with np.errstate(all='ignore'):
        avg_shape = np.nanmedian(offs, axis=0) * 100

    # Vertical displacement of hip and shoulder (up = +), relative to their lowest point
    disp = None
    if tracks is not None:
        step = max(1, T // 400)
        disp = {'t': [round(float(x), 3) for x in times[::step]], 'unit': 'mm' if mm_per_px else 'px'}
        for j in ('hip', 'shoulder'):
            y = -tracks[j][:, 1]
            # Robust baseline: a tracker glitch on the first frames shouldn't set zero
            y = np.clip(y - np.nanpercentile(y, 2), 0, None) * (mm_per_px or 1.0)
            disp[j] = [None if not np.isfinite(v) else round(float(v), 1) for v in y[::step]]

    v = verdict_for(overall)
    return {
        'available': True,
        'stations': [round(float(s), 3) for s in STATIONS],
        'roundness': round(overall, 2),
        'roundness_p90': round(float(np.percentile(idx_ok, 90)), 2),
        'bulge_mm': round(overall / 100 * blen * mm_per_px, 1) if mm_per_px else None,
        'back_length_px': round(blen, 1),
        'verdict': v, 'status': VERDICTS[v][0], 'label': VERDICTS[v][1],
        'thresholds': [NEUTRAL_MAX, ROUNDED_MIN],
        'rounded_share': round(float(np.mean(idx_ok >= ROUNDED_MIN)), 3),
        'frame_index': [None if not np.isfinite(x) else round(float(x), 1) for x in index],
        'heat': {'t0': float(times[0]), 't1': float(times[-1]), 'cols': heat},
        'avg_shape': [None if not np.isfinite(x) else round(float(x), 2) for x in avg_shape],
        'strokes': strokes,
        'worst_stroke': worst['n'] if worst else None,
        'timing': timing,
        'displacement': disp,
    }


def posture_checks(res, lang='en'):
    """Combine back shape with the trunk and arm angles into a posture checklist and score."""
    post = res.get('posture') or {}
    st = res.get('statuses') or {}
    m = res.get('metrics') or {}
    rng = res.get('ranges') or {}
    bio = res.get('biomech') or {}
    checks = []
    if post.get('available'):
        checks.append({'key': 'back', 'label': t(lang, 'Back shape'), 'status': post['status'],
                       'value': t(lang, '{v:.1f}% curve', v=post['roundness']),
                       'detail': t(lang, {'neutral': 'Your spine stays long and flat from hips to shoulders.',
                                          'slight': 'Your upper back curves a little. Hinge from the hips and keep the chest open.',
                                          'rounded': 'Your back hunches over the bars. Usually a sign the reach is too long or the bars too low.'}
                                   [post['verdict']])})
    for key, label, tip in (('torso', 'Torso angle', 'Trunk lean versus horizontal'),
                            ('shoulder', 'Shoulder angle', 'Reach from hip to elbow'),
                            ('elbow', 'Elbow bend', 'Soft elbows absorb road buzz')):
        if m.get(key) and st.get(key) and st[key] != 'na':
            lo, hi = rng.get(key, (None, None))
            checks.append({'key': key, 'label': t(lang, label), 'status': st[key],
                           'value': f"{m[key]:.0f}°",
                           'detail': t(lang, '{tip}; target {lo:g}–{hi:g}°.', tip=t(lang, tip), lo=lo, hi=hi)
                           if lo is not None else t(lang, tip)})
    rock = bio.get('hip_rock_mm')
    if rock is not None:
        s = 'ok' if rock <= 10 else 'watch' if rock <= 15 else 'fix'
        checks.append({'key': 'hip_rock', 'label': t(lang, 'Pelvis stability'), 'status': s, 'value': f"{rock:.0f} mm",
                       'detail': t(lang, 'Hip bounce per stroke; more than 10 mm suggests the saddle is too high.')})
    if not checks:
        return None
    pts = {'ok': 1.0, 'watch': 0.5, 'fix': 0.0}
    w = {'back': 2.0}
    total = sum(w.get(c['key'], 1.0) for c in checks)
    score = round(100 * sum(w.get(c['key'], 1.0) * pts.get(c['status'], 0) for c in checks) / total)
    return {'score': score, 'checks': checks}


def back_recommendation(post, metrics=None, ranges=None, lang='en'):
    """Plan item for a rounded back (None when the back is fine)."""
    if not post or not post.get('available') or post['verdict'] == 'neutral':
        return None
    bulge = t(lang, " (about {mm:.0f} mm of curve)", mm=post['bulge_mm']) if post.get('bulge_mm') else ""
    sh, lo = (metrics or {}).get('shoulder'), ((ranges or {}).get('shoulder') or (None,))[0]
    r = post['roundness']
    if post['verdict'] == 'rounded':
        if sh and lo and sh < lo:
            # Short reach + hunched back: the rider is cramped, not stretched
            return {'priority': 2, 'metric': 'back',
                    'title': t(lang, 'Flatten your back: give yourself more room'),
                    'detail': t(lang, "Your back rounds by {r:.1f}% of its length{bulge} while the reach "
                                "is short, so you're folding to fit. Try a stem 10 mm longer, then roll the pelvis "
                                "forward and hinge from the hips.", r=r, bulge=bulge)}
        return {'priority': 2, 'metric': 'back',
                'title': t(lang, 'Flatten your back: shorten the reach or raise the bars'),
                'detail': t(lang, "Your back rounds by {r:.1f}% of its length{bulge}. Try a stem 10 mm "
                            "shorter or one 5 mm spacer under it, then roll the pelvis forward and hinge from the hips.",
                            r=r, bulge=bulge)}
    return {'priority': 3, 'metric': 'back',
            'title': t(lang, 'Keep the chest open to avoid rounding'),
            'detail': t(lang, "Your upper back curves slightly ({r:.1f}%){bulge}. Cue a long spine and "
                        "relaxed shoulders; if it worsens late in rides, check reach.", r=r, bulge=bulge)}


# --------------------------------------------------------------------------- #
# Static panel (PDF report and the "Back & posture" key frame)
# --------------------------------------------------------------------------- #
_BG, _GRID, _TXT, _MUTED = (39, 36, 35), (64, 60, 59), (211, 216, 218), (157, 162, 165)  # soft dark theme
_PANEL = (51, 47, 46)  # box background inside a panel
_STATUS_BGR = {'ok': (140, 205, 70), 'watch': (60, 180, 245), 'fix': (90, 90, 235)}
_HIP_BGR, _SH_BGR = (174, 169, 140), (98, 165, 199)  # blue-grey #8CA9AE, sand #C7A562, as in the studio charts


def diverging_bgr(v, lim):
    """Offset (%) -> colour: arched (teal) .. flat (dark) .. rounded (amber -> red)."""
    x = float(np.clip(v / lim, -1, 1)) if lim else 0.0
    dark = np.array(_PANEL, float)
    if x < 0:
        return tuple(int(c) for c in dark + (-x) * (np.array([200, 180, 40]) - dark))
    if x < 0.5:
        return tuple(int(c) for c in dark + (2 * x) * (np.array([40, 170, 240]) - dark))
    return tuple(int(c) for c in np.array([40, 170, 240]) + (2 * x - 1) * (np.array([70, 60, 230]) - np.array([40, 170, 240])))


_FONT_FILE = os.path.join(os.path.dirname(__file__), 'web', 'static', 'fonts', 'archivo-latin.ttf')
_fonts = {}


def font(size, bold=False):
    """Archivo (the studio's font, bundled; variable weight) at `size` px, so panels can use umlauts."""
    if (size, bold) not in _fonts:
        f = ImageFont.truetype(_FONT_FILE, size)
        f.set_variation_by_axes([700 if bold else 420, 100])  # weight, width
        _fonts[(size, bold)] = f
    return _fonts[(size, bold)]


def _text(img, s, org, scale=0.5, col=_TXT, th=1, anchor='l'):
    """Draw `s` with its baseline at `org`. `scale` is the old OpenCV size, th >= 2 means bold."""
    pil = Image.fromarray(img[:, :, ::-1])
    ImageDraw.Draw(pil).text(org, s, font=font(round(scale * 36), th >= 2), fill=col[::-1],
                             anchor={'l': 'ls', 'c': 'ms', 'r': 'rs'}[anchor])
    img[:] = np.asarray(pil)[:, :, ::-1]


def _frame(img, x0, y0, x1, y1, title):
    import cv2
    cv2.rectangle(img, (x0, y0), (x1, y1), _PANEL, -1)
    _text(img, title, ((x0 + x1) // 2, y0 - 10), 0.5, _TXT, 1, 'c')


def _verdict_block(img, post, x, y, cx, cy, lang='en'):
    """Stats lines at (x, y) and the verdict badge centred on (cx, cy)."""
    import cv2
    T = lambda _tpl, **kw: t(lang, _tpl, **kw)  # noqa: E731
    tm = post.get('timing')
    r, share = post['roundness'], post['rounded_share'] * 100
    lines = [T("Back curve: {r:.1f}% of back length ({mm:.0f} mm)", r=r, mm=post['bulge_mm']) if post.get('bulge_mm')
             else T("Back curve: {r:.1f}% of back length", r=r),
             T("Rounded in {p:.0f}% of frames", p=share)]
    if tm:
        lines += [T("Avg stroke time: {s:.2f}s", s=tm['avg']),
                  T("Fastest: Stroke {n} - {s:.2f}s", n=tm['fastest']['n'], s=tm['fastest']['duration']),
                  T("Slowest: Stroke {n} - {s:.2f}s", n=tm['slowest']['n'], s=tm['slowest']['duration'])]
    for i, s in enumerate(lines):
        _text(img, s, (x, y + i * 38), 0.55, _TXT)
    col = _STATUS_BGR[post['status']]
    cv2.circle(img, (cx, cy), 30, col, -1, cv2.LINE_AA)
    if post['status'] == 'watch':
        cv2.line(img, (cx, cy - 15), (cx, cy + 4), _BG, 6, cv2.LINE_AA)
        cv2.circle(img, (cx, cy + 14), 4, _BG, -1, cv2.LINE_AA)
    elif post['status'] == 'ok':
        cv2.polylines(img, [np.array([(cx - 13, cy), (cx - 3, cy + 10), (cx + 14, cy - 10)], np.int32)], False, _BG, 5, cv2.LINE_AA)
    else:
        cv2.line(img, (cx - 11, cy - 11), (cx + 11, cy + 11), _BG, 5, cv2.LINE_AA)
        cv2.line(img, (cx - 11, cy + 11), (cx + 11, cy - 11), _BG, 5, cv2.LINE_AA)
    _text(img, T(post['label']), (cx, cy + 62), 0.75, col, 2, 'c')
    if post.get('worst_stroke'):
        _text(img, T("Most rounded: stroke {n}", n=post['worst_stroke']), (cx, cy + 94), 0.5, _MUTED, 1, 'c')
    return img


BIN_DEG = 15


def render_ring_panel(post, track, width=1400, lang='en'):
    """
    Crank-ring panel (same picture as the studio): back roundness by crank angle on the left,
    the mean back shape with its spread between strokes on the right, then stats and verdict.
    Needs track['theta'] and track['back_index']; returns None without them.
    """
    import cv2
    T = lambda _tpl, **kw: t(lang, _tpl, **kw)  # noqa: E731
    th = track.get('theta') or []
    bi = track.get('back_index') or []
    pairs = [(t % 360, v) for t, v in zip(th, bi) if t is not None and v is not None]
    if len(pairs) < 10:
        return None
    W, H = width, int(width * 0.56)
    img = np.full((H, W, 3), _BG, np.uint8)
    thA, thB = post['thresholds']
    vals = np.array([v for _, v in pairs])
    hi = max(thB * 1.6, np.ceil(vals.max() + 1))
    lo = min(0.0, np.floor(vals.min()))

    # --- ring ---
    cx, cy = 440, H // 2 + 6
    R1 = 285
    R0 = int(R1 * 0.36)
    rad = lambda v: R0 + (min(hi, max(lo, v)) - lo) / (hi - lo) * (R1 - R0)  # noqa: E731
    pt = lambda a, r: (int(round(cx + r * np.sin(np.radians(a)))), int(round(cy - r * np.cos(np.radians(a)))))  # noqa: E731
    ov = img.copy()
    for r, col in ((R1, _STATUS_BGR['fix']), (rad(thB), _STATUS_BGR['watch']), (rad(thA), _STATUS_BGR['ok'])):
        cv2.circle(ov, (cx, cy), int(r), col, -1, cv2.LINE_AA)
    cv2.circle(ov, (cx, cy), R0, _BG, -1, cv2.LINE_AA)
    img = cv2.addWeighted(ov, 0.22, img, 0.78, 0)
    cv2.circle(img, (cx, cy), R0, _GRID, 1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), R1, _GRID, 1, cv2.LINE_AA)
    for v in (thA, thB):
        cv2.circle(img, (cx, cy), int(rad(v)), _MUTED, 1, cv2.LINE_AA)
        _text(img, f"{v:g}%", (cx + 6, int(cy - rad(v)) + 16), 0.42, _TXT)
    for a, name in ((0, T('TDC')), (90, T("3 o'clock")), (180, T('BDC')), (270, T("9 o'clock"))):
        cv2.line(img, pt(a, R0), pt(a, R1), _GRID, 1, cv2.LINE_AA)
        x, y = pt(a, R1 + 16)
        _text(img, name, (x + (14 if a == 90 else -14 if a == 270 else 0), y + (6 if a == 180 else 4 if a else 0)),
              0.5, _MUTED, 1, 'l' if a == 90 else 'r' if a == 270 else 'c')
    for a, v in pairs:  # every frame as a faint dot
        cv2.circle(img, pt(a, rad(v)), 2, _MUTED, -1)
    bins = [[v for a, v in pairs if int(a // BIN_DEG) == k] for k in range(360 // BIN_DEG)]
    mean = [(k * BIN_DEG + BIN_DEG / 2, float(np.mean(b))) for k, b in enumerate(bins) if len(b) >= 2]
    if len(mean) > 2:
        poly = np.array([pt(a, rad(v)) for a, v in mean], np.int32)
        cv2.polylines(img, [poly], True, _TXT, 2, cv2.LINE_AA)
        for a, v in mean:
            st = 'ok' if v < thA else 'watch' if v < thB else 'fix'
            cv2.circle(img, pt(a, rad(v)), 6, _STATUS_BGR[st], -1, cv2.LINE_AA)
            cv2.circle(img, pt(a, rad(v)), 6, _BG, 1, cv2.LINE_AA)
    _text(img, T('Back shape'), (cx, cy - 4), 0.55, _MUTED, 1, 'c')
    _text(img, f"{post['roundness']:.1f}%", (cx, cy + 24), 0.8, _TXT, 2, 'c')
    _text(img, T('Back curve around the crank'), (cx, 38), 0.65, _TXT, 1, 'c')
    _text(img, T('Dots: single frames. Line: mean per 15 deg of crank.'), (cx, H - 14), 0.42, _MUTED, 1, 'c')

    # --- mean back shape with spread (right top) ---
    sx0, sx1, sy0, sy1 = 880, 1330, 80, int(H * 0.60)
    _frame(img, sx0, sy0, sx1, sy1, T('Average back shape (band: most arched to most rounded stroke)'))
    shapes = [s['shape'] for s in post.get('strokes') or [] if s.get('shape')]
    n = len(post['stations'])
    if shapes:
        arr = np.array([[np.nan if v is None else v for v in s] for s in shapes], float)
        lim = max(1.0, thB * 1.4, float(np.nanmax(np.abs(arr))) * 1.05)
        mid = (sx0 + sx1) // 2
        X = lambda v: int(mid + v / lim * ((sx1 - sx0) / 2 - 10))  # noqa: E731
        Y = lambda i: int(sy1 - 10 - i / (n - 1) * (sy1 - sy0 - 20))  # noqa: E731
        with np.errstate(all='ignore'):
            lo_, hi_, mu = np.nanmin(arr, 0), np.nanmax(arr, 0), np.nanmean(arr, 0)
        ok = [i for i in range(n) if np.isfinite(mu[i])]
        cv2.line(img, (mid, sy0 + 8), (mid, sy1 - 8), _GRID, 1)
        if len(ok) > 1:
            band = [(X(hi_[i]), Y(i)) for i in ok] + [(X(lo_[i]), Y(i)) for i in reversed(ok)]
            ov = img.copy()
            cv2.fillPoly(ov, [np.array(band, np.int32)], _HIP_BGR)
            img = cv2.addWeighted(ov, 0.3, img, 0.7, 0)
            cv2.polylines(img, [np.array([(X(mu[i]), Y(i)) for i in ok], np.int32)], False, _HIP_BGR, 3, cv2.LINE_AA)
        _text(img, T('Shoulders'), (sx0 + 8, sy0 + 20), 0.4, _MUTED)
        _text(img, T('Hips'), (sx0 + 8, sy1 - 12), 0.4, _MUTED)
        _text(img, T('< arched'), (sx0 + 8, sy1 + 18), 0.42, _MUTED)
        _text(img, T('rounded >'), (sx1 - 8, sy1 + 18), 0.42, _MUTED, 1, 'r')

    _verdict_block(img, post, 880, int(H * 0.60) + 62, 1250, int(H * 0.60) + 178, lang)
    return img
