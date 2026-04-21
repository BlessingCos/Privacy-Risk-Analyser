# Evaluation Protocol & Test Plan

## 1. Evaluation Metrics (Dissertation)

### 1.1 NLP (Presidio)

| Metric | Definition | Target (MVP guideline) |
|--------|------------|-------------------------|
| Precision | TP / (TP + FP) per entity type | Document per-type; aim ≥ 0.85 on curated set |
| Recall | TP / (TP + FN) | Document trade-off; aim ≥ 0.80 where feasible |
| Latency p95 | Time `/analyze/text` | e.g. &lt; 500 ms for ≤ 2k chars on reference hardware |

**Test set:** Curated synthetic + manually redacted real-style snippets; **no** live user posts without ethics approval.

### 1.2 CV + OCR

| Metric | Definition | Notes |
|--------|------------|--------|
| mAP@0.5 | YOLO on validation set | For each shipped class |
| OCR digit accuracy | On cropped regions | For card/plate classes only if in scope |
| End-to-end latency p95 | `/analyze/image` | e.g. &lt; 5 s @ 1080p on reference CPU |

### 1.3 Risk scoring

- **Calibration:** Compare `risk_band` to expert labels on 50–100 labeled scenarios.
- **Stability:** Same input → same `risk_score` (deterministic seeds, fixed model versions).

### 1.4 User interaction (optional)

- Apply vs Ignore rate per entity type (from opt-in `user_actions`).

---

## 2. Test Plan

### 2.1 Unit tests (Python)

- Risk aggregation: weights, caps, bands (RISK_MODEL.md).
- Presidio wrapper: span boundaries, empty string, unicode.
- Image validation: MIME, size limits.

### 2.2 Integration tests (API)

- `GET /health` returns `200` when engines mocked.
- `POST /analyze/text` returns JSON matching schema.
- `POST /analyze/image` with sample PNG; bbox within image bounds.
- Error paths: 413, 415, 503.

### 2.3 Extension manual tests

- Load extension on target page; type PII; highlight matches span.
- Upload image; bbox overlay aligns after scroll/resize (document known limitations).
- Offline: server stopped → graceful error toast, no crash.

### 2.4 Regression

- Pin `requirements.txt` / lockfile; record model file hashes in `MODELS.md` (add when models exist).

---

## 3. Reporting Artifacts

- Table: entity × precision/recall.
- Confusion notes: false positives (e.g. “name” vs organization).
- Hardware: CPU model, RAM, GPU if used.

---

## 4. Acceptance Link

See [MVP_ACCEPTANCE_CRITERIA.md](./MVP_ACCEPTANCE_CRITERIA.md) for go/no-go checklist.
