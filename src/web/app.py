"""
BikeFit Studio: web application backend (FastAPI).

Analysis runs as a background job so the UI can show real progress. Every
finished analysis is saved as a *session* under output/sessions/<id>/ so riders
can reopen past fits and compare them.
"""
import base64
import hmac
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import List, Optional

import cv2
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src import coach, engine, fitcalc, fit_profiles as fp, pose_backends as pb, report, sharecard, video_export  # noqa: E402
from src.i18n import norm as norm_lang, t  # noqa: E402
from src import config, history, schema, setups, training, validation  # noqa: E402

VERSION = "4.0.0"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
STATIC_DIR = os.path.join(os.path.dirname(__file__), 'static')
SAMPLES_DIR = os.path.join(ROOT, 'assets', 'examples')
DEMO_DIR = os.path.join(ROOT, 'assets', 'demo')
SESSIONS_DIR = os.path.join(config.data_dir(), 'sessions')
DEMO_ID = 'demo'

VIDEO_EXT = ('.mp4', '.mov', '.m4v', '.webm', '.avi', '.mkv')
IMAGE_EXT = ('.jpg', '.jpeg', '.png', '.webp')
MEDIA_TYPES = {'.mp4': 'video/mp4', '.m4v': 'video/mp4', '.mov': 'video/quicktime', '.webm': 'video/webm',
               '.avi': 'video/x-msvideo', '.mkv': 'video/x-matroska', '.jpg': 'image/jpeg',
               '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}

app = FastAPI(title="BikeFit Studio", version=VERSION)
os.makedirs(SESSIONS_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

OPEN_PATHS = ('/api/health',)


@app.middleware("http")
async def access_guard(request, call_next):
    """HTTP Basic auth when BIKEFIT_PASSWORD is set; the health check stays open for Docker."""
    creds = config.credentials()
    if creds and request.url.path not in OPEN_PATHS:
        header = request.headers.get('authorization', '')
        ok = False
        if header.lower().startswith('basic '):
            try:
                user, _, password = base64.b64decode(header[6:]).decode('utf-8').partition(':')
                ok = (hmac.compare_digest(user.encode(), creds[0].encode())
                      & hmac.compare_digest(password.encode(), creds[1].encode()))
            except (ValueError, UnicodeDecodeError):
                ok = False
        if not ok:
            return Response(status_code=401, headers={'WWW-Authenticate': 'Basic realm="BikeFit"'})
    return await call_next(request)


@app.get("/api/health")
def health():
    """Liveness for Docker and uptime monitors; reveals nothing about stored fits."""
    return {'status': 'ok', 'version': VERSION}


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _session_dir(sid):
    if sid == DEMO_ID:
        return DEMO_DIR
    if not sid or not all(c.isalnum() or c in '-_' for c in sid):
        raise HTTPException(404, "Fit not found")
    return os.path.join(SESSIONS_DIR, sid)


def _load(sid):
    path = os.path.join(_session_dir(sid), 'result.json')
    if not os.path.exists(path):
        raise HTTPException(404, "Fit not found")
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _save(sid, data):
    if sid == DEMO_ID:
        return
    path = os.path.join(_session_dir(sid), 'result.json')
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, separators=(',', ':'))
    os.replace(tmp, path)


def _media_path(sid, data):
    src = data.get('source') or {}
    if src.get('sample'):
        return os.path.join(SAMPLES_DIR, src['sample'])
    if src.get('file'):
        return os.path.join(_session_dir(sid), src['file'])
    return None


def _summary(data):
    return {
        'id': data['id'], 'created': data.get('created'), 'title': data.get('title'),
        'mode': data.get('mode'), 'profile': data.get('profile'), 'profile_name': data.get('profile_name'),
        'score': data.get('score'), 'rider_name': (data.get('rider') or {}).get('name'),
        'quality': (data.get('quality') or {}).get('grade'),
        'side': (data.get('extra') or {}).get('side'), 'parent': data.get('parent'),
        'bike': (data.get('rider') or {}).get('bike'),
        'backend': data.get('backend'),
        'thumb': f"/api/sessions/{data['id']}/snapshots/{next(iter(data.get('snapshots') or {}), 'none')}.jpg",
    }


RIDER_LIMITS = {
    'inseam_cm': (55, 110, "Enter an inseam between 55 and 110 cm."),
    'weight_kg': (30, 160, "Enter a weight between 30 and 160 kg."),
    'saddle_height_mm': (550, 950, "Enter a saddle height between 550 and 950 mm."),
    'seat_tube_deg': (65, 82, "Enter a seat-tube angle between 65 and 82°."),
}


def _rider_value(key, value):
    """A body or bike detail as a number within its limits; empty means "not given"."""
    if value is None or value == '':
        return None
    lo, hi, msg = RIDER_LIMITS[key]
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise HTTPException(400, msg)
    if not lo <= number <= hi:
        raise HTTPException(400, msg)
    return number


def _finalize(sid, res, source, title, rider, lang='en', parent=None):
    """Write snapshots to disk and turn the engine result into the stored session JSON."""
    sdir = _session_dir(sid)
    os.makedirs(os.path.join(sdir, 'snapshots'), exist_ok=True)
    snaps = {}
    for k, s in (res.get('snapshots') or {}).items():
        if s.get('jpg'):
            with open(os.path.join(sdir, 'snapshots', f'{k}.jpg'), 'wb') as f:
                f.write(s['jpg'])
            snaps[k] = {'title': s['title'], 'title_en': s['title'], 'url': f'/api/sessions/{sid}/snapshots/{k}.jpg'}
    res['snapshots'] = snaps
    res['rider'] = dict(res.get('rider') or {}, **rider)
    res.update({'id': sid, 'created': _now(), 'title': title, 'source': source, 'version': VERSION,
                'media_url': f'/api/sessions/{sid}/media'})
    if parent:
        res['parent'] = parent
    res['coach'] = {'text': coach.coach_notes(res['recommendations'], res['profile_name'], lang)}
    problems = schema.validate(res)
    if problems:  # stored anyway, so a schema slip never loses a fit; the log names the field
        print(f"[bikefit] fit {sid} does not match src/schema.py: {problems[:5]}", file=sys.stderr)
    return res


# --------------------------------------------------------------------------- #
# Background jobs
# --------------------------------------------------------------------------- #
JOBS = {}
JOBS_LOCK = threading.Lock()
WORKER = threading.Semaphore(1)  # one analysis at a time keeps the machine responsive


def _set_job(jid, **kw):
    with JOBS_LOCK:
        JOBS[jid].update(kw, updated=time.time())


def _run_job(jid, sid, media_path, media_type, params, source, title, rider, parent=None):
    with WORKER:
        _set_job(jid, status='running', stage='detect', progress=0.02, message='Starting')
        try:
            def cb(frac, msg, stage='track'):
                _set_job(jid, progress=round(float(frac), 3), message=msg, stage=stage)

            view = params.pop('view', 'side')
            analysis = params.pop('analysis', 'standard')
            if media_type == 'video' and view in ('front', 'rear'):
                res = engine.analyze_frontal(media_path, view=view, progress_cb=cb, **params)
            elif media_type == 'video' and analysis == 'fatigue':
                res = engine.analyze_fatigue(media_path, progress_cb=cb, rider=rider, **params)
            elif media_type == 'video':
                res = engine.analyze_video(media_path, progress_cb=cb, rider=rider, **params)
            else:
                params = {k: v for k, v in params.items()
                          if k in ('profile_key', 'backend', 'flexibility', 'pains', 'lang')}
                res = engine.analyze_image(media_path, **params)
            res = _finalize(sid, res, source, title, rider, params.get('lang', 'en'), parent)
            _save(sid, res)
            _set_job(jid, status='done', progress=1.0, stage='done', message='Done', session_id=sid)
        except engine.AnalysisError as e:
            _set_job(jid, status='error', error=str(e))
            shutil.rmtree(_session_dir(sid), ignore_errors=True)
        except Exception as e:  # pragma: no cover - surfaced to the UI
            import traceback
            traceback.print_exc()
            _set_job(jid, status='error', error=f"Analysis stopped unexpectedly ({e}). Try another clip, "
                                                 "or export it as MP4 (H.264).")
            shutil.rmtree(_session_dir(sid), ignore_errors=True)


# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #
@app.get("/", response_class=HTMLResponse)
async def serve_index():
    with open(os.path.join(STATIC_DIR, "index.html"), "r", encoding="utf-8") as f:
        return HTMLResponse(f.read(), headers={'Cache-Control': 'no-cache'})


@app.get("/api/config")
def get_config(lang: str = 'en'):
    loc = fp.localized(norm_lang(lang))
    samples = []
    for folder, kind, exts in (('videos', 'video', VIDEO_EXT), ('images', 'image', IMAGE_EXT)):
        d = os.path.join(SAMPLES_DIR, folder)
        if os.path.isdir(d):
            for fname in sorted(os.listdir(d)):
                if fname.lower().endswith(exts):
                    samples.append({'id': f'{folder}/{fname}', 'type': kind, 'name': fname,
                                    'url': f'/api/samples/{folder}/{fname}'})
    return {
        'version': VERSION,
        'profiles': loc['profiles'],
        'default_profile': fp.DEFAULT_PROFILE,
        'metrics': loc['metrics'],
        'flexibility': loc['flexibility'],
        'pains': loc['pains'],
        'validation': validation.load(),
        'cadence_range': [engine.CADENCE_LOW, engine.CADENCE_HIGH],
        'backends': pb.BACKENDS,
        'available_backends': pb.available(),
        'samples': samples,
        'demo_available': os.path.exists(os.path.join(DEMO_DIR, 'result.json')),
    }


@app.get("/api/samples/{folder}/{filename}")
def get_sample_media(folder: str, filename: str):
    path = os.path.abspath(os.path.join(SAMPLES_DIR, folder, filename))
    if not path.startswith(SAMPLES_DIR + os.sep) or not os.path.isfile(path):
        raise HTTPException(404, "Sample not found")
    ext = os.path.splitext(filename)[1].lower()
    return FileResponse(path, media_type=MEDIA_TYPES.get(ext, 'application/octet-stream'))


@app.get("/models/pose_landmarker.task")
def get_pose_model():
    """Bundled MediaPipe model, reused by the in-browser live camera check."""
    if not os.path.exists(pb.MP_MODEL):
        raise HTTPException(404, "Model not bundled")
    return FileResponse(pb.MP_MODEL, media_type='application/octet-stream',
                        headers={'Cache-Control': 'public, max-age=604800'})


@app.post("/api/jobs")
async def create_job(
    file: Optional[UploadFile] = File(None),
    sample_id: Optional[str] = Form(None),
    profile: str = Form(fp.DEFAULT_PROFILE),
    backend: str = Form("auto"),
    crank_mm: float = Form(172.5),
    rider_height: Optional[float] = Form(None),
    rider_name: Optional[str] = Form(""),
    bike_name: Optional[str] = Form(""),
    media_mtime: Optional[float] = Form(None),
    flexibility: str = Form("average"),
    pains: Optional[str] = Form(""),
    view: str = Form("side"),
    analysis: str = Form("standard"),
    lang: str = Form("en"),
    inseam_cm: Optional[float] = Form(None),
    weight_kg: Optional[float] = Form(None),
    saddle_height_mm: Optional[float] = Form(None),
    seat_tube_deg: Optional[float] = Form(None),
    parent_id: Optional[str] = Form(None),
    adjustment: Optional[str] = Form(""),
):
    lang = norm_lang(lang)
    if view not in ('side', 'front', 'rear'):
        raise HTTPException(400, "Choose the side, front or rear view.")
    if analysis not in ('standard', 'fatigue'):
        raise HTTPException(400, "Choose the standard or the fatigue analysis.")
    if profile not in fp.PROFILES:
        raise HTTPException(400, f"Unknown riding style '{profile}'")
    if flexibility not in fp.FLEXIBILITY:
        flexibility = 'average'
    pain_list = [p for p in (pains or '').split(',') if p in fp.PAINS]
    if rider_height is not None and not (100 <= rider_height <= 230):
        raise HTTPException(400, "Enter a height between 100 and 230 cm.")
    if not (150 <= crank_mm <= 185):
        raise HTTPException(400, "Enter a crank length between 150 and 185 mm.")
    details = {k: _rider_value(k, v) for k, v in (('inseam_cm', inseam_cm), ('weight_kg', weight_kg),
                                                  ('saddle_height_mm', saddle_height_mm),
                                                  ('seat_tube_deg', seat_tube_deg))}
    parent = None
    if parent_id:
        try:
            pdata = _load(parent_id)
            parent = {'id': parent_id, 'adjustment': (adjustment or '').strip()[:200],
                      'created': pdata.get('created')}
        except HTTPException:
            parent = None

    sid = datetime.now().strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:6]
    sdir = _session_dir(sid)
    os.makedirs(sdir, exist_ok=True)

    if file and file.filename:
        ext = os.path.splitext(file.filename)[1].lower() or '.mp4'
        if ext not in VIDEO_EXT + IMAGE_EXT:
            shutil.rmtree(sdir, ignore_errors=True)
            raise HTTPException(400, "Upload a video (MP4, MOV, WebM) or a photo (JPG, PNG, WebP).")
        media_type = 'image' if ext in IMAGE_EXT else 'video'
        fname = f'source{ext}'
        with open(os.path.join(sdir, fname), 'wb') as out:
            shutil.copyfileobj(file.file, out)
        source = {'file': fname, 'name': file.filename, 'type': media_type}
        if media_mtime:
            source['mtime_ms'] = media_mtime
        media_path = os.path.join(sdir, fname)
        title = os.path.splitext(file.filename)[0][:60]
    elif sample_id:
        path = os.path.abspath(os.path.join(SAMPLES_DIR, sample_id))
        if not path.startswith(SAMPLES_DIR + os.sep) or not os.path.isfile(path):
            shutil.rmtree(sdir, ignore_errors=True)
            raise HTTPException(404, "Sample not found")
        media_type = 'image' if path.lower().endswith(IMAGE_EXT) else 'video'
        source = {'sample': sample_id, 'name': os.path.basename(path), 'type': media_type}
        media_path = path
        title = f"Sample · {os.path.basename(path)}"
    else:
        shutil.rmtree(sdir, ignore_errors=True)
        raise HTTPException(400, "Choose a video or photo to analyse.")

    if analysis == 'fatigue' and (media_type == 'image' or view != 'side'):
        shutil.rmtree(sdir, ignore_errors=True)
        raise HTTPException(400, "The fatigue analysis needs a side-view video.")
    if view != 'side' and media_type == 'image':
        shutil.rmtree(sdir, ignore_errors=True)
        raise HTTPException(400, "Front and rear analysis needs a video, not a photo.")
    params = dict(profile_key=profile, backend=backend, crank_mm=crank_mm, rider_height_cm=rider_height,
                  flexibility=flexibility, pains=pain_list, view=view, lang=lang, analysis=analysis)
    rider = {'name': (rider_name or '').strip()[:60], 'bike': (bike_name or '').strip()[:60],
             'height_cm': rider_height, 'crank_mm': crank_mm, **details}
    jid = uuid.uuid4().hex
    with JOBS_LOCK:
        JOBS[jid] = {'id': jid, 'status': 'queued', 'progress': 0.0, 'stage': 'upload',
                     'message': 'Queued', 'session_id': None, 'error': None, 'created': time.time()}
    threading.Thread(target=_run_job, args=(jid, sid, media_path, media_type, params, source, title, rider, parent),
                     daemon=True).start()
    return {'job_id': jid}


