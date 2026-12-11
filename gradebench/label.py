"""A draft slab label. It says it is a draft, on the label itself."""

from __future__ import annotations

import html


def label_svg(review: dict) -> str:
    name = html.escape(review.get("name") or "Unmatched card")
    qualifier = review.get("qualifier") or ""
    grade = f"{review['overall']} {qualifier}".strip()
    note = html.escape((review.get("note") or "No grader note.")[:140])
    created = html.escape(review.get("created") or "")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="420" height="260" viewBox="0 0 420 260">
  <rect width="420" height="260" rx="14" fill="#f6f0e4"/>
  <rect x="14" y="14" width="392" height="232" rx="8" fill="none" stroke="#1c1916" stroke-width="1.5"/>
  <text x="32" y="44" font-family="Georgia, serif" font-size="13" letter-spacing="2" fill="#8a5a32">GRADEBENCH DRAFT</text>
  <text x="32" y="78" font-family="Georgia, serif" font-size="22" fill="#1c1916">{name}</text>
  <text x="32" y="118" font-family="Georgia, serif" font-size="42" fill="#1c1916">{html.escape(grade)}</text>
  <text x="32" y="148" font-family="Georgia, serif" font-size="14" fill="#3d3832">Centring {review['centring']} · Corners {review['corners']} · Edges {review['edges']} · Surface {review['surface']}</text>
  <text x="32" y="178" font-family="Georgia, serif" font-size="13" fill="#3d3832">{note}</text>
  <text x="32" y="214" font-family="Georgia, serif" font-size="12" fill="#8a5a32">Not an Ace certification. {created}</text>
</svg>
"""
