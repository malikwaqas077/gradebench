"""A short note for the grader. Measurements first. A model only if a key is set.

The model is grok-4.7 on https://api.x.ai/v1/responses. The key is
XAI_API_KEY and stays in the environment. Forty calls a day, then the
offline note. If the call fails, the offline note is what the grader sees.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

import httpx

from gradebench import store

log = logging.getLogger("gradebench")


def offline_note(report: dict) -> str:
    sub = report["subgrades"]
    margins = report["margins"]
    name = (report.get("match") or {}).get("name") or "This card"
    qualifier = f" {report['qualifier']}" if report.get("qualifier") else ""
    ocr = (report.get("ocr") or {}).get("text") or "no title read"
    return (
        f"{name}: front centring {margins['left_pct']:.0f}/{margins['right_pct']:.0f} left-right "
        f"and {margins['top_pct']:.0f}/{margins['bottom_pct']:.0f} top-bottom. "
        f"Suggested {report['suggested_grade']}{qualifier}, from centring {sub['centring']}, "
        f"corners {sub['corners']}, edges {sub['edges']}, surface {sub['surface']}. "
        f"The title read was “{ocr}”. This is a desk suggestion, not an Ace grade."
    )


def explain(report: dict, reviews_path, cap: int, poster=None) -> dict:
    note = offline_note(report)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    used = store.calls_today(reviews_path, day)
    if poster is None and not os.environ.get("XAI_API_KEY"):
        return {"text": note, "source": "offline", "calls_today": used, "cap": cap}
    if used >= cap:
        return {"text": note, "source": "offline", "calls_today": used, "cap": cap, "reason": "daily cap"}
    prompt = (
        "Write two sentences for a trading-card grader. Use only the figures in the note. "
        "British spelling. Do not call it an Ace grade. Do not add defects that are not mentioned.\n\n"
        + note
    )
    try:
        text = (poster or _xai)(prompt).strip()
    except Exception:
        log.warning("grader note fell back to the measurements", exc_info=True)
        return {"text": note, "source": "offline", "calls_today": used, "cap": cap}
    if not text:
        return {"text": note, "source": "offline", "calls_today": used, "cap": cap}
    store.record_call(reviews_path, day)
    return {"text": text[:700], "source": "model", "calls_today": used + 1, "cap": cap}


def _xai(prompt: str) -> str:
    response = httpx.post(
        "https://api.x.ai/v1/responses",
        headers={"Authorization": f"Bearer {os.environ['XAI_API_KEY']}"},
        json={"model": "grok-4.7", "input": prompt},
        timeout=25,
    )
    response.raise_for_status()
    body = response.json()
    if isinstance(body.get("output_text"), str) and body["output_text"].strip():
        return body["output_text"]
    chunks = []
    for item in body.get("output") or []:
        for part in item.get("content") or []:
            if part.get("text"):
                chunks.append(part["text"])
    if not chunks:
        raise RuntimeError("empty model note")
    return "\n".join(chunks)
