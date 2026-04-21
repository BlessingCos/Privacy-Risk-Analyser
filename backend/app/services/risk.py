"""Aggregate risk score (RISK_MODEL.md)."""

from __future__ import annotations

from typing import Any

from app.risk_thresholds import RAW_CAP, SCALE_TO_10, SOURCE_MULTIPLIER, band_for_score
from app.services.database import get_weight


def _raw_contribution(it: dict[str, Any]) -> float:
    w = it.get("weight", 0.35)
    c = min(1.0, float(it.get("confidence", 0.0)))
    src = it.get("source", "text")
    m = SOURCE_MULTIPLIER.get(src, 1.0)
    return w * c * m


def _dedupe_text_detections(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Same character span: keep highest raw contribution."""
    by_key: dict[tuple[int, int], dict[str, Any]] = {}
    for it in items:
        sp = it.get("span")
        if not sp:
            continue
        key = (int(sp["start"]), int(sp["end"]))
        prev = by_key.get(key)
        if prev is None or _raw_contribution(it) > _raw_contribution(prev):
            by_key[key] = it
    span_kept = list(by_key.values())
    no_span = [i for i in items if not i.get("span")]
    return no_span + span_kept


def aggregate_score(detections: list[dict[str, Any]]) -> tuple[float, str]:
    """
    Sum raw contributions, cap at RAW_CAP, map to 0..10, return (score, rationale).
    """
    if not detections:
        return 0.0, "No sensitive entities detected."

    items = _dedupe_text_detections(detections)
    r = sum(_raw_contribution(i) for i in items)
    r_capped = min(r, RAW_CAP)
    score = round(min(10.0, r_capped * SCALE_TO_10), 1)

    types = sorted({d["entity_type"] for d in detections})
    rationale = ", ".join(types[:5])
    if len(types) > 5:
        rationale += ", …"
    rationale = f"Based on: {rationale}."

    return score, rationale


def enrich_detection(d: dict[str, Any]) -> dict[str, Any]:
    et = d.get("entity_type", "UNKNOWN")
    w, desc = get_weight(et)
    d["weight"] = w
    if not d.get("explanation"):
        d["explanation"] = desc[:200] if desc else f"Detected {et}."
    return d


def band(score: float) -> str:
    return band_for_score(score)