@app.get("/api/jobs/{jid}")
def get_job(jid: str):
    with JOBS_LOCK:
        job = JOBS.get(jid)
        if not job:
            raise HTTPException(404, "Job not found")
        return dict(job)


@app.get("/api/sessions")
def list_sessions():
    out = []
    for sid in sorted(os.listdir(SESSIONS_DIR), reverse=True):
        p = os.path.join(SESSIONS_DIR, sid, 'result.json')
        if os.path.exists(p):
            try:
                with open(p, 'r', encoding='utf-8') as f:
                    out.append(_summary(json.load(f)))
            except (OSError, ValueError):
                continue
    return {'sessions': out}


def _localize(data, lang):
    """Re-derive every text in the requested language (recommendations, warnings, notes, titles)."""
    rider = data.get('rider') or {}
    engine.score_result(data, data.get('profile') or fp.DEFAULT_PROFILE, rider.get('flexibility') or 'average',
                        rider.get('pains') or (), lang)
    data['coach'] = {'text': coach.coach_notes(data['recommendations'], data['profile_name'], lang)}
    # The bike setup on the day of the measurement, from the rider's setup log (if they keep one)
    state = setups.setup_on(setups.load(rider.get('name') or '', rider.get('bike') or '')['entries'],
                            data.get('created'))
    data['setup'] = None if not state else [
        {'key': k, 'label': t(lang, setups.FIELDS[k][3]), 'value': v, 'unit': setups.FIELDS[k][2]}
        for k, v in state.items() if k in setups.FIELDS]
    return _localize_titles(data, lang)


