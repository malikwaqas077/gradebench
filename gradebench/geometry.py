"""Find a card on the bench, square it, and measure the front margins."""

from __future__ import annotations

import cv2
import numpy as np

from gradebench.config import CARD_H, CARD_W, FRAME_S, PX_PER_MM

class NoCard(Exception):
    """The photograph has no quadrilateral that looks like a card."""


def _order(pts: np.ndarray) -> np.ndarray:
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1).reshape(-1)
    ordered = np.zeros((4, 2), dtype=np.float32)
    ordered[0] = pts[np.argmin(s)]
    ordered[2] = pts[np.argmax(s)]
    ordered[1] = pts[np.argmin(d)]
    ordered[3] = pts[np.argmax(d)]
    return ordered


def find_quad(image_bgr: np.ndarray) -> np.ndarray:
    """Largest region that differs from the bench colour in the corners."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    corners = np.concatenate([
        gray[:12, :12].ravel(),
        gray[:12, w - 12:].ravel(),
        gray[h - 12:, :12].ravel(),
        gray[h - 12:, w - 12:].ravel(),
    ])
    bench = float(np.median(corners))
    diff = cv2.absdiff(gray, np.full_like(gray, int(bench)))
    blur = cv2.GaussianBlur(diff, (5, 5), 0)
    _, th = cv2.threshold(blur, 18, 255, cv2.THRESH_BINARY)
    th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    cnts, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        raise NoCard("no contour")
    cnt = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(cnt) < 0.08 * h * w:
        raise NoCard("contour is too small to be a card")
    rect = cv2.minAreaRect(cnt)
    box = cv2.boxPoints(rect)
    return _order(box)


def warp_card(image_bgr: np.ndarray, quad: np.ndarray | None = None) -> np.ndarray:
    quad = find_quad(image_bgr) if quad is None else quad
    dst = np.array(
        [[0, 0], [CARD_W - 1, 0], [CARD_W - 1, CARD_H - 1], [0, CARD_H - 1]],
        dtype=np.float32,
    )
    matrix = cv2.getPerspectiveTransform(quad, dst)
    warped = cv2.warpPerspective(image_bgr, matrix, (CARD_W, CARD_H))
    return _trim_bench(warped)


def _trim_bench(warped: np.ndarray) -> np.ndarray:
    """Drop a bench-coloured rim when the quadrilateral sat just outside the card."""
    h, w = warped.shape[:2]
    corners = np.stack([
        warped[2, 2], warped[2, w - 3], warped[h - 3, 2], warped[h - 3, w - 3]
    ]).astype(np.float32)
    if float(np.std(corners)) > 18:
        return warped
    bench = np.median(corners, axis=0)
    dist = np.linalg.norm(warped.astype(np.float32) - bench, axis=2)
    mask = dist > 28
    ys, xs = np.where(mask)
    if xs.size < 100:
        return warped
    crop = warped[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if crop.shape[0] < 40 or crop.shape[1] < 40:
        return warped
    return cv2.resize(crop, (CARD_W, CARD_H), interpolation=cv2.INTER_AREA)


def _border_saturation_scan(sat: np.ndarray) -> tuple[int, int, int, int]:
    """Pixels from each outer edge to the saturated inner frame."""
    h, w = sat.shape
    y0, y1 = int(h * 0.30), int(h * 0.70)
    x0, x1 = int(w * 0.30), int(w * 0.70)
    col = (sat[y0:y1, :] > FRAME_S).mean(axis=0)
    row = (sat[:, x0:x1] > FRAME_S).mean(axis=1)
    # mean of a boolean is the fraction. Convert the scan to "fraction > 0.25".
    def margin_width(profile: np.ndarray) -> int:
        """Border width, ignoring a saturated bench rim outside the card."""
        i = 0
        n = len(profile)
        while i < n and profile[i] > 0.25:
            i += 1
        start = i
        run = 0
        while i < n:
            if profile[i] > 0.25:
                run += 1
                if run >= 3:
                    return max(1, (i - 2) - start)
            else:
                run = 0
            i += 1
        raise NoCard("inner frame not found")

    left = margin_width(col)
    right = margin_width(col[::-1])
    top = margin_width(row)
    bottom = margin_width(row[::-1])
    if left + right >= w or top + bottom >= h:
        raise NoCard("margins swallow the card")
    return left, right, top, bottom


def measure_margins(card_bgr: np.ndarray) -> dict:
    hsv = cv2.cvtColor(card_bgr, cv2.COLOR_BGR2HSV)
    left, right, top, bottom = _border_saturation_scan(hsv[:, :, 1])
    return {
        "left_px": left,
        "right_px": right,
        "top_px": top,
        "bottom_px": bottom,
        "left_mm": round(left / PX_PER_MM, 2),
        "right_mm": round(right / PX_PER_MM, 2),
        "top_mm": round(top / PX_PER_MM, 2),
        "bottom_mm": round(bottom / PX_PER_MM, 2),
        "left_pct": _pct(left, right)[0],
        "right_pct": _pct(left, right)[1],
        "top_pct": _pct(top, bottom)[0],
        "bottom_pct": _pct(top, bottom)[1],
        "major": max(max(left, right) / (left + right), max(top, bottom) / (top + bottom)),
        "scale": "Millimetres assume the warped card is 63 mm wide. This is not a calibrated 1/1000 mm stage.",
    }


def _pct(a: float, b: float) -> tuple[float, float]:
    total = a + b
    return round(100.0 * a / total, 1), round(100.0 * b / total, 1)
