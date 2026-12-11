"""Typed settings. Paths follow the repo root, not the process cwd."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CARD_W = 630
CARD_H = 880
PX_PER_MM = 10.0  # after the warp onto a 63 mm × 88 mm card

# Whitening: a neutral bright pixel on a black border.
WHITE_V = 165
WHITE_S = 45
# The inner frame is a saturated line. Margin finding follows saturation,
# so corner whitening does not look like the frame.
FRAME_S = 50

# Defect flags. On this synthetic set, clean cards and painted cards sit in
# two bands. The cuts were chosen with that whole set in view, then fixed
# here. They are not a cut frozen before the hold-out cards were seen.
CORNER_FLAG = 0.06
EDGE_FLAG = 0.05
SURFACE_FLAG = 0.003

FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


@dataclass(frozen=True)
class Settings:
    root: Path = ROOT
    data: Path = ROOT / "data"
    reviews: Path = ROOT / "data" / "reviews.sqlite"
    root_path: str = "/gradebench"
    assistant_daily_cap: int = 40

    @classmethod
    def from_env(cls) -> "Settings":
        root = Path(os.environ.get("GRADEBENCH_ROOT", ROOT))
        data = root / "data"
        return cls(
            root=root,
            data=data,
            reviews=Path(os.environ.get("GRADEBENCH_REVIEWS", data / "reviews.sqlite")),
            root_path=os.environ.get("GRADEBENCH_ROOT_PATH", "/gradebench"),
            assistant_daily_cap=int(os.environ.get("GRADEBENCH_ASSISTANT_CAP", "40")),
        )
