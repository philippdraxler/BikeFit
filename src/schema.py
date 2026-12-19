"""
The stored fit result as an explicit schema.

engine.py produces it, web/app.py stores and serves it, report.py and the studio read it. Until now
that contract lived in a test listing required keys; these models spell out every field the readers
rely on, with types. Extra fields are allowed (older fits, mode-specific data), missing or mistyped
ones are errors.

    python -m src.schema > docs/result-schema.json     # JSON Schema for other tools
"""
import json
from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

Status = Literal['ok', 'watch', 'fix', 'na']
Certainty = Literal['sure_in', 'sure_out', 'uncertain', 'unknown']
Level = Literal['study', 'practitioner', 'estimate']


class _Open(BaseModel):
    model_config = ConfigDict(extra='allow')


class MetricDetail(_Open):
    value: float
    ci: Optional[Tuple[float, float]] = None
    method: Optional[str] = None
    at_deg: Optional[float] = None
    resid_sd: Optional[float] = None
    strokes: Optional[int] = None


class Recommendation(_Open):
    priority: int
    title: str
    detail: str
    metric: Optional[str] = None


class Snapshot(_Open):
    title: str
    url: Optional[str] = None


class FilterInfo(_Open):
    method: Literal['butterworth', 'savgol']
    cutoff_hz: Optional[float] = None
    floor_hz: Optional[float] = None


class Quality(_Open):
    grade: Optional[Literal['good', 'fair', 'poor']] = None
    detection_rate: Optional[float] = None
    frames_analysed: Optional[int] = None
    duration_s: Optional[float] = None
    knee_model_sd: Optional[float] = None
    filter: Optional[FilterInfo] = None


class Rider(_Open):
    name: str = ''
    bike: str = ''
    height_cm: Optional[float] = None
    crank_mm: Optional[float] = None
    flexibility: Optional[str] = None
    pains: List[str] = Field(default_factory=list)
    inseam_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    saddle_height_mm: Optional[float] = None
    seat_tube_deg: Optional[float] = None


class Finding(_Open):
    key: str
    label: str
    short: str
    value: float
    interval: Optional[Tuple[float, float]] = None
    u: Optional[float] = None
    target: Tuple[float, float]
    status: Status
    status_label: str
    certainty: Certainty
    certainty_label: str
    evidence: Level
    evidence_label: str
    refs: List[int]
    guide: Optional[Dict[str, str]] = None


class Reference(_Open):
    id: str
    n: int
    short: str
    url: Optional[str] = None
    level: Level
    level_label: str


class Summary(_Open):
    verdict: Literal['ok', 'retest', 'adjust', 'unknown', 'none']
    text: str
    total: int
    sure_in: int
    sure_out: int
    uncertain: int
    unknown: int


class Befund(_Open):
    question: dict
    summary: Optional[Summary] = None
    fatigue: Optional[dict] = None
    method: dict
    findings: List[Finding]
    assessment: List[str]
    plan: List[dict]
    followup: List[str]
    references: List[Reference]
    estimate_profile: bool = False


class FitResult(_Open):
    """A scored fit as engine.score_result leaves it (all analysis modes)."""
    mode: Literal['video', 'image', 'frontal']
    profile: str
    profile_name: str
    metrics: Dict[str, Optional[float]]
    statuses: Dict[str, Status]
    ranges: Dict[str, Tuple[float, float]]
    score: Optional[int] = None
    recommendations: List[Recommendation]
    warnings: List[str]
    snapshots: Dict[str, Snapshot]
    quality: Quality
    biomech: dict
    metric_detail: Dict[str, MetricDetail] = Field(default_factory=dict)
    rider: Rider = Field(default_factory=Rider)
    befund: Optional[Befund] = None
    study: Optional[dict] = None
    setup: Optional[List[dict]] = None
    training: Optional[dict] = None
    fatigue: Optional[dict] = None
    parent: Optional[dict] = None


def validate(result):
    """Return a list of 'field: problem' strings; empty when the result matches the schema."""
    try:
        FitResult.model_validate(result)
    except ValidationError as err:
        return [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in err.errors()]
    return []


if __name__ == '__main__':
    print(json.dumps(FitResult.model_json_schema(), indent=2))
