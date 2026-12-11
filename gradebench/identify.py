"""Match a squared card to the catalogue with ORB features.

Feature matching is the right tool when the question is "which printing is
this". A semantic embedding would answer a different question. The second
best score is kept so a close call is visible to the grader.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Entry:
    card_id: str
    name: str
    image: np.ndarray
    meta: dict


class Catalogue:
    def __init__(self, entries: list[Entry]):
        self.orb = cv2.ORB_create(nfeatures=900)
        self.entries: list[tuple[Entry, np.ndarray | None]] = []
        for entry in entries:
            gray = cv2.cvtColor(entry.image, cv2.COLOR_BGR2GRAY)
            _, des = self.orb.detectAndCompute(gray, None)
            self.entries.append((entry, des))
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)

    def match(self, card_bgr: np.ndarray) -> dict:
        gray = cv2.cvtColor(card_bgr, cv2.COLOR_BGR2GRAY)
        _, des = self.orb.detectAndCompute(gray, None)
        scores: list[tuple[Entry, int]] = []
        for entry, known in self.entries:
            scores.append((entry, _good_matches(self.matcher, des, known)))
        scores.sort(key=lambda item: item[1], reverse=True)
        best, best_n = scores[0]
        second_n = scores[1][1] if len(scores) > 1 else 0
        confident = best_n >= 12 and best_n >= second_n + 4
        return {
            "card_id": best.card_id if confident else None,
            "name": best.name if confident else None,
            "good_matches": best_n,
            "second_matches": second_n,
            "confident": confident,
            "candidates": [
                {"card_id": entry.card_id, "name": entry.name, "good_matches": n}
                for entry, n in scores[:3]
            ],
        }


def _good_matches(matcher: cv2.BFMatcher, query, known) -> int:
    if query is None or known is None or len(query) < 2 or len(known) < 2:
        return 0
    pairs = matcher.knnMatch(query, known, k=2)
    good = 0
    for pair in pairs:
        if len(pair) < 2:
            continue
        first, second = pair
        if first.distance < 0.75 * second.distance:
            good += 1
    return good