def _localize_titles(data, lang):
    for snap in (data.get('snapshots') or {}).values():
        snap['title'] = t(lang, snap.get('title_en') or snap.get('title', ''))
    return data


@app.get("/api/sessions/{sid}")
def get_session(sid: str, lang: str = 'en'):
    return _localize(_load(sid), norm_lang(lang))


@app.delete("/api/sessions/{sid}")
def delete_session(sid: str):
    if sid == DEMO_ID:
        raise HTTPException(400, "The sample fit can't be deleted.")
    sdir = _session_dir(sid)
    if not os.path.isdir(sdir):
        raise HTTPException(404, "Fit not found")
    shutil.rmtree(sdir)
    return {'deleted': sid}


@app.get("/api/sessions/{sid}/media")
def get_session_media(sid: str):
    data = _load(sid)
    path = _media_path(sid, data)
    if not path or not os.path.isfile(path):
        raise HTTPException(404, "The original video is no longer available.")
    ext = os.path.splitext(path)[1].lower()
    return FileResponse(path, media_type=MEDIA_TYPES.get(ext, 'application/octet-stream'))


@app.get("/api/sessions/{sid}/frame")
def get_session_frame(sid: str, t: float = 0.0, w: int = 960):
    """Decoded frame at time t, for browsers that can't play the uploaded codec."""
    data = _load(sid)
    path = _media_path(sid, data)
    cap = cv2.VideoCapture(path) if path else None
    if cap is None or not cap.isOpened():
        raise HTTPException(404, "Video unavailable")
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000.0)
    ok, img = cap.read()
    cap.release()
    if not ok:
        raise HTTPException(404, "Frame unavailable")
    jpg = engine._to_jpeg(img, width=max(320, min(w, 1600)), quality=82)
    return Response(jpg, media_type='image/jpeg', headers={'Cache-Control': 'public, max-age=3600'})


