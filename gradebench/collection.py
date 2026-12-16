"""Original travel-poster prints with a common reverse and known reference art."""

import math
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .config import FONT
from .synthetic import _paint_defects, place_on_bench
from .identify import Entry, Catalogue
from .library import get_library

TITLES = [
    "Solstice Ridge",
    "Tidal Orbit",
    "Juniper Pass",
    "Aurora Bay",
    "Ember Valley",
    "Winter Moon",
]
PALETTES = [
    ("#133653", "#ed8462", "#ffdb8c", "#165268", "#0c273e"),
    ("#182442", "#a692ee", "#bdeee0", "#3f699c", "#181e46"),
    ("#0e4c55", "#70c5a0", "#ffe597", "#19655e", "#0b343f"),
    ("#252e74", "#44cbd6", "#fff1b0", "#265c94", "#102349"),
    ("#722f46", "#ed7850", "#ffcc6a", "#973736", "#311d36"),
    ("#183753", "#89b9cd", "#ffe2c5", "#36688c", "#152e47"),
]


def font(n):
    return ImageFont.truetype(str(FONT), n)


def rgb(s):
    return np.array(list(bytes.fromhex(s[1:])))


def render(i, back=False, worn=False):
    rng = np.random.default_rng(610 + i)
    a, b, c, d, e = PALETTES[i]
    sky = np.linspace(rgb(a), rgb(b), 760).astype("uint8")
    art = Image.fromarray(np.repeat(sky[:, None, :], 530, axis=1))
    pen = ImageDraw.Draw(art)
    if back:
        pen.rectangle((0, 0, 529, 759), fill=e)
        for r in range(20, 356, 14):
            pen.ellipse((265 - r, 380 - r, 265 + r, 380 + r), outline=d, width=3)
        for t in range(0, 360, 15):
            u = math.radians(t)
            pen.line(
                (265, 380, 265 + 290 * math.cos(u), 380 + 290 * math.sin(u)),
                fill=b,
                width=2,
            )
        pen.ellipse((125, 240, 405, 520), fill=a, outline=c, width=5)
        pen.text((265, 357), "ATLAS", font=font(54), anchor="mm", fill=c)
        pen.text(
            (265, 419),
            "F I E L D   N O T E S",
            font=font(16),
            anchor="mm",
            fill="#ffffff",
        )
    else:
        for j in range(56):
            x, y = rng.integers([12, 128], [520, 450])
            r = int(rng.choice([1, 2, 3]))
            pen.ellipse((x - r, y - r, x + r, y + r), fill=c)
        x = 170 + int(rng.integers(0, 190))
        y = 304 + i * 9
        pen.ellipse((x - 115, y - 115, x + 115, y + 115), fill=c)
        for r in [135, 145, 200]:
            pen.ellipse((x - r, y - r, x + r, y + r), outline=c, width=2)
        for n, tone in enumerate([b, d, a, e]):
            pts = [
                (j * 44, int(394 + n * 65 + rng.integers(-99, 36))) for j in range(14)
            ]
            pen.polygon(pts + [(530, 760), (0, 760)], fill=tone)
            pen.line(pts, fill=c, width=2)
        for k in range(23):
            x = int(rng.integers(0, 530))
            y = int(rng.integers(560, 695))
            w = int(rng.integers(9, 36))
            for j in range(3):
                pen.polygon(
                    [
                        (x, y - 4 * w + j * w),
                        (x - w * (0.6 + j * 0.2), y - 2 * w + j * w),
                        (x + w * (0.6 + j * 0.2), y - 2 * w + j * w),
                    ],
                    fill=e,
                )
        pen.text((28, 24), "A T L A S    /    S E R I E S   0 1", font=font(16), fill=c)
        pen.text((25, 62), TITLES[i], font=font(43), fill="#fff7e7")
        pen.line((24, 680, 505, 680), fill=c, width=2)
        pen.text((25, 705), f"{i + 1:03}/006", font=font(23), fill=c)
        pen.text(
            (500, 705), "FIELD NOTES   •   2026", font=font(19), anchor="ra", fill=c
        )
    pen.rectangle((1, 1, 528, 758), outline=c, width=5)
    card = Image.new("RGB", (630, 880), "#111621")
    left = 72 if worn else 50
    card.paste(art, (left, 60))
    image = cv2.cvtColor(np.asarray(card), cv2.COLOR_RGB2BGR)
    if worn:
        _paint_defects(
            image,
            (left, 100 - left, 60, 60),
            {"corners": ["tl"], "edges": ["right"], "surface": True},
            700 + i,
        )
    return image


@lru_cache(maxsize=1)
def entries():
    return [
        Entry(
            f"atlas-{i}",
            n,
            render(i),
            dict(
                series="Atlas · Field Notes",
                number=f"{i + 1:03}/006",
                language="English",
                variant="Standard",
            ),
        )
        for i, n in enumerate(TITLES)
    ] + [
        Entry(
            s.card_id,
            s.name,
            s.clean,
            dict(
                series="Studio studies",
                number=f"{i:03}/200",
                language="English",
                variant="Standard",
            ),
        )
        for i, s in enumerate(get_library().specimens)
    ]


@lru_cache(maxsize=1)
def index():
    return Catalogue(entries())


def sample(k, side):
    if k.startswith("atlas-"):
        i = int(k.split("-")[1])
        if not 0 <= i < len(TITLES):
            raise KeyError(k)
        return place_on_bench(
            render(i, side == "back", i % 2 == 0 and side == "front"), 6000 + i
        )
    if side == "back":
        raise KeyError(k)
    return get_library().get(k)["image"]
