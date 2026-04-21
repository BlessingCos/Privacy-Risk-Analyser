"""FastAPI application — API_CONTRACT.md."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from starlette.requests import Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app import config
from app.schemas import (
    Aggregate,
    ErrorDetail,
    ErrorResponse,
    HealthEngines,
    HealthResponse,
    ImageAnalyzeResponse,
    ImageMeta,
    TextAnalyzeRequest,
    TextAnalyzeResponse,
    TextRedactRequest,
    TextRedactResponse,
)
from app.services import cv, database, mitigation, nlp, risk

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Privacy Risk Analyzer", version=config.API_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


class MaxBodyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        cl = request.headers.get("content-length")
        ct = request.headers.get("content-type") or ""
        if cl and request.method == "POST":
            try:
                n = int(cl)
                if "multipart/form-data" in ct:
                    if n > config.MAX_IMAGE_BYTES:
                        return JSONResponse(
                            status_code=413,
                            content=_err("PAYLOAD_TOO_LARGE", "Upload too large").model_dump(),
                        )
                elif n > config.MAX_JSON_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content=_err("PAYLOAD_TOO_LARGE", "JSON body too large").model_dump(),
                    )
            except ValueError:
                pass
        return await call_next(request)


app.add_middleware(MaxBodyMiddleware)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def _err(code: str, message: str, details: dict | None = None) -> ErrorResponse:
    return ErrorResponse(error=ErrorDetail(code=code, message=message, details=details or {}))


@app.exception_handler(HTTPException)
async def http_exc_handler(request: Request, exc: HTTPException):
    code = "BAD_REQUEST"
    if exc.status_code == 413:
        code = "PAYLOAD_TOO_LARGE"
    elif exc.status_code == 415:
        code = "UNSUPPORTED_MEDIA_TYPE"
    elif exc.status_code == 422:
        code = "UNPROCESSABLE_ENTITY"
    elif exc.status_code == 503:
        code = "SERVICE_UNAVAILABLE"
    return JSONResponse(
        status_code=exc.status_code,
        content=_err(code, str(exc.detail)).model_dump(),
    )


_nlp_ok = True
_cv_ok = True
_ocr_ok = True


@app.get("/demo", include_in_schema=False)
async def demo_page():
    """Static demo page for textarea + file input (extension testing)."""
    path = STATIC_DIR / "demo.html"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="demo.html not found")
    return FileResponse(path, media_type="text/html")


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        version=config.API_VERSION,
        engines=HealthEngines(
            nlp="ready" if _nlp_ok else "unavailable",
            cv="ready" if _cv_ok else "degraded",
            ocr="ready" if _ocr_ok else "degraded",
        ),
    )


@app.post("/analyze/text", response_model=TextAnalyzeResponse)
def analyze_text_ep(body: TextAnalyzeRequest):
    global _nlp_ok
    rid = body.request_id or str(uuid.uuid4())
    try:
        raw = nlp.analyze_text(body.text, body.locale)
    except Exception as e:
        logger.exception(e)
        _nlp_ok = False
        raise HTTPException(status_code=503, detail="NLP engine unavailable") from e

    detections = [risk.enrich_detection(dict(d)) for d in raw]
    score, rationale = risk.aggregate_score(detections)
    band = risk.band(score)
    return TextAnalyzeResponse(
        request_id=rid,
        detections=[_det_item(d) for d in detections],
        aggregate=Aggregate(risk_score_0_to_10=score, risk_band=band, rationale=rationale),
    )


def _det_item(d: dict[str, Any]) -> dict[str, Any]:
    """Strip for response model."""
    return {k: v for k, v in d.items() if v is not None}


ALLOWED_IMAGE_CT = {"image/jpeg", "image/png", "image/webp"}


@app.post("/analyze/image", response_model=ImageAnalyzeResponse)
async def analyze_image_ep(
    file: UploadFile = File(...),
    request_id: str | None = Form(None),
):
    global _cv_ok, _ocr_ok
    rid = request_id or str(uuid.uuid4())
    ct = (file.content_type or "").split(";")[0].strip().lower()
    if ct not in ALLOWED_IMAGE_CT:
        raise HTTPException(status_code=415, detail=f"Unsupported type: {ct}")

    data = await file.read()
    if len(data) > config.MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image too large")

    try:
        raw_dets, warnings, iw, ih = cv.analyze_image(data)
    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=503, detail="CV pipeline failed") from e

    if any("OCR_UNAVAILABLE" in w for w in warnings):
        _ocr_ok = False
    if any("YOLO_UNAVAILABLE" in w for w in warnings):
        _cv_ok = False

    detections = [risk.enrich_detection(dict(d)) for d in raw_dets]
    score, rationale = risk.aggregate_score(detections)
    band = risk.band(score)

    return ImageAnalyzeResponse(
        request_id=rid,
        image=ImageMeta(width=iw, height=ih),
        detections=[_det_item(d) for d in detections],
        aggregate=Aggregate(risk_score_0_to_10=score, risk_band=band, rationale=rationale),
        warnings=warnings,
    )


@app.post("/mitigate/image-blur")
async def mitigate_blur(
    file: UploadFile = File(...),
    regions: str = Form(...),
    blur_strength: int = Form(15),
):
    ct = (file.content_type or "").split(";")[0].strip().lower()
    if ct not in ALLOWED_IMAGE_CT:
        raise HTTPException(status_code=415, detail=f"Unsupported type: {ct}")
    data = await file.read()
    if len(data) > config.MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image too large")
    try:
        regs = mitigation.parse_regions_json(regions)
        out = mitigation.blur_regions(data, regs, blur_strength=blur_strength)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return Response(content=out, media_type="image/jpeg")


@app.post("/mitigate/text-redact", response_model=TextRedactResponse)
def mitigate_redact(body: TextRedactRequest):
    try:
        t = mitigation.redact_spans(
            body.text,
            [s.model_dump() for s in body.spans],
            body.replacement,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return TextRedactResponse(text=t)


@app.post("/log-action")
def log_action(
    detected_entity: str = Form(...),
    user_response: str = Form(...),
    request_id: str | None = Form(None),
    opt_in: bool = Form(False),
):
    if not opt_in:
        return {"ok": True, "logged": False}
    if user_response not in ("Applied", "Ignored"):
        raise HTTPException(status_code=400, detail="user_response must be Applied or Ignored")
    database.log_user_action(detected_entity, user_response, request_id)
    return {"ok": True, "logged": True}
