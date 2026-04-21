"""SQLite: risk weights and optional user_actions."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

_lock = Lock()
_conn: sqlite3.Connection | None = None

DEFAULT_WEIGHTS: dict[str, tuple[float, str]] = {
    "CREDIT_CARD": (1.0, "Payment card numbers can enable fraud if exposed."),
    "NATIONAL_ID": (0.9, "Government IDs are high-value targets for identity theft."),
    "LICENSE_PLATE": (0.7, "License plates can be used to track or impersonate vehicle owners."),
    "EMAIL_ADDRESS": (0.5, "Email addresses are used for phishing and spam."),
    "PHONE_NUMBER": (0.5, "Phone numbers enable spam and social engineering."),
    "LOCATION": (0.6, "Addresses can enable physical tracking or targeting."),
    "IP_ADDRESS": (0.4, "IP addresses can reveal approximate location or network context."),
    "PERSON": (0.2, "Names alone are often low risk but context matters."),
    "FACE": (0.3, "Faces can identify individuals; context and consent matter."),
    "DOCUMENT_LIKE": (0.4, "Documents or screens may contain sensitive text."),
    "DATE_TIME": (0.15, "Dates can sometimes combine with other data to identify individuals."),
}


def _db_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    data = root / "data"
    data.mkdir(parents=True, exist_ok=True)
    return data / "pra.db"


def get_connection() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            _conn = sqlite3.connect(str(_db_path()), check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _init_schema(_conn)
        return _conn


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS pii_entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_name TEXT UNIQUE NOT NULL,
            risk_weight REAL NOT NULL CHECK (risk_weight >= 0.0 AND risk_weight <= 1.0),
            description TEXT
        );
        CREATE TABLE IF NOT EXISTS user_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            detected_entity TEXT NOT NULL,
            user_response TEXT NOT NULL CHECK (user_response IN ('Applied', 'Ignored')),
            request_id TEXT
        );
        """
    )
    cur = conn.execute("SELECT COUNT(*) FROM pii_entities")
    if cur.fetchone()[0] == 0:
        for name, (w, desc) in DEFAULT_WEIGHTS.items():
            conn.execute(
                "INSERT INTO pii_entities (entity_name, risk_weight, description) VALUES (?, ?, ?)",
                (name, w, desc),
            )
    conn.commit()


def get_weight(entity_type: str) -> tuple[float, str]:
    """Return (weight, description) for entity; fallback to defaults."""
    row = get_connection().execute(
        "SELECT risk_weight, description FROM pii_entities WHERE entity_name = ?",
        (entity_type,),
    ).fetchone()
    if row:
        return float(row["risk_weight"]), (row["description"] or "")
    if entity_type in DEFAULT_WEIGHTS:
        w, d = DEFAULT_WEIGHTS[entity_type]
        return w, d
    return 0.35, "Detected sensitive pattern."


def all_weights() -> dict[str, float]:
    rows = get_connection().execute("SELECT entity_name, risk_weight FROM pii_entities").fetchall()
    return {r["entity_name"]: float(r["risk_weight"]) for r in rows}


def log_user_action(
    detected_entity: str,
    user_response: str,
    request_id: str | None = None,
) -> None:
    """Opt-in only; caller should verify user consent."""
    ts = datetime.now(timezone.utc).isoformat()
    get_connection().execute(
        "INSERT INTO user_actions (timestamp, detected_entity, user_response, request_id) VALUES (?, ?, ?, ?)",
        (ts, detected_entity, user_response, request_id),
    )
    get_connection().commit()
