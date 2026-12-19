"""
PDF finding report ("Befundbericht").

The PDF renders the structured report from src/befund.py, so it says exactly what the studio shows:
question, method, findings with uncertainty and evidence, assessment, plan, follow-up and the
numbered references. Front/rear clips (beta) have no findings table and get their hints instead.
"""
import os
from datetime import datetime

import cv2

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from src.i18n import t

COBALT = (35, 70, 216)
GRAPHITE = (20, 21, 27)
MUTED = (96, 99, 112)
RULE = (214, 218, 230)
TINT = (240, 243, 252)
TONE = {
    'ok': (22, 128, 61), 'watch': (180, 95, 6), 'fix': (190, 30, 45), 'na': MUTED,
    'sure_in': (22, 128, 61), 'sure_out': (190, 30, 45), 'uncertain': (180, 95, 6), 'unknown': MUTED,
}
CERTAINTY_SHORT = {'sure_in': "clearly in", 'sure_out': "clearly out", 'uncertain': "at a limit", 'unknown': "n/a"}
EVIDENCE_SHORT = {'study': "Study", 'practitioner': "Practice", 'estimate': "Estimate"}

_LATIN = str.maketrans({'°': '°', '²': '2', '−': '-', '—': '-', '–': '-', '’': "'", '‘': "'", '“': '"',
                        '”': '"', '…': '...', '•': '-', '≈': '~', '×': 'x', '±': '±', ' ': ' '})


def _txt(text):
    """Core PDF fonts are latin-1; keep ° and ±, which latin-1 has, and map the rest."""
    return str(text).translate(_LATIN).encode('latin-1', 'replace').decode('latin-1')