@app.get("/api/sessions/{sid}/snapshots/{name}.jpg")
def get_snapshot(sid: str, name: str):
    if not name.isalnum():
        raise HTTPException(404, "Snapshot not found")
    p = os.path.join(_session_dir(sid), 'snapshots', f'{name}.jpg')
    if not os.path.isfile(p):
        raise HTTPException(404, "Snapshot not found")
    return FileResponse(p, media_type='image/jpeg')


class RescoreRequest(BaseModel):
    profile: str
    flexibility: str = 'average'
    pains: List[str] = []
    lang: str = 'en'
    rider: Optional[dict] = None


@app.post("/api/sessions/{sid}/rescore")
def rescore(sid: str, req: RescoreRequest):
    if req.profile not in fp.PROFILES:
        raise HTTPException(400, f"Unknown riding style '{req.profile}'")
    data = _load(sid)
    lang = norm_lang(req.lang)
    if req.rider:  # bike and body details can be added after the analysis
        data['rider'] = dict(data.get('rider') or {},
                             **{k: _rider_value(k, req.rider[k]) for k in RIDER_LIMITS if k in req.rider})
        if isinstance(req.rider.get('bike'), str):
            data['rider']['bike'] = req.rider['bike'].strip()[:60]
    engine.score_result(data, req.profile, req.flexibility if req.flexibility in fp.FLEXIBILITY else 'average',
                        [p for p in req.pains if p in fp.PAINS], lang)
    data['coach'] = {'text': coach.coach_notes(data['recommendations'], data['profile_name'], lang)}
    _save(sid, data)
    return _localize_titles(data, lang)


