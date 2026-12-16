"""Read the title band with RapidOCR, the same ONNX engine AeroQuote uses.

The crop is the band under the inner frame. Confidence is the engine's,
and a later step checks whether the text agrees with the catalogue match.
"""

from __future__ import annotations

from functools import lru_cache

import cv2
import numpy as np


@lru_cache(maxsize=1)
def _engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1)


def read_title(card_bgr: np.ndarray, margins: dict) -> dict:
    left, top = int(margins["left_px"]), int(margins["top_px"])
    right = int(margins["right_px"])
    y0, y1 = top + 8, top + 56
    x0, x1 = left + 8, card_bgr.shape[1] - right - 8
    if y1 <= y0 or x1 <= x0:
        return {"text": "", "confidence": 0.0}
    crop = card_bgr[y0:y1, x0:x1]
    crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    result, _ = _engine()(crop)
    if not result:
        return {"text": "", "confidence": 0.0}
    parts = [(text, float(conf)) for _, text, conf in result if text and text.strip()]
    if not parts:
        return {"text": "", "confidence": 0.0}
    text = " ".join(part for part, _ in parts).strip()
    confidence = sum(conf for _, conf in parts) / len(parts)
    return {"text": text, "confidence": round(confidence, 3)}