class _Doc(FPDF):
    def __init__(self, lang, title, subtitle):
        super().__init__()
        self.lang, self.doc_title, self.subtitle = lang, title, subtitle
        self.set_auto_page_break(True, margin=20)
        self.set_margins(16, 16, 16)
        self.heading_no = 0

    @property
    def width(self):
        return self.w - self.l_margin - self.r_margin

    def header(self):
        self.set_fill_color(*COBALT)
        self.rect(0, 0, 4, self.h, 'F')
        self.set_xy(self.l_margin, 10)
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(*COBALT)
        self.cell(self.width / 2, 5, 'BIKEFIT  ·  ' + _txt(t(self.lang, "MEASUREMENT LAB")))
        self.set_font('Helvetica', '', 9)
        self.set_text_color(*MUTED)
        self.cell(self.width / 2, 5, _txt(self.subtitle), align='R', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*RULE)
        self.line(self.l_margin, 16, self.w - self.r_margin, 16)
        self.set_y(20)
        self.set_text_color(*GRAPHITE)

    def footer(self):
        self.set_y(-13)
        self.set_font('Helvetica', '', 7.5)
        self.set_text_color(*MUTED)
        self.cell(self.width * 0.8, 4, _txt(t(self.lang, "2D video measurement. Not a medical diagnosis; comfort and "
                                                         "pain-free riding come first.")))
        self.cell(self.width * 0.2, 4, f"{self.page_no()}/{{nb}}", align='R')

    def heading(self, title):
        self.heading_no += 1
        if self.get_y() > self.h - 45:
            self.add_page()
        self.ln(3)
        self.set_font('Helvetica', 'B', 11.5)
        self.set_text_color(*COBALT)
        self.cell(9, 7, f"{self.heading_no}")
        self.set_text_color(*GRAPHITE)
        self.cell(0, 7, _txt(title), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def para(self, text, size=9.5, color=GRAPHITE, style=''):
        self.set_font('Helvetica', style, size)
        self.set_text_color(*color)
        self.set_x(self.l_margin + 9)
        self.multi_cell(self.width - 9, size * 0.53, _txt(text), align='L', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*GRAPHITE)

    def bullets(self, lines, numbered=False):
        for i, line in enumerate(lines, 1):
            self.set_font('Helvetica', 'B' if numbered else '', 9.5)
            self.set_x(self.l_margin + 9)
            self.cell(6, 5, f"{i}." if numbered else "-")
            self.set_font('Helvetica', '', 9.5)
            self.multi_cell(self.width - 15, 5, _txt(line), align='L', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(0.8)

    def key_values(self, rows):
        x0, kw = self.l_margin + 9, 52
        for label, value in rows:
            self.set_x(x0)
            self.set_font('Helvetica', '', 9)
            self.set_text_color(*MUTED)
            self.cell(kw, 5, _txt(label))
            self.set_text_color(*GRAPHITE)
            self.multi_cell(self.width - 9 - kw, 5, _txt(value), align='L', new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def _title_block(pdf, result, b, T):
    pdf.set_font('Helvetica', 'B', 18)
    pdf.cell(0, 9, _txt(T("Bike fit finding report")), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    q = (b or {}).get('question') or {}
    bits = [q.get('rider') or (result.get('rider') or {}).get('name'), result.get('profile_name')]
    if result.get('score') is not None:
        bits.append(T("Fit score {s}/100", s=result['score']))
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(*MUTED)
    pdf.cell(0, 6, _txt(', '.join(x for x in bits if x)), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    sm = (b or {}).get('summary')
    if sm:
        tone = {'ok': TONE['ok'], 'retest': TONE['watch'], 'adjust': TONE['fix']}.get(sm['verdict'], MUTED)
        pdf.ln(1)
        pdf.set_font('Helvetica', 'B', 11)
        pdf.set_text_color(*tone)
        pdf.multi_cell(0, 6, _txt(sm['text']), align='L', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(*GRAPHITE)


def _findings_table(pdf, findings, T):
    cols = [(T("Reading"), 36), (T("Value ± 95 %"), 28), (T("Target"), 22), (T("Rating"), 24),
            (T("Certainty"), 30), (T("Evidence"), 30)]
    x0 = pdf.l_margin + 9
    scale = (pdf.width - 9) / sum(w for _, w in cols)
    cols = [(h, w * scale) for h, w in cols]
    pdf.set_x(x0)
    pdf.set_font('Helvetica', 'B', 8.5)
    pdf.set_fill_color(*TINT)
    for head, w in cols:
        pdf.cell(w, 7, _txt(head), fill=True)
    pdf.ln()
    pdf.set_draw_color(*RULE)
    for f in findings:
        pdf.set_x(x0)
        lo, hi = f['target']
        val = f"{f['value']:.1f}°" + (f" ± {f['u']:.1f}" if f.get('u') is not None else "")
        cells = [
            (f['short'], GRAPHITE, ''),
            (val, GRAPHITE, 'B'),
            (f"{lo:g}–{hi:g}°", MUTED, ''),
            (f['status_label'], TONE[f['status']], 'B'),
            (T(CERTAINTY_SHORT[f['certainty']]), TONE[f['certainty']], ''),
            (T(EVIDENCE_SHORT[f['evidence']]) + (f" [{', '.join(map(str, f['refs']))}]" if f['refs'] else ''),
             MUTED, ''),
        ]
        for (text, color, style), (_, w) in zip(cells, cols):
            pdf.set_font('Helvetica', style, 8.5)
            pdf.set_text_color(*color)
            pdf.cell(w, 6.5, _txt(text))
        pdf.ln()
        pdf.line(x0, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.set_text_color(*GRAPHITE)


def _images(pdf, snapshot_paths, T):
    """Key frames as an appendix, two per row, each row kept on one page."""
    order = [k for k in ('bdc', 'tdc', 'front', 'rear', 'photo', 'posture') if k in snapshot_paths]
    if not order:
        return
    x0 = pdf.l_margin + 9
    w = (pdf.width - 9 - 4) / 2
    bottom = pdf.h - pdf.b_margin

    def height(path, width):
        img = cv2.imread(path)
        return width * img.shape[0] / img.shape[1] if img is not None else width * 0.75

    # The posture panel is a chart with small text, so it gets a full-width row of its own
    photos = [k for k in order if k != 'posture']
    groups = [photos[i:i + 2] for i in range(0, len(photos), 2)] + [['posture']] * ('posture' in order)
    rows = []
    for row in groups:
        full = row == ['posture']
        rw = 2 * w + 4 if full else w
        rw *= min(1.0, (130 if full else 85) / max(height(snapshot_paths[k], rw) for k in row))
        rows.append((row, rw, max(height(snapshot_paths[k], rw) for k in row)))
    if pdf.get_y() + 14 + rows[0][2] > bottom:
        pdf.add_page()
    pdf.heading(T("Appendix: key frames"))
    y = pdf.get_y()
    for row, rw, rh in rows:
        if y + rh > bottom:
            pdf.add_page()
            y = pdf.get_y()
        for col, k in enumerate(row):
            pdf.image(snapshot_paths[k], x=x0 + col * (rw + 4), y=y, w=rw)
        y += rh + 3
    pdf.set_y(y)


def _guide_lines(result, T):
    """What each measured angle means (how it is measured, low and high readings, what to change)."""
    lines = []
    for f in ((result.get('befund') or {}).get('findings') or []):
        g = f.get('guide')
        if g:
            lines.append(T("{name}, {v:.0f}° (target {lo:g}–{hi:g}°). {how} If the value is low: {low} If the value is "
                           "high: {high} What to change: {change}", name=f['short'], v=f['value'], lo=f['target'][0],
                           hi=f['target'][1], **g))
    an = (result.get('calc') or {}).get('ankle') or {}
    if an.get('bdc') is not None and an.get('guide'):
        lines.append(T("Ankle, {v:+.0f}° at the bottom (typical +5 to +15°). {how} If the value is low: {low} If the "
                       "value is high: {high} What to change: {change}", v=an['bdc'], **an['guide']))
    return lines


def _posture_lines(result, T):
    post = result.get('posture') or {}
    lines = []
    if post.get('available'):
        lines.append(T("{label}: back curve {r:.1f}% of back length, rounded in {p:.0f}% of frames",
                       label=T(post['label']), r=post['roundness'], p=post['rounded_share'] * 100))
    for c in (result.get('posture_check') or {}).get('checks') or []:
        lines.append(f"{c['label']}: {c['value']} - {c['detail']}")
    return lines


def _calc_lines(result, T):
    """Fit calculations in plain sentences: crank, contact points, saddle, ankle, aero."""
    calc = result.get('calc') or {}
    crank, co = calc.get('crank') or {}, calc.get('coords') or {}
    an, ae = calc.get('ankle') or {}, calc.get('aero') or {}
    lines = []
    if crank.get('suggest_mm'):
        s = crank['suggest']
        lines.append(T("Crank length: {c:g} mm instead of {now:g} mm, with the saddle {dh:+.0f} mm, is predicted to "
                       "give a {hip:.0f}° hip angle and {kf:.0f}° knee bend at the top.", c=crank['suggest_mm'],
                       now=crank['current_mm'], dh=s['saddle_mm'], hip=s['hip_closed'], kf=s['knee_flex']))
    if crank.get('tibia_rule_mm'):
        lines.append(T("Crank length by tibia length (41 %, Martin & Spirduso 2001, for peak power): {c:.0f} mm.",
                       c=crank['tibia_rule_mm']))
    if co.get('hip_x') is not None:
        lines.append(T("Hip joint {x:.0f} mm behind and {y:.0f} mm above the bottom bracket.",
                       x=-co['hip_x'], y=co['hip_y']))
    if co.get('hand_x') is not None:
        drop = co['hip_to_hand_drop']
        lines.append(T("Hands {x:.0f} mm ahead of the hip, {d:.0f} mm below it (drop).", x=co['hip_to_hand_x'], d=drop)
                     if drop >= 0 else
                     T("Hands {x:.0f} mm ahead of the hip, {d:.0f} mm above it.", x=co['hip_to_hand_x'], d=-drop))
    if co.get('saddle_target_mm'):
        lines.append(T("Saddle height (BB to saddle top): now {now:.0f} mm, target {tgt:.0f} mm.",
                       now=co['saddle_now_mm'], tgt=co['saddle_target_mm']))
        if abs(co['saddle_target_mm'] - co['saddle_now_mm']) > 5:
            lines.append(T("Reach it in 3–5 mm steps."))
    if co.get('lemond_mm'):
        lines.append(T("Inseam formulas: LeMond {l:.0f} mm, Hamley {h:.0f} mm (BB to saddle top). Static starting "
                       "points only.", l=co['lemond_mm'], h=co['hamley_mm']))
    if an.get('bdc') is not None:
        lines.append(T("Ankle at the bottom of the stroke: {b:+.0f}° (+ = toe down), range {r:.0f}° over the stroke.",
                       b=an['bdc'], r=an['range']))
    if ae.get('area_m2'):
        lines.append(T("Aero estimate: frontal area {a:.2f} m², about {p:.0f} W of air drag at {v:.0f} km/h; 5° lower "
                       "torso saves about {s:.0f} W. Rough estimate (Heil 2001, assumed Cd 0.7).",
                       a=ae['area_m2'], p=ae['power_w'], v=ae['speed_kmh'], s=ae['saving_w']))
    return lines


def generate_fit_report(result, snapshot_paths, output_path=None, coach_text=None, rider_name="", lang='en'):
    """
    Build the finding report as PDF bytes (also written to output_path if given).
    coach_text is accepted for older callers; the report's own assessment replaces it.
    """
    T = lambda text, **kw: t(lang, text, **kw)  # noqa: E731
    b = result.get('befund')
    created = result.get('created')
    try:
        when = datetime.fromisoformat(created) if created else datetime.now()
    except ValueError:
        when = datetime.now()
    pdf = _Doc(lang, T("Bike fit finding report"),
               f"{when:%d.%m.%Y}" + (f"  ·  {result['id']}" if result.get('id') else ''))
    pdf.alias_nb_pages()
    pdf.add_page()
    if rider_name and b:
        b = dict(b, question=dict(b['question'], rider=rider_name))
    _title_block(pdf, result, b, T)

    if b:
        pdf.heading(T("Question"))
        q = b['question']
        rows = [(T("Riding style"), q['profile'])]
        if q.get('goal'):
            rows.append((T("Goal"), q['goal']))
        if q.get('flexibility'):
            rows.append((T("Flexibility"), q['flexibility']))
        rows.append((T("Complaints"), ', '.join(q['complaints']) if q['complaints'] else T("none reported")))
        pdf.key_values(rows)

        pdf.heading(T("Method"))
        pdf.key_values([(r['label'], r['value']) for r in b['method']['rows']])

        pdf.heading(T("Findings"))
        _findings_table(pdf, b['findings'], T)
        if b.get('estimate_profile'):
            pdf.ln(1)
            pdf.para(T("No published ranges exist for this riding style; all targets are estimates."), size=8.5,
                     color=MUTED, style='I')

    if b:
        pdf.heading(T("Assessment"))
        pdf.bullets(b['assessment'] or [T("No side-view angles could be measured.")])

    plan = (b or {}).get('plan') or [{'title': r['title'], 'detail': r['detail']}
                                     for r in result.get('recommendations') or []]
    pdf.heading(T("Plan"))
    if plan:
        pdf.bullets([f"{p['title']}: {p['detail']}" for p in plan], numbered=True)
    else:
        pdf.para(T("Nothing to change for this riding style. If you ride comfortably, leave the position as it is."))

    extra = _calc_lines(result, T)
    if extra:
        pdf.heading(T("Fit calculations"))
        pdf.bullets(extra)
    guide = _guide_lines(result, T)
    if guide:
        pdf.heading(T("The angles explained"))
        pdf.bullets(guide)
    post = _posture_lines(result, T)
    if post:
        pdf.heading(T("Back & posture"))
        pdf.bullets(post)

    if b:
        pdf.heading(T("Follow-up"))
        pdf.bullets(b['followup'])
    if result.get('warnings'):
        pdf.heading(T("Capture quality notes"))
        pdf.bullets(result['warnings'])

    _images(pdf, snapshot_paths, T)

    if b and b['references']:
        pdf.heading(T("References"))
        for r in b['references']:
            pdf.set_x(pdf.l_margin + 9)
            pdf.set_font('Helvetica', 'B', 8.5)
            pdf.cell(8, 4.6, f"[{r['n']}]")
            pdf.set_font('Helvetica', '', 8.5)
            pdf.multi_cell(pdf.width - 17, 4.6, _txt(f"{r['short']} ({r['level_label']})" +
                                                     (f"  {r['url']}" if r.get('url') else '')),
                           align='L', new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    data = bytes(pdf.output())
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, 'wb') as fh:
            fh.write(data)
    return data
