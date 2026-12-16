"""Two-sided, evidence-first inspection. Coordinates are in canonical card pixels."""

import base64, json, re, time
from pathlib import Path
import cv2, numpy as np
from .collection import entries, index
from .geometry import NoCard, _order, measure_margins
from .ocr_read import _engine
from .policy import centring_grade
from .pipeline import _agrees
from .wear import features, probability

ROOT = Path(__file__).resolve().parents[1]
MODEL = json.loads((ROOT / "results/border.json").read_text())


def jpeg(img):
    return base64.b64encode(
        cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes()
    ).decode()


def locate(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    blank = gray.std() < 5
    if blank:
        raise NoCard("No visible card. Choose a different photo.")
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 24, 70)
    contours, _ = cv2.findContours(
        cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)),
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_SIMPLE,
    )
    for cnt in sorted(contours, key=cv2.contourArea, reverse=True)[:30]:
        if cv2.contourArea(cnt) < 0.105 * h * w:
            break
        approx = cv2.approxPolyDP(cnt, 0.025 * cv2.arcLength(cnt, True), True)
        if len(approx) != 4 or not cv2.isContourConvex(approx):
            continue
        pts = _order(approx)
        lengths = np.linalg.norm(pts - np.roll(pts, 1, axis=0), axis=1)
        ratio = (lengths[1] + lengths[3]) / max(1, lengths[0] + lengths[2])
        if 0.48 < ratio < 0.98 and min(lengths) > 60:
            return pts
    if 0.63 < w / h < 0.81:
        return np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    raise NoCard(
        "Could not locate an upright card. Rotate or set the four corners manually."
    )


def borders(card):
    def scan(arr):
        arr = arr.astype(np.float32)
        section = arr[:151, int(arr.shape[1] * 0.18) : int(arr.shape[1] * 0.82)]
        grad = np.linalg.norm(section[3:] - section[:-3], axis=2)
        score = np.quantile(grad, 0.35, axis=1)
        first = np.where(score[10:] > max(32, 0.7 * score[10:].max()))[0]
        if first.size:
            return int(first[0] + 13)
        return 0

    return [
        scan(card.transpose(1, 0, 2)),
        scan(card[:, ::-1].transpose(1, 0, 2)),
        scan(card),
        scan(card[::-1]),
    ]


def margins(v):
    a, b, c, d = v
    if not all(2 <= x <= 190 for x in v):
        return None
    return dict(
        px=v,
        left=round(100 * a / (a + b), 1),
        top=round(100 * c / (c + d), 1),
        major=round(max(max(a, b) / (a + b), max(c, d) / (c + d)), 4),
    )


def detect_marks(card, v, words):
    l, r, t, b = v
    out = []
    dark = True
    for name, x, y, w, h in [
        ("Top left", 3, 3, l - 6, t - 6),
        ("Top right", 633 - r, 3, r - 6, t - 6),
        ("Bottom left", 3, 883 - b, l - 6, b - 6),
        ("Bottom right", 633 - r, 883 - b, r - 6, b - 6),
        ("Left", 3, t, l - 6, 880 - t - b),
        ("Right", 633 - r, t, r - 6, 880 - t - b),
        ("Top", l, 3, 630 - l - r, t - 6),
        ("Bottom", l, 883 - b, 630 - l - r, b - 6),
    ]:
        if min(w, h) < 6:
            dark = False
            continue
        patch = card[y : y + h, x : x + w]
        if np.median(patch) > 115:
            dark = False
            continue
        feat = features(patch)
        score = probability(feat, MODEL)
        if (score >= 0.5 and feat[0] > 0.012) or feat[0] > 0.045:
            out.append(
                dict(
                    kind="corners" if " " in name else "edges",
                    label=name + " whitening",
                    box=[x, y, w, h],
                    score=score,
                )
            )
    # Compact neutral spots only. Keep text, large artwork and the title band out.
    hsv = cv2.cvtColor(card, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (0, 0, 206), (180, 37, 255))
    for item in words:
        x, y, w, h = item["box"]
        mask[max(0, y - 3) : y + h + 3, max(0, x - 3) : x + w + 3] = 0
    for cnt in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(cnt)
        if (
            l + 8 < x < 630 - r - w - 8
            and t + 100 < y < 880 - b - h - 60
            and 9 < h < 90
            and 15 < w < 120
            and 360 < cv2.contourArea(cnt) < 5000
            and cv2.contourArea(cnt) > 0.48 * w * h
        ):
            out.append(
                dict(kind="surface", label="Pale patch", box=[x, y, w, h], score=None)
            )
        if len(out) >= 16:
            break
    return out, dark


