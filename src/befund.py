"""
The fit as a structured finding report ("Befund"): question, method, findings, assessment,
plan, follow-up and references, the way a lab writes up a measurement.

build() turns a scored result into a JSON-friendly dict that the web studio and the PDF both
render, so the two always say the same thing.
"""
import math

from src import evidence
from src import fit_profiles as fp
from src.i18n import t

MODE_LABEL = {'video': "Side-view video", 'image': "Single photo"}
GRADE_LABEL = {'good': "good quality", 'fair': "fair quality", 'poor': "poor quality"}
STATUS_LABEL = {'ok': "In range", 'watch': "Borderline", 'fix': "Adjust", 'na': "n/a"}


def _question(res, loc, lang):
    rider = res.get('rider') or {}
    prof = loc['profiles'][res['profile']]
    pains = [loc['pains'][p] for p in rider.get('pains') or () if p in loc['pains']]
    flex = loc['flexibility'].get(rider.get('flexibility') or 'average', {}).get('label')
    return {
        'rider': rider.get('name') or '',
        'profile': prof['name'],
        'goal': prof.get('blurb') or '',
        'flexibility': flex,
        'complaints': pains,
        'text': t(lang, "Position check for {p}. Complaints: {c}.", p=prof['name'],
                  c=', '.join(pains) if pains else t(lang, "none reported")),
    }


def _method(res, lab, validation, lang):
    q = res.get('quality') or {}
    bio = res.get('biomech') or {}
    rows = [(t(lang, "Recording"), t(lang, MODE_LABEL.get(res.get('mode'), res.get('mode') or '')))]
    if res.get('backend_name'):
        rows.append((t(lang, "Pose model"), res['backend_name']))
    if q.get('duration_s'):
        rows.append((t(lang, "Duration"), t(lang, "{s:.1f} s, {n} frames", s=q['duration_s'],
                                            n=q.get('frames_analysed') or 0)))
    if bio.get('cycles_detected'):
        rows.append((t(lang, "Pedal strokes modelled"), str(bio['cycles_detected'])))
    if bio.get('cadence_rpm'):
        rows.append((t(lang, "Cadence"), t(lang, "{c:.0f} rpm", c=bio['cadence_rpm'])))
    if bio.get('scale_label'):
        rows.append((t(lang, "Scale from"), bio['scale_label']))
    tr = res.get('training') or {}
    ts = tr.get('summary') or {}
    if ts:
        parts = []
        if ts.get('power_avg') is not None:
            parts.append(t(lang, "{p:.0f} W", p=ts['power_avg']))
        if ts.get('cadence_avg') is not None:
            parts.append(t(lang, "{c:.0f} rpm", c=ts['cadence_avg']))
        if ts.get('heart_rate_avg') is not None:
            parts.append(t(lang, "heart rate {h:.0f}", h=ts['heart_rate_avg']))
        if parts:
            rows.append((t(lang, "Load during the clip"), ', '.join(parts) + ' ' + t(lang, "(training file)")))
    fat = res.get('fatigue')
    if fat and len(fat.get('windows') or []) >= 2:
        a, b = fat['windows'][0], fat['windows'][-1]
        mm = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"  # noqa: E731
        rows.append((t(lang, "Fatigue comparison"), t(lang, "{a1}–{a2} against {b1}–{b2} of a {c} min clip",
                                                      a1=mm(a['from_s']), a2=mm(a['to_s']), b1=mm(b['from_s']),
                                                      b2=mm(b['to_s']), c=mm(fat.get('clip_s') or b['to_s']))))
    filt = q.get('filter') or {}
    if filt.get('method') == 'butterworth' and filt.get('cutoff_hz'):
        rows.append((t(lang, "Smoothing"), t(lang, "Zero-phase Butterworth low-pass at {f:.1f} Hz (Winter's residual "
                                                   "analysis, at least four harmonics of the cadence)",
                                             f=filt['cutoff_hz'])))
    elif filt.get('method') == 'savgol':
        rows.append((t(lang, "Smoothing"), t(lang, "Savitzky-Golay, 0.12 s window")))
    if q.get('grade'):
        rows.append((t(lang, "Capture quality"), t(lang, GRADE_LABEL.get(q['grade'], q['grade']))))
    sources = {v['source'] for v in lab.values() if v.get('source')}
    if 'repeatability' in sources and (validation or {}).get('scope') == 'method':
        unc = t(lang, "95 % interval from this fit's stroke model, widened to ±1.96 SEM from the validation study "
                      "over several riders where that is larger.")
    elif 'repeatability' in sources:
        unc = t(lang, "95 % interval from this fit's stroke model, widened to ±1.96 SEM from your repeatability "
                      "study where that is larger.")
    elif sources:
        unc = t(lang, "95 % interval from this fit's stroke model (bootstrap over pedal strokes). No "
                      "repeatability study yet, so re-filming scatter is not included.")
    else:
        unc = t(lang, "A single photo has no stroke model, so no uncertainty can be given.")
    rows.append((t(lang, "Uncertainty"), unc))
    return {'rows': [{'label': a, 'value': b} for a, b in rows], 'validated': bool(validation)}


