"""Deterministic risk band thresholds (RISK_MODEL.md)."""

GREEN_MAX = 3.3
AMBER_MAX = 7.0
RAW_CAP = 6.0
SCALE_TO_10 = 10.0 / RAW_CAP

SOURCE_MULTIPLIER = {
    "text": 1.0,
    "image": 1.0,
    "ocr": 0.95,
}


def band_for_score(score: float) -> str:
    if score < GREEN_MAX:
        return "green"
    if score < AMBER_MAX:
        return "amber"
    return "red"