class WhatIfRequest(BaseModel):
    saddle_mm: float = 0.0
    setback_mm: float = 0.0
    crank_mm: Optional[float] = None
    stem_mm: float = 0.0
    bar_mm: float = 0.0


_MODEL_CACHE = {}


@app.post("/api/sessions/{sid}/whatif")
def what_if(sid: str, req: WhatIfRequest):
    """Predicted angles for a set-up change, from the stroke model of this fit."""
    data = _load(sid)
    key = (sid, data.get('created'))
    m = _MODEL_CACHE.get(key)
    if m is None:
        m = engine._model(data)
        if not m:
            raise HTTPException(400, "This fit has no stroke model (it needs a side-view video with a mm scale).")
        _MODEL_CACHE.clear() if len(_MODEL_CACHE) > 32 else None
        _MODEL_CACHE[key] = m
    clamp = lambda v, lim: max(-lim, min(lim, v))  # noqa: E731
    change = dict(saddle_mm=clamp(req.saddle_mm, 40), setback_mm=clamp(req.setback_mm, 40),
                  stem_mm=clamp(req.stem_mm, 60), bar_mm=clamp(req.bar_mm, 60))
    if req.crank_mm:
        change['crank_mm'] = max(145.0, min(185.0, req.crank_mm))
    out = fitcalc.what_if(data, m, **change)
    w = (data.get('rider') or {}).get('weight_kg')
    torso = out['pred'].get('torso') or {}
    if w and torso.get('now') and torso.get('new'):
        out['aero_w'] = fitcalc.aero_for_torso(w, torso['now'], torso['new'])
    return out


