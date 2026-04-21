from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

Source = Literal["text", "image", "ocr"]
RiskBand = Literal["green", "amber", "red"]


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorDetail


class Span(BaseModel):
    start: int
    end: int


class BBox(BaseModel):
    x: int
    y: int
    width: int
    height: int


class Aggregate(BaseModel):
    risk_score_0_to_10: float
    risk_band: RiskBand
    rationale: str


class TextAnalyzeRequest(BaseModel):
    text: str
    locale: str = "en"
    request_id: Optional[str] = None


class DetectionItem(BaseModel):
    entity_type: str
    source: Source
    confidence: float
    weight: float
    label: str
    explanation: str
    span: Optional[Span] = None
    bbox: Optional[BBox] = None


class TextAnalyzeResponse(BaseModel):
    request_id: str
    detections: list[DetectionItem]
    aggregate: Aggregate


class ImageMeta(BaseModel):
    width: int
    height: int


class ImageAnalyzeResponse(BaseModel):
    request_id: str
    image: ImageMeta
    detections: list[DetectionItem]
    aggregate: Aggregate
    warnings: list[str] = Field(default_factory=list)


class HealthEngines(BaseModel):
    nlp: str
    cv: str
    ocr: str


class HealthResponse(BaseModel):
    status: str
    version: str
    engines: HealthEngines


class TextRedactRequest(BaseModel):
    text: str
    spans: list[Span]
    replacement: str = "[REDACTED]"


class TextRedactResponse(BaseModel):
    text: str
