"""Original stand-in cards with known centring and known wear.

These are not Ace submissions and not reproductions of published cards.
A black border is used because whitening is a light mark on a dark edge.
The inner frame is a saturated line so the margin scan can find it even
when a corner has been whitened.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from gradebench.config import CARD_H, CARD_W, FONT

NAMES = [
    "Northline Heron",
    "Copper Archive",
    "Glass Orchard",
    "Harbour Index",
    "Quiet Lantern",
    "Marrow Street",
    "Paper Compass",
    "Low Tide Press",
    "Kindling Yard",
    "Sable Meridian",
    "Orchard Ledger",
    "Bright Kettle",
    "Fern Circuit",
    "Amber Causeway",
    "Little Gantries",
    "Wool Market",
]

# Worn-photo margins (left, right, top, bottom), chosen to land on
# published bars: 10 is not in this list; the clean photo is the even one.
WORN = [
    (64, 36, 58, 54),  # 64/36 -> 9
    (70, 32, 60, 56),  # 8
    (76, 28, 62, 54),  # 7
    (82, 24, 64, 52),  # 6
    (90, 22, 70, 46),  # 3
    (100, 16, 78, 38),  # 1
    (66, 36, 80, 36),  # vertical is the worse axis, about 8
    (58, 50, 60, 56),  # still a 10 on centring, wear is the point
    (72, 34, 58, 58),
    (78, 30, 66, 50),
    (84, 26, 60, 56),
    (92, 24, 68, 48),
    (63, 37, 57, 55),
    (74, 32, 64, 52),
    (88, 24, 72, 44),
    (96, 18, 80, 36),
]


@dataclass
class Specimen:
    card_id: str
    name: str
    split: str
    clean: np.ndarray
    photo: np.ndarray
    worn: np.ndarray
    clean_margins: dict
    worn_margins: dict
    defects: dict


def _font(size: int) -> ImageFont.ImageFont:
    return ImageFont.truetype(str(FONT), size)


def _art(rng: np.random.Generator, width: int, height: int) -> np.ndarray:
    canvas = np.zeros((height, width, 3), dtype=np.uint8)
    hue = int(rng.integers(0, 180))
    canvas[:] = cv2.cvtColor(np.uint8([[[hue, 140, 80]]]), cv2.COLOR_HSV2BGR)[0, 0]
    for _ in range(8):
        colour_hsv = np.uint8([[[int(rng.integers(0, 180)), int(rng.integers(100, 220)), int(rng.integers(70, 170))]]])
        colour = tuple(int(v) for v in cv2.cvtColor(colour_hsv, cv2.COLOR_HSV2BGR)[0, 0])
        kind = int(rng.integers(0, 3))
        if kind == 0:
            centre = (int(rng.integers(0, width)), int(rng.integers(0, height)))
            radius = int(rng.integers(18, 70))
            cv2.circle(canvas, centre, radius, colour, -1)
        elif kind == 1:
            p1 = (int(rng.integers(0, width)), int(rng.integers(0, height)))
            p2 = (int(rng.integers(0, width)), int(rng.integers(0, height)))
            cv2.rectangle(canvas, p1, p2, colour, -1)
        else:
            pts = np.array(
                [[int(rng.integers(0, width)), int(rng.integers(0, height))] for _ in range(3)]
            )
            cv2.fillPoly(canvas, [pts], colour)
    return cv2.GaussianBlur(canvas, (11, 11), 0)


def render_card(name: str, margins: tuple[int, int, int, int], seed: int, defects: dict | None = None) -> np.ndarray:
    left, right, top, bottom = margins
    card = np.zeros((CARD_H, CARD_W, 3), dtype=np.uint8)
    card[:] = (18, 18, 18)
    x0, y0 = left, top
    x1, y1 = CARD_W - right, CARD_H - bottom
    art = _art(np.random.default_rng(seed), x1 - x0, y1 - y0)
    card[y0:y1, x0:x1] = art
    # Saturated frame, 4 px, sitting on the inner edge of the border.
    cv2.rectangle(card, (x0, y0), (x1 - 1, y1 - 1), (40, 170, 220), 4)
    image = Image.fromarray(cv2.cvtColor(card, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(image)
    draw.rectangle([x0 + 8, y0 + 8, x1 - 8, y0 + 52], fill=(12, 16, 28))
    draw.text((x0 + 16, y0 + 14), name, font=_font(26), fill=(245, 242, 234))
    number = f"{seed % 200:03d}/200"
    draw.text((x0 + 16, y1 - 36), number, font=_font(18), fill=(245, 242, 234))
    card = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    if defects:
        _paint_defects(card, margins, defects, seed)
    return card


def _paint_defects(card: np.ndarray, margins: tuple[int, int, int, int], defects: dict, seed: int) -> None:
    rng = np.random.default_rng(seed + 17)
    left, right, top, bottom = margins
    h, w = card.shape[:2]
    corners = {
        "tl": (0, 0, int(left * 0.7), int(top * 0.7)),
        "tr": (w - int(right * 0.7), 0, w, int(top * 0.7)),
        "bl": (0, h - int(bottom * 0.7), int(left * 0.7), h),
        "br": (w - int(right * 0.7), h - int(bottom * 0.7), w, h),
    }
    for name in defects.get("corners", []):
        x0, y0, x1, y1 = corners[name]
        _scuff(card, x0, y0, x1, y1, rng)
    edges = {
        "left": (2, int(h * 0.22), max(3, int(left * 0.45)), int(h * 0.78)),
        "right": (w - max(3, int(right * 0.45)), int(h * 0.22), w - 2, int(h * 0.78)),
        "top": (int(w * 0.22), 2, int(w * 0.78), max(3, int(top * 0.45))),
        "bottom": (int(w * 0.22), h - max(3, int(bottom * 0.45)), int(w * 0.78), h - 2),
    }
    for name in defects.get("edges", []):
        x0, y0, x1, y1 = edges[name]
        _scuff(card, x0, y0, x1, y1, rng)
    if defects.get("surface"):
        x0, y0 = left + 30, top + 80
        x1, y1 = w - right - 30, h - bottom - 30
        centre = (int(rng.integers(x0, x1)), int(rng.integers(y0, y1)))
        cv2.ellipse(card, centre, (34, 16), float(rng.uniform(0, 180)), 0, 360, (236, 236, 240), -1)


def _scuff(card: np.ndarray, x0: int, y0: int, x1: int, y1: int, rng: np.random.Generator) -> None:
    x0, x1 = sorted((max(0, x0), min(card.shape[1], x1)))
    y0, y1 = sorted((max(0, y0), min(card.shape[0], y1)))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    patch = card[y0:y1, x0:x1]
    mask = rng.random(patch.shape[:2]) > 0.35
    light = rng.integers(190, 245, size=patch.shape, dtype=np.uint8)
    patch[mask] = light[mask]


def place_on_bench(card: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed + 3)
    bench = np.zeros((1200, 900, 3), dtype=np.uint8)
    wood = np.array([78, 104, 132], dtype=np.uint8)  # BGR, a mid brown
    bench[:] = wood
    noise = rng.integers(-12, 13, size=bench.shape, dtype=np.int16)
    bench = np.clip(bench.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    angle = float(rng.uniform(-7, 7))
    scale = 0.72
    matrix = cv2.getRotationMatrix2D((CARD_W / 2, CARD_H / 2), angle, scale)
    matrix[0, 2] += 140 + float(rng.uniform(-12, 12))
    matrix[1, 2] += 160 + float(rng.uniform(-12, 12))
    warped = cv2.warpAffine(card, matrix, (900, 1200))
    mask = cv2.warpAffine(np.full(card.shape[:2], 255, np.uint8), matrix, (900, 1200))
    bench[mask > 0] = warped[mask > 0]
    return bench


def defects_for(index: int) -> dict:
    # Two off-centre cards are otherwise clean, so the OC qualifier has
    # something to say: centring is the only thing wrong.
    if index in (4, 5):
        return {"corners": [], "edges": [], "surface": False}
    corners = []
    if index % 2 == 0:
        corners.append("tl")
    if index % 3 == 0:
        corners.append("br")
    edges = ["bottom"] if index % 2 == 0 else ["left"]
    return {"corners": corners, "edges": edges, "surface": index % 4 != 1}


def build_set() -> list[Specimen]:
    even = (50, 50, 62, 62)
    specimens = []
    for i, name in enumerate(NAMES):
        card_id = f"card-{i:02d}"
        split = "holdout" if i >= 12 else "train"
        clean = render_card(name, even, seed=2000 + i, defects=None)
        worn_margins = WORN[i]
        defects = defects_for(i)
        worn_card = render_card(name, worn_margins, seed=2000 + i, defects=defects)
        specimens.append(
            Specimen(
                card_id=card_id,
                name=name,
                split=split,
                clean=clean,
                photo=place_on_bench(clean, 3000 + i),
                worn=place_on_bench(worn_card, 4000 + i),
                clean_margins={"left": even[0], "right": even[1], "top": even[2], "bottom": even[3]},
                worn_margins={
                    "left": worn_margins[0],
                    "right": worn_margins[1],
                    "top": worn_margins[2],
                    "bottom": worn_margins[3],
                },
                defects=defects,
            )
        )
    return specimens