# --------------------------------------------------------------------------- #
# History and repeatability studies
# --------------------------------------------------------------------------- #
@app.get("/api/riders")
def get_riders():
    return {'riders': history.riders(history.load_all(SESSIONS_DIR))}


@app.get("/api/history")
def get_history(rider: str = '', bike: Optional[str] = None):
    fits = history.timeline(history.load_all(SESSIONS_DIR), history.key(rider),
                            None if bike is None else history.key(bike))
    return {'fits': fits, 'validation': validation.load_for(rider)}


class StudyRequest(BaseModel):
    ids: List[str]
    save: bool = False


@app.post("/api/repeatability")
def repeatability_study(req: StudyRequest):
    wanted = set(req.ids)
    fits = [e for e in history.load_all(SESSIONS_DIR) if e['id'] in wanted]
    if len(fits) != len(wanted):
        raise HTTPException(404, "One of the chosen fits no longer exists.")
    if any(f['mode'] != 'video' for f in fits):
        raise HTTPException(400, "A repeatability study needs side-view videos, not photos.")
    result = history.study(fits)
    if not result['metrics']:
        raise HTTPException(400, "Choose at least two fits of the same rider filmed without changes.")
    saved = None
    if req.save:
        if 'several_riders' in result['warnings']:
            raise HTTPException(400, "A study belongs to one rider. Choose fits of one rider only.")
        saved = history.save_study(result, fits)
    return dict(result, saved=bool(saved))


# --------------------------------------------------------------------------- #
# Training data (FIT) for a clip
# --------------------------------------------------------------------------- #
FIT_NAME = 'training.fit'


def _training_for(sid, data, start=None, shift=0.0):
    sdir = _session_dir(sid)
    fit_path = os.path.join(sdir, FIT_NAME)
    if not os.path.isfile(fit_path):
        raise HTTPException(404, "No training data for this measurement.")
    duration = (data.get('quality') or {}).get('duration_s') or 0
    try:
        wins = [(w['label'], w['from_s'], w['to_s']) for w in ((data.get('fatigue') or {}).get('windows') or [])]
        # A fatigue clip is longer than its first window: the file time marks the end of the whole clip
        clip_s = (data.get('fatigue') or {}).get('clip_s') or duration
        return training.build(fit_path, _media_path(sid, data), duration, data.get('track'),
                              mtime_ms=_clip_start_mtime(data, clip_s, duration), start_override=start, shift_s=shift,
                              windows=wins or None)
    except training.TrainingError as err:
        raise HTTPException(400, str(err))