def _findings(res, lab, loc, refs_used, lang):
    out = []
    for k, meta in loc['metrics'].items():
        v = (res.get('metrics') or {}).get(k)
        if not v or k not in (res.get('ranges') or {}):
            continue
        lo, hi = res['ranges'][k]
        lb = lab.get(k) or {}
        ev = lb.get('evidence') or {'level': 'estimate', 'refs': []}
        nums = []
        for r in ev['refs']:
            if r not in refs_used:
                refs_used.append(r)
            nums.append(refs_used.index(r) + 1)
        status = (res.get('statuses') or {}).get(k, 'na')
        out.append({
            'key': k, 'label': meta['label'], 'short': meta['short'],
            'value': v, 'interval': [lb['lo'], lb['hi']] if lb.get('lo') is not None else None,
            'u': lb.get('u'), 'target': [lo, hi],
            'status': status, 'status_label': t(lang, STATUS_LABEL[status]),
            'certainty': lb.get('certainty', 'unknown'),
            'certainty_label': lb.get('certainty_label') or t(lang, evidence.CERTAINTY_LABEL['unknown']),
            'evidence': ev['level'], 'evidence_label': t(lang, evidence.LEVEL_LABEL[ev['level']]),
            'refs': nums, 'guide': loc['guide'].get(k),
        })
    return out


def _assessment(res, findings, lang):
    lines = []
    if not findings:
        return lines
    sure_in = [f for f in findings if f['certainty'] == 'sure_in']
    sure_out = [f for f in findings if f['certainty'] == 'sure_out']
    unsure = [f for f in findings if f['certainty'] == 'uncertain']
    if any(f['certainty'] != 'unknown' for f in findings):
        lines.append(t(lang, "{a} of {n} readings are clearly in range, {b} clearly outside, {c} too close to a "
                             "limit to call.", a=len(sure_in), n=len(findings), b=len(sure_out), c=len(unsure)))
    for f in sure_out:
        lo, hi = f['target']
        side = t(lang, "below") if f['value'] < lo else t(lang, "above")
        lines.append(t(lang, "{m} is clearly {side} the target: {v:.1f}° (±{u:.1f}°), target {lo:g}–{hi:g}°.",
                       m=f['short'], side=side, v=f['value'], u=f['u'] or 0, lo=lo, hi=hi))
    for f in unsure:
        lines.append(t(lang, "{m}: {v:.1f}° is within the measurement uncertainty (±{u:.1f}°) of a limit. Film again "
                             "before changing anything for this reading.", m=f['short'], v=f['value'], u=f['u'] or 0))
    for f in findings:
        if f['evidence'] == 'estimate' and f['status'] in ('watch', 'fix'):
            lines.append(t(lang, "The target range for {m} is an estimate without a published source. Only act on it "
                                 "if you have complaints.", m=f['short']))
    check = (res.get('training') or {}).get('cadence_check')
    if check and not check.get('ok'):
        lines.append(t(lang, "Cadence from the video ({v:.0f} rpm) and from the training file ({f:.0f} rpm) differ. Check "
                             "the time alignment of the training data.", v=check['video_rpm'], f=check['fit_rpm']))
    if (res.get('quality') or {}).get('grade') == 'poor':
        lines.append(t(lang, "Capture quality is poor, so this finding is only a rough orientation."))
    return lines


def _summary(findings, lang):
    """One verdict for the whole fit, from the certainty of each reading (not from the score)."""
    count = {c: sum(f['certainty'] == c for f in findings) for c in ('sure_in', 'sure_out', 'uncertain', 'unknown')}
    out = [f['short'] for f in findings if f['certainty'] == 'sure_out']
    unsure = [f['short'] for f in findings if f['certainty'] == 'uncertain']
    if not findings:
        verdict, text = 'none', t(lang, "No readings to assess")
    elif out:
        verdict = 'adjust'
        text = t(lang, "{n} outside the target: {m}", n=len(out), m=', '.join(out))
    elif unsure:
        verdict = 'retest'
        text = t(lang, "In range, {n} at a limit: film again before changing {m}", n=len(unsure), m=', '.join(unsure))
    elif count['unknown'] == len(findings):
        verdict, text = 'unknown', t(lang, "Single photo: readings without uncertainty")
    else:
        verdict, text = 'ok', t(lang, "All readings clearly in range")
    return dict(count, verdict=verdict, text=text, total=len(findings))


