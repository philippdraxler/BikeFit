"""
Share card: one square picture of a side-view fit to post or send. The knee angle as a ring around
the crank with its target bands, the fit score in the middle, three key angles underneath.
Deliberately without name, file name or bike: only what the rider chooses to show by sharing it.
"""
import io
import math
from datetime import datetime

from PIL import Image, ImageDraw

from src import fit_profiles as fp
from src.i18n import t
from src.posture import font

SIZE, SS = 1080, 2  # output size, supersampling for the ring
BG, PANEL, GRID, TXT, MUTED = (20, 21, 27), (29, 31, 40), (58, 62, 78), (241, 243, 250), (160, 166, 184)
ACCENT = (124, 151, 255)
STATUS = {'ok': (70, 205, 140), 'watch': (245, 180, 60), 'fix': (235, 90, 90)}
KEYS = ('knee_ext', 'hip_closed', 'torso')


def available(result):
    return bool((result.get('stroke') or {}).get('curves', {}).get('knee'))


def _ring(curve, theta, bands, cx, cy, R1):
    """The ring on its own transparent layer, drawn at SS x size."""
    S = SIZE * SS
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, R1 = cx * SS, cy * SS, R1 * SS
    R0 = R1 * 0.36
    vals = list(curve) + [v for b in bands for v in b]
    lo, hi = math.floor((min(vals) - 4) / 10) * 10, math.ceil((max(vals) + 4) / 10) * 10
    rad = lambda v: R0 + (v - lo) / (hi - lo) * (R1 - R0)  # noqa: E731
    pt = lambda a, r: (cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))  # noqa: E731
    circle = lambda r, **kw: d.ellipse([cx - r, cy - r, cx + r, cy + r], **kw)  # noqa: E731
    for r1, r0 in ((rad(b[1]), rad(b[0])) for b in bands):  # target bands are rings
        circle(r1, fill=ACCENT + (60,))
        circle(r0, fill=(0, 0, 0, 0))
    for v in range(lo + 10, hi + 1, 20 if hi - lo > 80 else 10):
        circle(rad(v), outline=GRID, width=SS)
    circle(R0, outline=GRID, width=SS)
    for a in (0, 90, 180, 270):
        d.line([pt(a, R0), pt(a, R1)], fill=GRID, width=SS)
    pts = [pt(a, rad(v)) for a, v in zip(theta, curve)]
    d.line(pts + pts[:1], fill=ACCENT, width=7 * SS, joint='curve')
    return img.resize((SIZE, SIZE), Image.LANCZOS)


def render(result, lang='en'):
    """PNG bytes, or None when the fit has no stroke model of the knee."""
    if not available(result):
        return None
    T = lambda s, **kw: t(lang, s, **kw)  # noqa: E731
    stroke = result['stroke']
    ranges, metrics, st = result.get('ranges') or {}, result.get('metrics') or {}, result.get('statuses') or {}
    bands = [list(ranges[k]) for k in ('knee_ext', 'knee_flex') if ranges.get(k)]
    cx, cy, R1 = SIZE // 2, 470, 290
    img = Image.new('RGB', (SIZE, SIZE), BG)
    ring = _ring(stroke['curves']['knee'], stroke['curves']['theta'], bands, cx, cy, R1)
    img.paste(ring, (0, 0), ring)
    d = ImageDraw.Draw(img)
    text = lambda xy, s, size, col=TXT, bold=False, anchor='ls': d.text(  # noqa: E731
        xy, s, font=font(size, bold), fill=col, anchor=anchor)

    try:
        when = datetime.fromisoformat(result['created']).strftime('%d.%m.%Y')
    except (KeyError, ValueError, TypeError):
        when = ''
    text((72, 110), 'BIKEFIT', 36, ACCENT, True)
    text((SIZE - 72, 110), when, 30, MUTED, anchor='rs')
    for a, name in ((0, 'TDC'), (90, "3 o'clock"), (180, 'BDC'), (270, "9 o'clock")):
        x, y = cx + (R1 + 22) * math.sin(math.radians(a)), cy - (R1 + 22) * math.cos(math.radians(a))
        text((x, y + (10 if a in (90, 270) else 28 if a == 180 else 0)), T(name), 24, MUTED,
             anchor={0: 'ms', 90: 'ls', 180: 'ms', 270: 'rs'}[a])
    score = result.get('score')
    if score is not None:
        text((cx, cy + 24), str(score), 104, TXT, True, 'ms')
        text((cx, cy + 66), T('Fit score'), 28, MUTED, anchor='ms')
    text((cx, 880), T('Knee angle around the crank'), 28, MUTED, anchor='ms')
    text((cx, 916), result.get('profile_name') or '', 30, TXT, anchor='ms')

    w = (SIZE - 144 - 2 * 24) // 3
    for i, k in enumerate(KEYS):
        if metrics.get(k) is None:
            continue
        x = 72 + i * (w + 24)
        d.rounded_rectangle([x, 940, x + w, 1030], 18, fill=PANEL)
        d.ellipse([x + 22, 968, x + 38, 984], fill=STATUS.get(st.get(k), MUTED))
        text((x + 50, 984), f"{metrics[k]:.0f}°", 40, TXT, True)
        text((x + 22, 1016), T(fp.METRICS[k]['short']), 22, MUTED)
    buf = io.BytesIO()
    img.save(buf, 'PNG', optimize=True)
    return buf.getvalue()
