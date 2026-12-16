"""Public GradeBench v2. Stateless inference; all review records stay in the browser."""

from pathlib import Path
import io, json, logging, threading
import cv2, numpy as np
from fastapi import FastAPI, HTTPException, UploadFile, Form, Request
from fastapi.responses import Response, RedirectResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel, Field, ValidationError
from .collection import sample, entries, TITLES
from .geometry import NoCard
from .inspect_card import inspect, MODEL, ROOT

app = FastAPI(
    title="GradeBench", version="2.0.0", docs_url=None, redoc_url=None, openapi_url=None
)
api = "/gradebench/api"
lock = threading.Lock()
cv2.setNumThreads(2)


class Controls(BaseModel):
    points: list[tuple[float, float]] | None = Field(
        default=None, min_length=4, max_length=4
    )
    guide: list[int] | None = Field(default=None, min_length=4, max_length=4)
    back: bool = False


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdigit() or int(length) > 8500000:
            return PlainTextResponse("Use an image under 8 MB", 413)
        if request.headers.get("sec-fetch-site") == "cross-site":
            return PlainTextResponse("Open the studio directly", 403)
    res = await call_next(request)
    res.headers["Cache-Control"] = (
        "no-store" if request.method == "POST" else "no-cache"
    )
    res.headers["X-Content-Type-Options"] = "nosniff"
    return res


@app.get(api + "/health")
def health():
    return {"status": "ok", "version": "2.0.0"}


@app.get(api + "/collection")
def catalogue():
    return dict(
        entries=[dict(id=e.card_id, name=e.name, **e.meta) for e in entries()],
        model={k: v for k, v in MODEL.items() if k not in ["w", "b", "mean", "scale"]},
    )


@app.get(api + "/image/{name}/{side}")
def media(name: str, side: str):
    try:
        if side == "reference":
            image = next(e.image for e in entries() if e.card_id == name)
        elif side in ("front", "back"):
            image = sample(name, side)
        else:
            raise KeyError()
    except (KeyError, ValueError, StopIteration, IndexError):
        raise HTTPException(404, "Unknown print")
    return Response(
        cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 96])[1].tobytes(),
        media_type="image/jpeg",
    )


@app.post(api + "/inspect")
def analyse(file: UploadFile, controls: str = Form("{}")):
    try:
        args = Controls.model_validate_json(controls)
        if args.points and not all(0 <= v <= 1 for pair in args.points for v in pair):
            raise ValueError()
        if args.guide and not all(2 <= v <= 190 for v in args.guide):
            raise ValueError()
    except (ValueError, ValidationError):
        raise HTTPException(400, "Invalid corner or margin controls.")
    if not lock.acquire(timeout=15):
        raise HTTPException(503, "Desk busy. Retry in a moment.")
    try:
        try:
            with Image.open(file.file) as im:
                if (
                    im.format not in ("PNG", "JPEG", "WEBP")
                    or im.width * im.height > 20000000
                    or min(im.size) < 100
                ):
                    raise ValueError()
                src = ImageOps.exif_transpose(im).convert("RGB")
                src.thumbnail((2100, 2100))
                img = cv2.cvtColor(np.asarray(src), cv2.COLOR_RGB2BGR)
        except (ValueError, OSError, Image.DecompressionBombError):
            raise HTTPException(
                422,
                "Choose a clear JPEG, PNG or WebP, at least 100 px and under 20 MP.",
            )
        result = inspect(img, args.back, args.points, args.guide)
        logging.info("Inspection %d ms · %d flags", result["ms"], len(result["marks"]))
        return result
    except NoCard as exc:
        raise HTTPException(422, str(exc))
    finally:
        lock.release()


@app.get("/")
@app.get("/gradebench")
def start():
    return RedirectResponse("/gradebench/")


if (ROOT / "ui/dist").exists():
    app.mount("/gradebench", StaticFiles(directory=ROOT / "ui/dist", html=True))