def _clip_start_mtime(data, clip_s, duration):
    """The file time training.video_start expects: start of the analysed part + its duration."""
    mtime = (data.get('source') or {}).get('mtime_ms')
    if not mtime:
        return None
    return mtime - (clip_s - duration) * 1000.0


def _store_training(sid, data, tr):
    data['training'] = tr
    _save(sid, data)
    return tr


@app.post("/api/sessions/{sid}/training")
async def add_training(sid: str, file: UploadFile = File(...)):
    if sid == DEMO_ID:
        raise HTTPException(400, "The sample fit can't be changed.")
    data = _load(sid)
    if data.get('mode') != 'video':
        raise HTTPException(400, "Training data can only be added to a video measurement.")
    if not (file.filename or '').lower().endswith('.fit'):
        raise HTTPException(400, "Choose a .fit file from your bike computer, trainer app or watch.")
    path = os.path.join(_session_dir(sid), FIT_NAME)
    with open(path, 'wb') as out:
        shutil.copyfileobj(file.file, out)
    try:
        tr = _training_for(sid, data)
    except HTTPException:
        os.remove(path)
        raise
    return _store_training(sid, data, tr)


class TrainingSync(BaseModel):
    shift_s: float = 0.0
    start: Optional[str] = None  # ISO time with offset, e.g. from the browser's local clock


@app.post("/api/sessions/{sid}/training/sync")
def sync_training(sid: str, req: TrainingSync):
    data = _load(sid)
    cur = (data.get('training') or {}).get('start')
    if req.start:
        start = req.start
    elif cur:
        start = cur
    else:
        raise HTTPException(400, "Set a start time for the clip.")
    if not -3600 <= req.shift_s <= 3600:
        raise HTTPException(400, "Shift by at most an hour at a time.")
    return _store_training(sid, data, _training_for(sid, data, start=start, shift=req.shift_s))


@app.delete("/api/sessions/{sid}/training")
def delete_training(sid: str):
    data = _load(sid)
    path = os.path.join(_session_dir(sid), FIT_NAME)
    if os.path.isfile(path):
        os.remove(path)
    data.pop('training', None)
    _save(sid, data)
    return {'deleted': True}


# --------------------------------------------------------------------------- #
# Setup log per rider and bike
# --------------------------------------------------------------------------- #
@app.get("/api/setups")
def get_setups(rider: str = '', bike: str = '', lang: str = 'en'):
    data = setups.load(rider, bike)
    fits = history.timeline(history.load_all(SESSIONS_DIR), history.key(rider), history.key(bike))
    latest = (fits[-1] if fits else None)
    seed = None
    if latest and not data['entries']:
        # offer what the newest fit already knows as the first entry
        sess = _load(latest['id']) or {}
        r = sess.get('rider') or {}
        seed = {k: r.get(k) for k in ('saddle_height_mm', 'crank_mm') if r.get(k)}
    return {'rider': rider, 'bike': bike, 'fields': {k: {'min': lo, 'max': hi, 'unit': u, 'label': t(lang, lbl)}
                                                     for k, (lo, hi, u, lbl) in setups.FIELDS.items()},
            'entries': setups.timeline(data['entries'], fits, validation.load_for(rider)), 'seed': seed}


class SetupRequest(BaseModel):
    rider: str = ''
    bike: str = ''
    date: str
    values: dict = {}
    cleats: str = ''
    note: str = ''
    lang: str = 'en'


@app.post("/api/setups")
def add_setup(req: SetupRequest):
    try:
        entry = setups.add(req.rider.strip()[:60], req.bike.strip()[:60],
                           {'date': req.date, 'values': dict(req.values, cleats=req.cleats, note=req.note)},
                           lang=req.lang)
    except setups.SetupError as err:
        raise HTTPException(400, str(err))
    return entry


@app.delete("/api/setups/{entry_id}")
def delete_setup(entry_id: str, rider: str = '', bike: str = ''):
    if not setups.delete(rider, bike, entry_id):
        raise HTTPException(404, "This setup entry no longer exists.")
    return {'deleted': entry_id}


