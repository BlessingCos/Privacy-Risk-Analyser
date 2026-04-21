# API Contract — Local FastAPI Service

**Base URL:** `http://127.0.0.1:8000` (configurable port; default 8000)  
**Protocol:** HTTPS not required for localhost; production packaging may add TLS for IPC if needed.

---

## 1. Common Conventions

### 1.1 Content type

- JSON: `application/json`
- Image upload: `multipart/form-data` with field `file` (and optional JSON fields).

### 1.2 Limits (recommended defaults)

| Constraint | Default | Notes |
|------------|---------|--------|
| Max JSON body | 1 MB | Text posts |
| Max image upload | 15 MB | Tunable |
| Image formats | `image/jpeg`, `image/png`, `image/webp` | Reject others with 415 |
| OCR timeout | 30 s | Return partial detections + warning if policy allows |

### 1.3 Error envelope

All error responses use:

```json
{
  "error": {
    "code": "STRING_CODE",
    "message": "Human-readable message",
    "details": {}
  }
}
```

| HTTP | `code` | When |
|------|--------|------|
| 400 | `BAD_REQUEST` | Malformed JSON, missing fields |
| 413 | `PAYLOAD_TOO_LARGE` | Over size limit |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | Wrong MIME for image |
| 422 | `UNPROCESSABLE_ENTITY` | Validation failed (Pydantic) |
| 503 | `SERVICE_UNAVAILABLE` | Model not loaded / warm-up failed |

---

## 2. Endpoints

### 2.1 `GET /health`

**Purpose:** Liveness + readiness for extension startup.

**Response 200:**

```json
{
  "status": "ok",
  "version": "1.1.0",
  "engines": {
    "nlp": "ready",
    "cv": "ready",
    "ocr": "ready"
  }
}
```

`engines` values: `"ready"` | `"degraded"` | `"unavailable"`.

---

### 2.2 `POST /analyze/text`

**Purpose:** Analyze plain text for PII.

**Request body:**

```json
{
  "text": "string",
  "locale": "en",
  "request_id": "optional-uuid"
}
```

**Response 200:**

```json
{
  "request_id": "uuid",
  "detections": [
    {
      "entity_type": "EMAIL_ADDRESS",
      "source": "text",
      "confidence": 0.0,
      "span": { "start": 0, "end": 0 },
      "weight": 0.5,
      "label": "Email",
      "explanation": "Short user-facing reason"
    }
  ],
  "aggregate": {
    "risk_score_0_to_10": 0.0,
    "risk_band": "green",
    "rationale": "One sentence summary"
  }
}
```

**`risk_band`:** `green` | `amber` | `red` (see RISK_MODEL.md).

---

### 2.3 `POST /analyze/image`

**Purpose:** Image analysis: detection + optional OCR on crops.

**Request:** `multipart/form-data`

| Field | Type | Required |
|-------|------|----------|
| `file` | binary | Yes |
| `request_id` | string | No |

**Response 200:**

```json
{
  "request_id": "uuid",
  "image": {
    "width": 1920,
    "height": 1080
  },
  "detections": [
    {
      "entity_type": "FACE",
      "source": "image",
      "confidence": 0.87,
      "bbox": { "x": 10, "y": 50, "width": 100, "height": 120 },
      "weight": 0.3,
      "label": "Face",
      "explanation": "Detected face region"
    },
    {
      "entity_type": "CREDIT_CARD",
      "source": "ocr",
      "confidence": 0.91,
      "bbox": { "x": 200, "y": 300, "width": 180, "height": 40 },
      "weight": 1.0,
      "label": "Payment card pattern",
      "explanation": "OCR + Luhn-valid sequence"
    }
  ],
  "aggregate": {
    "risk_score_0_to_10": 7.2,
    "risk_band": "amber",
    "rationale": "..."
  },
  "warnings": []
}
```

**`source`:** `text` | `image` | `ocr` (how the entity was inferred).

**`warnings`:** e.g. `["OCR_TIMEOUT_REGION_SKIPPED"]`.

---

### 2.4 `POST /mitigate/image-blur`

**Purpose:** Apply Gaussian blur to specified regions (server-side).

**Request:** `multipart/form-data`

| Field | Type |
|-------|------|
| `file` | binary image |
| `regions` | JSON string: array of `{ "x", "y", "width", "height" }` |
| `blur_strength` | optional int (default 15, odd kernel) |

**Response 200:** `image/jpeg` or `image/png` (binary) with `Content-Disposition` optional.

**Errors:** 400 if regions invalid; 413/415 as above.

---

### 2.5 `POST /mitigate/text-redact` (optional convenience)

**Purpose:** Return redacted text (if mitigation done server-side; alternatively extension-only).

**Request:**

```json
{
  "text": "string",
  "spans": [{ "start": 0, "end": 10 }],
  "replacement": "[REDACTED]"
}
```

**Response 200:**

```json
{
  "text": "redacted string"
}
```

---

## 3. Optional combined endpoint (Phase 2+)

`POST /analyze` accepting either JSON body or multipart—**not part of MVP**; prefer separate routes for clearer timeouts and caching.

---

## 4. Extension ↔ Server security notes

- Bind to `127.0.0.1` only.
- CORS: allowlist extension origin(s) from `chrome-extension://<id>` (see SECURITY_AND_PRIVACY.md).

---

## 5. OpenAPI

Implement with FastAPI automatic `/openapi.json` for client codegen and dissertation appendix.