def read(card):
    results, _ = _engine()(card)
    words = []
    for pts, txt, score in results or []:
        x, y, w, h = cv2.boundingRect(np.float32(pts))
        words.append(dict(text=txt, score=round(float(score), 3), box=[x, y, w, h]))
    number = next(
        (
            m[0]
            for word in words
            if (m := re.search(r"\d{1,4}\s*/\s*\d{1,4}", word["text"]))
        ),
        "",
    )
    choices = [
        w
        for w in words
        if w["box"][1] < 410 and len(w["text"]) > 2 and re.search("[a-zA-Z]", w["text"])
    ]
    title = max(choices, key=lambda v: v["box"][3], default={}).get("text", "")
    return dict(words=words, title=title, number=number)


def inspect(img, back=False, points=None, guide=None):
    start = time.perf_counter()
    h, w = img.shape[:2]
    pts = locate(img) if points is None else np.float32(points) * [w - 1, h - 1]
    pts = np.float32(pts)
    if (
        not cv2.isContourConvex(pts)
        or cv2.contourArea(pts, oriented=True) < 0.025 * w * h
    ):
        raise NoCard("Choose four distinct corners clockwise from top left.")
    mat = cv2.getPerspectiveTransform(
        pts, np.float32([[0, 0], [629, 0], [629, 879], [0, 879]])
    )
    card = cv2.warpPerspective(img, mat, (630, 880))
    raw = borders(card) if guide is None else guide
    m = margins(raw)
    if not m and guide is None:
        try:
            prev = measure_margins(card)
            m = margins([prev[k + "_px"] for k in ["left", "right", "top", "bottom"]])
        except NoCard:
            pass
    match = index().match(card) if not back else {"candidates": [], "confident": False}
    ocr = read(card)
    known = {e.card_id: e for e in entries()}
    for row in match["candidates"]:
        row["meta"] = known[row["card_id"]].meta
    agreed = match["confident"] and any(
        _agrees(a["text"], match.get("name")) for a in ocr["words"]
    )
    if not agreed:
        match.update(confident=False, name=None, card_id=None)
    marks, dark = detect_marks(card, m["px"], ocr["words"]) if m else ([], False)
    warnings = []
    if not back and not match["confident"]:
        warnings.append("Unknown print. Confirm the identity or enter it manually.")
    elif not back and not agreed:
        warnings.append("Title and catalogue need comparison.")
    if not m:
        warnings.append("Frame unclear. Set the four margin guides.")
    if not dark:
        warnings.append("Whitening model unavailable on light or narrow borders.")
    if cv2.Laplacian(cv2.cvtColor(card, cv2.COLOR_BGR2GRAY), cv2.CV_32F).var() < 20:
        warnings.append("Soft image. Inspect detail or retake.")
    detail = cv2.goodFeaturesToTrack(
        cv2.cvtColor(card, cv2.COLOR_BGR2GRAY), 50, 0.01, 14
    )
    if (
        not ocr["words"]
        and not match["confident"]
        and not back
        and (detail is None or len(detail) < 12)
    ):
        raise NoCard(
            "Insufficient card detail. No grade issued. Retake in even light or use a clearer image."
        )
    if not ocr["words"] and not match["confident"] and not back:
        warnings.append("No readable text. Verify this is a card before review.")
    sub = {}
    if m and not back:
        sub["centring"] = centring_grade(m["major"]).grade
    if not warnings and not back:
        for kind in ("corners", "edges", "surface"):
            count = sum(x["kind"] == kind for x in marks)
            sub[kind] = max(5, 10 - 2 * count)
    return dict(
        quad=np.round(pts / [w - 1, h - 1], 5).tolist(),
        photo=jpeg(card),
        margins=m,
        marks=marks,
        dark=bool(dark),
        ocr=ocr,
        match=match,
        agreed=bool(agreed),
        warnings=warnings,
        sub=sub,
        ms=round(1000 * (time.perf_counter() - start)),
        model=MODEL["version"],
    )
