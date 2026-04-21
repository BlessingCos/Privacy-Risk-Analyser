"""Presidio text analysis."""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

_analyzer: Any = None


def _get_analyzer():
    global _analyzer
    if _analyzer is None:
        from presidio_analyzer import AnalyzerEngine

        _analyzer = AnalyzerEngine()
    return _analyzer


def analyze_text(text: str, locale: str = "en") -> list[dict[str, Any]]:
    """Return detection dicts aligned with API contract."""
    if not text or not text.strip():
        return []
    try:
        engine = _get_analyzer()
        results = engine.analyze(text=text, language=locale if locale == "en" else "en")
    except Exception as e:
        logger.exception("Presidio analyze failed: %s", e)
        return []

    out: list[dict[str, Any]] = []
    for r in results:
        et = r.entity_type
        conf = float(r.score)
        label = _label_for(et)
        out.append(
            {
                "entity_type": et,
                "source": "text",
                "confidence": conf,
                "span": {"start": int(r.start), "end": int(r.end)},
                "label": label,
                "explanation": f"{label} detected in post text.",
            }
        )
    return out


def _label_for(entity_type: str) -> str:
    return entity_type.replace("_", " ").title()


def luhn_valid(num: str) -> bool:
    digits = re.sub(r"\D", "", num)
    if len(digits) < 13 or len(digits) > 19:
        return False
    arr = [int(x) for x in digits]
    checksum = 0
    parity = len(arr) % 2
    for i, d in enumerate(arr):
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def extract_card_candidates(ocr_text: str) -> list[tuple[str, float]]:
    """Find digit sequences that pass Luhn; return (masked, confidence)."""
    found: list[tuple[str, float]] = []
    for m in re.finditer(r"\b(?:\d[ -]*?){13,19}\b", ocr_text):
        raw = m.group(0)
        if luhn_valid(raw):
            digits = re.sub(r"\D", "", raw)
            masked = digits[:4] + " **** **** " + digits[-4:]
            found.append((masked, 0.92))
    return found
