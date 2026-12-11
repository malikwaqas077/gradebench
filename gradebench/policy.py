"""Ace's published front centring bands, and the OC qualifier.

Source, read 11 Dec 2026: https://acegrading.com/grading-scale

Grade 10 requires centring "less than a 60/40 split", so the larger side
is strictly under 60%.

Grades 9, 8, 7 and 6 say centring must be "greater than" 65/35, 70/30,
75/25 and 80/20. That is read here as the worst split that grade still
accepts: a larger side of 65% still meets the 9 bar.

Grades 5 and 4 use the same 80/20 bar as a 6. The difference on Ace's page
is damage, so centring alone never suggests 5 or 4.

Grades 3, 2 and 1 use 85/15. A split no worse than 85/15, but worse than
80/20, allows a 3. Worse than 85/15 allows a 1, and the report says the
weakest published bar was missed.

This is a reading of a public page, not Ace's internal worksheet.
The rear of the card is not in a single front photograph, so rear bars
are not applied.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CentringGrade:
    grade: int
    missed_weakest_bar: bool
    note: str


def centring_grade(major: float) -> CentringGrade:
    """`major` is the larger side's share of one axis, between 0.5 and 1."""
    if major < 0.5 or major > 1:
        raise ValueError(f"major side must be between 0.5 and 1, got {major}")
    if major < 0.60:
        return CentringGrade(10, False, "Larger side is under 60%, the published Gem Mint bar.")
    if major <= 0.65:
        return CentringGrade(9, False, "Within the published 65/35 Mint bar.")
    if major <= 0.70:
        return CentringGrade(8, False, "Within the published 70/30 Near Mint-Mint bar.")
    if major <= 0.75:
        return CentringGrade(7, False, "Within the published 75/25 Near Mint bar.")
    if major <= 0.80:
        return CentringGrade(6, False, "Within the published 80/20 bar. Centring alone does not separate a 6 from a 5 or a 4.")
    if major <= 0.85:
        return CentringGrade(3, False, "Worse than 80/20 and within 85/15, so the best published grade is a 3.")
    return CentringGrade(1, True, "Worse than the published 85/15 bar.")


def off_centre(centring: int, corners: int, edges: int, surface: int) -> bool:
    """OC when the centring grade is two or more below the other three.

    Ace's page: the qualifier is used when centring is two grades or more
    below the overall grade, and the overall grade is then not pulled down
    as far. The other three subgrades stand in for that "overall" here,
    because a strict minimum would make the flag impossible.
    """
    others = min(corners, edges, surface)
    return centring <= others - 2


def suggested_overall(centring: int, corners: int, edges: int, surface: int) -> tuple[int, str]:
    """Returns (grade, qualifier). Qualifier is '' or 'OC'."""
    if off_centre(centring, corners, edges, surface):
        return min(corners, edges, surface), "OC"
    return min(centring, corners, edges, surface), ""


def wear_grade(fraction: float, kind: str) -> int:
    """A stated heuristic from a measured fraction. Not Ace's eye.

    Cuts are fixed in code so a hold-out photo cannot move them.
    """
    if kind not in {"corner", "edge", "surface"}:
        raise ValueError(kind)
    bands = {
        "corner": (0.02, 0.06, 0.12, 0.20, 0.32),
        "edge": (0.015, 0.05, 0.10, 0.18, 0.28),
        "surface": (0.002, 0.004, 0.008, 0.014, 0.022),
    }[kind]
    grades = (10, 9, 8, 7, 6, 4)
    for limit, grade in zip(bands, grades):
        if fraction < limit:
            return grade
    return grades[-1]
