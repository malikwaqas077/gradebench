"""One card, from the bench photograph to a suggestion the grader can override."""

from __future__ import annotations

import base64
import logging
from difflib import SequenceMatcher

import cv2
import numpy as np

from gradebench.defects import heatmap, measure_defects
from gradebench.geometry import NoCard, measure_margins, warp_card
from gradebench.identify import Catalogue
from gradebench.ocr_read import read_title
from gradebench.policy import centring_grade, suggested_overall, wear_grade

log = logging.getLogger("gradebench")

LIMITS = [
    "The committed cards are original stand-ins. They are not Ace submissions and not a published trading-card set.",
    "Wear, the off-centre print and the bench photograph are synthetic, with a known answer, so the error can be measured.",
    "Centring uses Ace's published front bands. The rear of the card is not in the photograph, so the rear bars are not applied.",
    "A pale mark on the print stands in for a surface rub. Print lines, dents and foil scratches need Ace's own photographs.",
    "Millimetres assume a 63 mm card after the warp. This is not the 1/1000 mm stage described on Ace's scale page.",
    "The suggestion is decision support. The draft label is not an Ace certification, and the grader's override is what is stored.",
]


def grade_image(image_bgr: np.ndarray, catalogue: Catalogue, sample_id: str | None = None) -> dict:
    try:
        card = warp_card(image_bgr)
        margins = measure_margins(card)
    except NoCard as exc:
        raise NoCard(str(exc)) from exc
    defects = measure_defects(card, margins)
    match = catalogue.match(card)
    ocr = read_title(card, margins)
    agreed = _agrees(ocr["text"], match.get("name"))
    centring = centring_grade(float(margins["major"]))
    sub = {
        "centring": centring.grade,
        "corners": wear_grade(defects["corner_fraction"], "corner"),
        "edges": wear_grade(defects["edge_fraction"], "edge"),
        "surface": wear_grade(defects["surface"], "surface"),
    }
    overall, qualifier = suggested_overall(sub["centring"], sub["corners"], sub["edges"], sub["surface"])
    overlay = heatmap(card, margins, defects)
    ok, png = cv2.imencode(".png", overlay)
    if not ok:
        raise RuntimeError("could not encode the overlay")
    log.info("graded sample=%s match=%s grade=%s%s", sample_id, match.get("card_id"), overall, qualifier)
    return {
        "sample_id": sample_id,
        "margins": margins,
        "centring_note": centring.note,
        "missed_weakest_bar": centring.missed_weakest_bar,
        "defects": defects,
        "match": match,
        "ocr": {**ocr, "agrees_with_match": agreed},
        "subgrades": sub,
        "suggested_grade": overall,
        "qualifier": qualifier,
        "overlay_png": base64.b64encode(png.tobytes()).decode("ascii"),
        "limits": LIMITS,
    }


def _agrees(ocr_text: str, name: str | None) -> bool:
    if not ocr_text or not name:
        return False
    return SequenceMatcher(None, _norm(ocr_text), _norm(name)).ratio() >= 0.72


def _norm(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())
