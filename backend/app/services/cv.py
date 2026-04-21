"""YOLOv8 + OpenCV face + EasyOCR + Presidio on OCR text."""

from __future__ import annotations

import logging
import re
from typing import Any, Optional

import cv2
import numpy as np

from app.services.nlp import analyze_text, extract_card_candidates

logger = logging.getLogger(__name__)

_yolo_model: Any = None
_easyocr_reader: Any = None
_face_cascade: Optional[cv2.CascadeClassifier] = None

# COCO indices: book=73, laptop=63, cell phone=67, tv=72 — proxy "document/screen"
DOC_LIKE_CLASSES = {63, 67, 72, 73}


def _get_yolo():
    global _yolo_model
    if _yolo_model is None:
        from ultralytics import YOLO

        _yolo_model = YOLO("yolov8n.pt")
    return _yolo_model


def _get_easyocr():
    global _easyocr_reader
    if _easyocr_reader is None:
        import easyocr

        _easyocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    return _easyocr_reader


def _get_face_cascade() -> cv2.CascadeClassifier:
    global _face_cascade
    if _face_cascade is None:
        p = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _face_cascade = cv2.CascadeClassifier(p)
    return _face_cascade


def _decode_image(image_bytes: bytes) -> tuple[Optional[np.ndarray], int, int]:
    arr = np.asarray(bytearray(image_bytes), dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return None, 0, 0
    h, w = img.shape[:2]
    return img, w, h


def analyze_image(image_bytes: bytes) -> tuple[list[dict[str, Any]], list[str], int, int]:
    """
    Run face detection (Haar), YOLO document-like proxies, EasyOCR + Presidio + Luhn on crops/full.
    Returns (detections, warnings, width, height).
    """
    warnings: list[str] = []
    detections: list[dict[str, Any]] = []

    img, w, h = _decode_image(image_bytes)
    if img is None:
        return [], ["DECODE_FAILED"], 0, 0

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    try:
        cascade = _get_face_cascade()
        faces = cascade.detectMultiScale(gray, 1.1, 4, minSize=(40, 40))
        for (x, y, fw, fh) in faces:
            detections.append(
                {
                    "entity_type": "FACE",
                    "source": "image",
                    "confidence": 0.85,
                    "bbox": {"x": int(x), "y": int(y), "width": int(fw), "height": int(fh)},
                    "label": "Face",
                    "explanation": "Detected face region (OpenCV Haar; replace with custom YOLO weights in Phase 2).",
                }
            )
    except Exception as e:
        logger.warning("Face cascade failed: %s", e)
        warnings.append("FACE_DETECTOR_SKIPPED")

    try:
        model = _get_yolo()
        results = model.predict(img, verbose=False, imgsz=640)
        for r in results:
            if r.boxes is None:
                continue
            for box in r.boxes:
                cls_id = int(box.cls[0])
                if cls_id not in DOC_LIKE_CLASSES:
                    continue
                conf = float(box.conf[0])
                xyxy = box.xyxy[0].cpu().numpy()
                x1, y1, x2, y2 = map(int, xyxy)
                detections.append(
                    {
                        "entity_type": "DOCUMENT_LIKE",
                        "source": "image",
                        "confidence": conf,
                        "bbox": {
                            "x": x1,
                            "y": y1,
                            "width": max(1, x2 - x1),
                            "height": max(1, y2 - y1),
                        },
                        "label": "Document or screen (proxy)",
                        "explanation": "YOLO detected laptop, phone, book, or TV — may show sensitive content.",
                    }
                )
    except Exception as e:
        logger.exception("YOLO failed: %s", e)
        warnings.append("YOLO_UNAVAILABLE")

    ocr_text_full = ""
    try:
        reader = _get_easyocr()
        ocr_res = reader.readtext(img)
        parts: list[str] = []
        for _b, text, conf in ocr_res:
            parts.append(text)
            ocr_text_full += text + "\n"
        if ocr_res:
            avg_conf = sum(x[2] for x in ocr_res) / len(ocr_res)
            combined = " ".join(parts)
            presidio_hits = analyze_text(combined, "en")
            for ph in presidio_hits:
                row = dict(ph)
                row["source"] = "ocr"
                row["confidence"] = min(1.0, float(row["confidence"]) * avg_conf)
                row["bbox"] = _full_image_bbox(w, h)
                detections.append(row)
            for masked, conf in extract_card_candidates(combined):
                detections.append(
                    {
                        "entity_type": "CREDIT_CARD",
                        "source": "ocr",
                        "confidence": conf,
                        "bbox": _full_image_bbox(w, h),
                        "label": "Payment card pattern",
                        "explanation": "OCR text matched a Luhn-valid card sequence.",
                    }
                )
            if re.search(r"[A-Z]{3}\s*[-]?\s*\d{3,4}", combined, re.I):
                detections.append(
                    {
                        "entity_type": "LICENSE_PLATE",
                        "source": "ocr",
                        "confidence": 0.55,
                        "bbox": _full_image_bbox(w, h),
                        "label": "Possible license plate",
                        "explanation": "OCR matched a coarse plate-like pattern (validate for your region).",
                    }
                )
    except Exception as e:
        logger.exception("EasyOCR failed: %s", e)
        warnings.append("OCR_UNAVAILABLE")

    return detections, warnings, w, h


def _full_image_bbox(w: int, h: int) -> dict[str, int]:
    return {"x": 0, "y": 0, "width": w, "height": h}
