"""OpenCV blur and text redaction."""

from __future__ import annotations

import json
from typing import Any

import cv2
import numpy as np


def blur_regions(
    image_bytes: bytes,
    regions: list[dict[str, Any]],
    blur_strength: int = 15,
) -> bytes:
    """Apply Gaussian blur to axis-aligned regions; return JPEG bytes."""
    arr = np.asarray(bytearray(image_bytes), dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image")

    k = blur_strength if blur_strength % 2 == 1 else blur_strength + 1
    h, w = img.shape[:2]
    for r in regions:
        x = max(0, int(r["x"]))
        y = max(0, int(r["y"]))
        rw = max(1, int(r["width"]))
        rh = max(1, int(r["height"]))
        x2 = min(w, x + rw)
        y2 = min(h, y + rh)
        roi = img[y:y2, x:x2]
        if roi.size == 0:
            continue
        blurred = cv2.GaussianBlur(roi, (k, k), 0)
        img[y:y2, x:x2] = blurred

    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if not ok:
        raise ValueError("Encode failed")
    return buf.tobytes()


def redact_spans(text: str, spans: list[dict[str, int]], replacement: str) -> str:
    spans_sorted = sorted(spans, key=lambda s: s["start"], reverse=True)
    out = text
    for sp in spans_sorted:
        a, b = int(sp["start"]), int(sp["end"])
        if 0 <= a < b <= len(out):
            out = out[:a] + replacement + out[b:]
    return out


def parse_regions_json(regions_raw: str) -> list[dict[str, Any]]:
    data = json.loads(regions_raw)
    if not isinstance(data, list):
        raise ValueError("regions must be a JSON array")
    return data
