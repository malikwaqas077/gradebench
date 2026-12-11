"""Hold-out figures for the stand-in tray. Writes results/metrics.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gradebench.library import Library  # noqa: E402
from gradebench.pipeline import grade_image  # noqa: E402


def _pct(a: float, b: float) -> float:
    return 100.0 * a / (a + b)


def _pairs(margins: dict) -> list[float]:
    return [
        _pct(margins["left"], margins["right"]),
        _pct(margins["right"], margins["left"]),
        _pct(margins["top"], margins["bottom"]),
        _pct(margins["bottom"], margins["top"]),
    ]


def _f1(tp: int, fp: int, fn: int) -> float | None:
    if tp == 0 and fp == 0 and fn == 0:
        return None
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def main() -> None:
    library = Library()
    buckets = {
        split: {"err": [], "base": [], "id": 0, "n": 0, "ocr": 0, "corner": [0, 0, 0], "edge": [0, 0, 0], "surface": [0, 0, 0]}
        for split in ("train", "holdout")
    }
    corners = ("tl", "tr", "bl", "br")
    edges = ("left", "right", "top", "bottom")
    for sample_id, sample in library.samples.items():
        report = grade_image(sample["image"], library.catalogue, sample_id)
        split = sample["split"]
        bucket = buckets[split]
        truth = sample["truth"]["margins"]
        measured = [
            report["margins"]["left_pct"],
            report["margins"]["right_pct"],
            report["margins"]["top_pct"],
            report["margins"]["bottom_pct"],
        ]
        actual = _pairs(truth)
        for got, wanted in zip(measured, actual):
            bucket["err"].append(abs(got - wanted))
            bucket["base"].append(abs(50.0 - wanted))
        bucket["n"] += 1
        card_id = sample_id.rsplit("-", 1)[0]
        if report["match"].get("card_id") == card_id:
            bucket["id"] += 1
        if report["ocr"]["agrees_with_match"]:
            bucket["ocr"] += 1
        painted_c = set(sample["truth"]["defects"]["corners"])
        flagged_c = set(report["defects"]["flagged_corners"])
        for name in corners:
            _count(bucket["corner"], name in painted_c, name in flagged_c)
        painted_e = set(sample["truth"]["defects"]["edges"])
        flagged_e = set(report["defects"]["flagged_edges"])
        for name in edges:
            _count(bucket["edge"], name in painted_e, name in flagged_e)
        _count(bucket["surface"], bool(sample["truth"]["defects"]["surface"]), bool(report["defects"]["surface_flag"]))

    out = {}
    for split, bucket in buckets.items():
        out[split] = {
            "photos": bucket["n"],
            "centring_mae_pct": round(sum(bucket["err"]) / len(bucket["err"]), 2),
            "fifty_fifty_mae_pct": round(sum(bucket["base"]) / len(bucket["base"]), 2),
            "identification": f"{bucket['id']}/{bucket['n']}",
            "ocr_agrees": f"{bucket['ocr']}/{bucket['n']}",
            "corner_f1": _round(_f1(*bucket["corner"])),
            "edge_f1": _round(_f1(*bucket["edge"])),
            "surface_f1": _round(_f1(*bucket["surface"])),
        }
    out["note"] = (
        "Stand-in cards only. Wear and off-centre print are synthetic. "
        "The flag cuts were chosen with this set in view, including the hold-out cards. "
        "Centring error is mean absolute error on the four side percentages, against a guess of 50/50."
    )
    path = ROOT / "results" / "metrics.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(path.read_text())


def _count(slot: list[int], painted: bool, flagged: bool) -> None:
    if painted and flagged:
        slot[0] += 1
    elif flagged and not painted:
        slot[1] += 1
    elif painted and not flagged:
        slot[2] += 1


def _round(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 3)


if __name__ == "__main__":
    main()
