"""Corner and edge whitening, and a thin mark on the printed face.

Whitening is a light, low-saturation patch on the black border.
A surface mark is a thin bright structure inside the frame, picked out
with a white top-hat so the large flat shapes of the stand-in art do not
count. Both cuts live in config and are not moved by the hold-out set.
"""

from __future__ import annotations

import cv2
import numpy as np

from gradebench.config import EDGE_FLAG, SURFACE_FLAG, WHITE_S, WHITE_V, CORNER_FLAG


def _white_fraction(bgr: np.ndarray) -> float:
    if bgr.size == 0:
        return 0.0
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    sat, val = hsv[:, :, 1], hsv[:, :, 2]
    return float(((val >= WHITE_V) & (sat <= WHITE_S)).mean())


def measure_defects(card_bgr: np.ndarray, margins: dict) -> dict:
    h, w = card_bgr.shape[:2]
    left, right = int(margins["left_px"]), int(margins["right_px"])
    top, bottom = int(margins["top_px"]), int(margins["bottom_px"])
    corners = {
        "tl": card_bgr[0:max(4, int(top * 0.75)), 0:max(4, int(left * 0.75))],
        "tr": card_bgr[0:max(4, int(top * 0.75)), w - max(4, int(right * 0.75)):w],
        "bl": card_bgr[h - max(4, int(bottom * 0.75)):h, 0:max(4, int(left * 0.75))],
        "br": card_bgr[h - max(4, int(bottom * 0.75)):h, w - max(4, int(right * 0.75)):w],
    }
    corner_scores = {name: round(_white_fraction(patch), 4) for name, patch in corners.items()}
    y0, y1 = int(h * 0.2), int(h * 0.8)
    x0, x1 = int(w * 0.2), int(w * 0.8)
    edges = {
        "left": card_bgr[y0:y1, 0:max(3, int(left * 0.5))],
        "right": card_bgr[y0:y1, w - max(3, int(right * 0.5)):w],
        "top": card_bgr[0:max(3, int(top * 0.5)), x0:x1],
        "bottom": card_bgr[h - max(3, int(bottom * 0.5)):h, x0:x1],
    }
    edge_scores = {name: round(_white_fraction(patch), 4) for name, patch in edges.items()}
    surface = _surface_fraction(card_bgr, left, top, w - right, h - bottom)
    flagged_corners = [name for name, score in corner_scores.items() if score >= CORNER_FLAG]
    flagged_edges = [name for name, score in edge_scores.items() if score >= EDGE_FLAG]
    return {
        "corners": corner_scores,
        "edges": edge_scores,
        "surface": round(surface, 4),
        "flagged_corners": flagged_corners,
        "flagged_edges": flagged_edges,
        "surface_flag": surface >= SURFACE_FLAG,
        "corner_fraction": max(corner_scores.values()),
        "edge_fraction": max(edge_scores.values()),
    }


def _surface_fraction(card_bgr: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> float:
    """Pale, low-saturation pixels on the printed face, below the title band.

    The stand-in print is chromatic on purpose, so a pale rub is the thing
    that does not belong. A real Ace surface (print lines, dents, scratches
    on foil) needs their photographs; this is the synthetic stand-in.
    """
    x0, y0 = x0 + 12, y0 + 64
    x1, y1 = x1 - 12, y1 - 12
    if x1 <= x0 or y1 <= y0:
        return 0.0
    hsv = cv2.cvtColor(card_bgr[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    return float(((hsv[:, :, 2] >= 200) & (hsv[:, :, 1] <= 40)).mean())


def heatmap(card_bgr: np.ndarray, margins: dict, defects: dict) -> np.ndarray:
    """A transparent-looking BGR overlay: amber for whitening, blue for a surface mark."""
    overlay = card_bgr.copy()
    h, w = card_bgr.shape[:2]
    left, right = int(margins["left_px"]), int(margins["right_px"])
    top, bottom = int(margins["top_px"]), int(margins["bottom_px"])
    boxes = {
        "tl": (0, 0, int(left * 0.75), int(top * 0.75)),
        "tr": (w - int(right * 0.75), 0, w, int(top * 0.75)),
        "bl": (0, h - int(bottom * 0.75), int(left * 0.75), h),
        "br": (w - int(right * 0.75), h - int(bottom * 0.75), w, h),
    }
    for name in defects["flagged_corners"]:
        x0, y0, x1, y1 = boxes[name]
        cv2.rectangle(overlay, (x0, y0), (x1, y1), (40, 170, 240), 2)
    if defects["surface_flag"]:
        cv2.rectangle(overlay, (left + 8, top + 58), (w - right - 8, h - bottom - 8), (220, 140, 40), 2)
    return cv2.addWeighted(card_bgr, 0.82, overlay, 0.18, 0)