@app.get("/api/sessions/{sid}/report.pdf")
def session_pdf(sid: str, lang: str = 'en'):
    lang = norm_lang(lang)
    data = _localize(_load(sid), lang)
    sdir = _session_dir(sid)
    snaps = {k: os.path.join(sdir, 'snapshots', f'{k}.jpg') for k in (data.get('snapshots') or {})}
    snaps = {k: p for k, p in snaps.items() if os.path.isfile(p)}
    panel = None
    if data.get('posture') and data.get('track'):  # redrawn from the stored track, so old fits get the ring too
        panel = engine.posture_panel(data, lang)
        if panel is not None:
            snaps['posture'] = tmp = os.path.join(tempfile.mkdtemp(), 'posture.jpg')
            cv2.imwrite(tmp, panel, [cv2.IMWRITE_JPEG_QUALITY, 90])
    try:
        pdf = report.generate_fit_report(data, snaps, coach_text=(data.get('coach') or {}).get('text'),
                                         rider_name=(data.get('rider') or {}).get('name') or '', lang=lang)
    finally:
        if panel is not None:
            shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)
    name = f"bikefit-fit-{sid}.pdf"
    return Response(pdf, media_type='application/pdf',
                    headers={'Content-Disposition': f'attachment; filename="{name}"'})


@app.get("/api/sessions/{sid}/card.png")
def session_card(sid: str, lang: str = 'en'):
    png = sharecard.render(_localize(_load(sid), norm_lang(lang)), norm_lang(lang))
    if png is None:
        raise HTTPException(400, "The share card needs a side-view video fit with a pedal-stroke model.")
    return Response(png, media_type='image/png',
                    headers={'Content-Disposition': f'attachment; filename="bikefit-{sid}.png"'})


@app.get("/api/sessions/{sid}/analysis.mp4")
def session_video(sid: str):
    """Side-by-side analysis video (ride + live posture panel), rendered once and cached."""
    data = _load(sid)
    out = os.path.join(_session_dir(sid), 'analysis.mp4')
    if not os.path.isfile(out):
        path = _media_path(sid, data)
        if not path or not os.path.isfile(path):
            raise HTTPException(404, "The original video is no longer available.")
        try:
            with WORKER:
                video_export.render_analysis_video(data, path, out + '.tmp.mp4')
        except engine.AnalysisError as e:
            raise HTTPException(400, str(e))
        os.replace(out + '.tmp.mp4', out)
    return FileResponse(out, media_type='video/mp4', filename=f"bikefit-analysis-{sid}.mp4")


# --------------------------------------------------------------------------- #
# Synchronous endpoint kept for scripts and older clients
# --------------------------------------------------------------------------- #
@app.post("/api/analyze")
async def analyze_media(
    file: Optional[UploadFile] = File(None),
    sample_id: Optional[str] = Form(None),
    profile: str = Form(fp.DEFAULT_PROFILE),
    backend: str = Form("auto"),
    crank_mm: float = Form(172.5),
    rider_height: Optional[float] = Form(None),
):
    tmp = None
    try:
        if file and file.filename:
            suffix = os.path.splitext(file.filename)[1].lower() or '.mp4'
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as t:
                shutil.copyfileobj(file.file, t)
                tmp = path = t.name
        elif sample_id:
            path = os.path.abspath(os.path.join(SAMPLES_DIR, sample_id))
            if not path.startswith(SAMPLES_DIR + os.sep) or not os.path.isfile(path):
                raise HTTPException(404, "Sample not found")
        else:
            raise HTTPException(400, "Choose a video or photo to analyse.")
        if path.lower().endswith(IMAGE_EXT):
            res = engine.analyze_image(path, profile_key=profile, backend=backend)
        else:
            res = engine.analyze_video(path, profile_key=profile, backend=backend, crank_mm=crank_mm,
                                       rider_height_cm=rider_height)
        res['snapshots'] = {k: {'title': s['title']} for k, s in (res.get('snapshots') or {}).items()}
        return res
    except engine.AnalysisError as e:
        raise HTTPException(422, str(e))
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)
