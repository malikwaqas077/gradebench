"""The desk API. The page is a static build served beside it."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from gradebench import __version__, store
from gradebench.config import Settings
from gradebench.explain import explain
from gradebench.geometry import NoCard
from gradebench.label import label_svg
from gradebench.library import get_library
from gradebench.pipeline import LIMITS, grade_image
from gradebench.policy import suggested_overall

log = logging.getLogger("gradebench")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "ui" / "dist"
METRICS = ROOT / "results" / "metrics.json"

app = FastAPI(title="GradeBench", version=__version__)


class ReviewIn(BaseModel):
    sample_id: str = ""
    name: str = ""
    corners: int = Field(ge=1, le=10)
    edges: int = Field(ge=1, le=10)
    surface: int = Field(ge=1, le=10)
    centring: int = Field(ge=1, le=10)
    note: str = ""
    suggestion: dict = Field(default_factory=dict)


def _settings() -> Settings:
    return Settings.from_env()


@app.get("/gradebench/api/health")
def health() -> dict:
    return {"status": "ok", "name": "gradebench", "version": __version__}


@app.get("/gradebench/api/samples")
def samples() -> dict:
    return {"samples": get_library().list_samples()}


@app.get("/gradebench/api/media/{sample_id}.jpg")
def media(sample_id: str) -> Response:
    try:
        image = get_library().get(sample_id)["image"]
    except KeyError as exc:
        raise HTTPException(404, "no such card") from exc
    ok, buf = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    if not ok:
        raise HTTPException(500, "could not encode the photograph")
    return Response(buf.tobytes(), media_type="image/jpeg")


@app.post("/gradebench/api/grade/{sample_id}")
def grade_sample(sample_id: str) -> dict:
    library = get_library()
    try:
        sample = library.get(sample_id)
    except KeyError as exc:
        raise HTTPException(404, "no such card") from exc
    return _grade(sample["image"], library, sample_id, sample)


@app.post("/gradebench/api/grade")
async def grade_upload(file: UploadFile = File(...)) -> dict:
    raw = await file.read()
    if len(raw) > 8_000_000:
        raise HTTPException(413, "photograph is over 8 MB")
    array = np.frombuffer(raw, dtype=np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(400, "that file is not a photograph the desk can read")
    return _grade(image, get_library(), None, None)


def _grade(image: np.ndarray, library, sample_id: str | None, sample: dict | None) -> dict:
    try:
        report = grade_image(image, library.catalogue, sample_id)
    except NoCard as exc:
        raise HTTPException(422, "no card found in that photograph") from exc
    if sample is not None:
        report["stand_in"] = {
            "split": sample["split"],
            "blurb": sample["blurb"],
            "truth": sample["truth"],
        }
    return report


@app.post("/gradebench/api/reviews")
def create_review(body: ReviewIn) -> dict:
    overall, qualifier = suggested_overall(body.centring, body.corners, body.edges, body.surface)
    saved = store.add_review(
        _settings().reviews,
        {
            "sample_id": body.sample_id,
            "name": body.name,
            "corners": body.corners,
            "edges": body.edges,
            "surface": body.surface,
            "centring": body.centring,
            "overall": overall,
            "qualifier": qualifier,
            "note": body.note,
            "suggestion": body.suggestion,
        },
    )
    return saved


@app.get("/gradebench/api/reviews")
def reviews() -> dict:
    return {"reviews": store.list_reviews(_settings().reviews)}


@app.get("/gradebench/api/reviews/{review_id}/label.svg")
def review_label(review_id: int) -> Response:
    row = store.get_review(_settings().reviews, review_id)
    if row is None:
        raise HTTPException(404, "no such decision")
    return Response(label_svg(row), media_type="image/svg+xml")


@app.post("/gradebench/api/explain")
def explain_report(report: dict) -> dict:
    settings = _settings()
    required = {"subgrades", "margins", "suggested_grade"}
    if not required <= report.keys():
        raise HTTPException(400, "the note needs the measurement")
    return explain(report, settings.reviews, settings.assistant_daily_cap)


@app.get("/gradebench/api/limits")
def limits() -> dict:
    metrics = None
    if METRICS.exists():
        metrics = json.loads(METRICS.read_text())
    return {"limits": LIMITS, "metrics": metrics}


@app.get("/gradebench")
def desk_redirect() -> RedirectResponse:
    return RedirectResponse("/gradebench/")


if DIST.exists():
    app.mount("/gradebench", StaticFiles(directory=DIST, html=True), name="ui")