def _fatigue(res, validation, loc, lang):
    """Start-vs-end comparison of a long clip, each change judged against measurement noise."""
    fat = res.get('fatigue')
    if not fat or len(fat.get('windows') or []) < 2:
        return None
    a, b = fat['windows'][0], fat['windows'][-1]
    vm = (validation or {}).get('metrics') or {}
    rows = []
    for k, meta in loc['metrics'].items():
        va, vb = a['metrics'].get(k), b['metrics'].get(k)
        if not va or not vb:
            continue
        d = vb - va
        mdc = (vm.get(k) or {}).get('mdc95')
        ca, cb = a['ci'].get(k), b['ci'].get(k)
        if mdc:
            limit, source = mdc, 'mdc'
        elif ca and cb:
            limit, source = math.hypot((ca[1] - ca[0]) / 2, (cb[1] - cb[0]) / 2), 'ci'
        else:
            limit, source = None, None
        rows.append({'key': k, 'label': meta['short'], 'start': va, 'end': vb, 'delta': d, 'unit': '°',
                     'limit': limit, 'source': source, 'real': None if limit is None else abs(d) > limit})
    for key, label, unit in (('roundness', t(lang, "Back curve"), '%'), ('cadence_rpm', t(lang, "Cadence"), 'rpm'),
                             ('hip_rock_mm', t(lang, "Pelvic rock"), 'mm')):
        if a.get(key) is not None and b.get(key) is not None:
            rows.append({'key': key, 'label': label, 'start': a[key], 'end': b[key], 'delta': b[key] - a[key],
                         'unit': unit, 'limit': None, 'source': None, 'real': None})
    clock = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"  # noqa: E731
    lines = []
    for r in rows:
        if r['real']:
            lines.append(t(lang, "Towards the end, {m} changes by {d:+.1f}° ({a:.1f}° to {b:.1f}°), more than measurement "
                                 "noise.", m=r['label'], d=r['delta'], a=r['start'], b=r['end']))
    if not lines and any(r['real'] is False for r in rows):
        lines.append(t(lang, "Position holds: no angle changes from the start to the end of the clip beyond measurement "
                             "noise."))
    rb = next((r for r in rows if r['key'] == 'roundness'), None)
    if rb and rb['delta'] >= 1.5:
        lines.append(t(lang, "The back rounds more towards the end ({a:.1f} % to {b:.1f} % of back length).",
                       a=rb['start'], b=rb['end']))
    return {
        'start': {'from': clock(a['from_s']), 'to': clock(a['to_s'])},
        'end': {'from': clock(b['from_s']), 'to': clock(b['to_s'])},
        'clip': clock(fat.get('clip_s') or b['to_s']),
        'rows': rows, 'assessment': lines,
    }


def _plan(res):
    return [{'title': r['title'], 'detail': r['detail']} for r in res.get('recommendations') or []]


def _followup(res, validation, lang, cadence):
    lines = []
    mdc = ((validation or {}).get('metrics') or {}).get('knee_ext', {}).get('mdc95')
    if mdc and (validation or {}).get('scope') == 'method':
        lines.append(t(lang, "After a change, film again. Changes in knee extension below {m:.1f}° cannot be told apart "
                             "from measurement noise (MDC95 from the validation study).", m=mdc))
    elif mdc:
        lines.append(t(lang, "After a change, film again. Changes in knee extension below {m:.1f}° cannot be told apart "
                             "from measurement noise (MDC95 from your repeatability study).", m=mdc))
    else:
        lines.append(t(lang, "For a reliable before/after comparison, film three clips without changing the bike "
                             "(set the camera up again in between) and save them as a repeatability study."))
    lines.append(t(lang, "Re-test after a few rides with the new setting: same camera position, same bike on the same "
                         "trainer, steady {lo}–{hi} rpm.", lo=cadence[0], hi=cadence[1]))
    return lines


def build(res, validation=None, lang='en', cadence=(80, 95)):
    """Structured finding report for a scored side-view video or photo result (None for other modes)."""
    if res.get('mode') not in ('video', 'image') or not res.get('profile'):
        return None
    loc = fp.localized(lang)
    profile = fp.PROFILES[res['profile']]
    lab = evidence.assess(res, profile, validation, lang,
                          fp.PROFILES[evidence.STUDY_PROFILE]['ranges'])
    refs_used = []
    findings = _findings(res, lab, loc, refs_used, lang)
    if (validation or {}).get('metrics') and 'weir' not in refs_used:
        refs_used.append('weir')
    all_refs = {r['id']: r for r in evidence.references(lang)}
    return {
        'question': _question(res, loc, lang),
        'method': _method(res, lab, validation, lang),
        'findings': findings,
        'summary': _summary(findings, lang),
        'fatigue': _fatigue(res, validation, loc, lang),
        'assessment': _assessment(res, findings, lang),
        'plan': _plan(res),
        'followup': _followup(res, validation, lang, cadence),
        'references': [dict(all_refs[r], n=i + 1) for i, r in enumerate(refs_used)],
        'estimate_profile': bool(profile.get('estimate')),
    }
