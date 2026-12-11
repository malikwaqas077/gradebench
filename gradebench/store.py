"""Grader decisions, and the daily count for the optional note."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY,
            sample_id TEXT,
            name TEXT,
            corners INTEGER,
            edges INTEGER,
            surface INTEGER,
            centring INTEGER,
            overall INTEGER,
            qualifier TEXT,
            note TEXT,
            suggestion_json TEXT,
            created TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assistant_calls (
            id INTEGER PRIMARY KEY,
            day TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def add_review(path: Path, row: dict) -> dict:
    created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with _connect(path) as conn:
        cur = conn.execute(
            """
            INSERT INTO reviews (
                sample_id, name, corners, edges, surface, centring,
                overall, qualifier, note, suggestion_json, created
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["sample_id"],
                row.get("name") or "",
                row["corners"],
                row["edges"],
                row["surface"],
                row["centring"],
                row["overall"],
                row.get("qualifier") or "",
                (row.get("note") or "")[:500],
                json.dumps(row.get("suggestion") or {}),
                created,
            ),
        )
        review_id = int(cur.lastrowid)
    saved = dict(row)
    saved["id"] = review_id
    saved["created"] = created
    return saved


def list_reviews(path: Path) -> list[dict]:
    with _connect(path) as conn:
        rows = conn.execute("SELECT * FROM reviews ORDER BY id DESC").fetchall()
    out = []
    for row in rows:
        item = dict(row)
        item["suggestion"] = json.loads(item.pop("suggestion_json") or "{}")
        out.append(item)
    return out


def get_review(path: Path, review_id: int) -> dict | None:
    with _connect(path) as conn:
        row = conn.execute("SELECT * FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if row is None:
        return None
    item = dict(row)
    item["suggestion"] = json.loads(item.pop("suggestion_json") or "{}")
    return item


def calls_today(path: Path, day: str) -> int:
    with _connect(path) as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM assistant_calls WHERE day = ?", (day,)).fetchone()
    return int(row["n"])


def record_call(path: Path, day: str) -> None:
    with _connect(path) as conn:
        conn.execute("INSERT INTO assistant_calls (day) VALUES (?)", (day,))
