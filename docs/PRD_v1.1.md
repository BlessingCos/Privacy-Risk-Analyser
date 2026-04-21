# Product Requirements Document (PRD) v1.1  
## AI Privacy Risk Analyzer — Local-First DLP Interceptor

**Project version:** 1.1 (implementation-ready)  
**Status:** Architecture locked / MVP implementation  
**Supersedes:** PRD v1.0 (brainstorming document)

---

## 1. Executive Summary

The **AI Privacy Risk Analyzer** is a real-time Data Loss Prevention (DLP) tool for social media users. It uses a **client-side browser extension** (“interceptor”) paired with a **local Python microservice** (“brain”) so analysis runs on the user’s machine—supporting privacy-by-design and dissertation claims around **local-only processing**.

**v1.1 changes from v1.0:** Resolved stack contradictions, phased scope, explicit API contracts, deterministic risk scoring, security controls, and evaluation protocol (see linked documents).

---

## 2. Canonical Technical Stack (Conflicts Resolved)

| Layer | Technology | Rationale |
|--------|------------|-----------|
| **Browser extension UI** | **Vanilla JavaScript** + **Tailwind CSS** | Lightweight; no React build requirement for MV3 extension unless later needed. |
| **Extension encapsulation** | **Shadow DOM** | Isolates highlights/popovers from host page CSS (e.g. Facebook/X). |
| **Local API** | **FastAPI** (Python 3.10+) | Async, OpenAPI-friendly, single choice (Flask removed from canonical stack). |
| **NLP** | **Microsoft Presidio** + **spaCy** (`en_core_web_trf` or documented fallback) | PII spans + confidence; character offsets for highlights. |
| **CV** | **Ultralytics YOLOv8** + **EasyOCR** (region-limited) | Bounding boxes + OCR on crops. |
| **Mitigation** | **OpenCV** (Gaussian blur on regions); text redaction in extension or server per design | Matches PRD “blur at coordinates.” |
| **Persistence** | **SQLite** | Risk rules + optional user actions; zero external DB. |
| **Animation / “slick” UI** | **CSS transitions + Web Animations API** (or minimal JS) | **Framer Motion is out of canonical stack** for MVP (React dependency); Radix/Shadcn are **reference only** for UX patterns, not required dependencies. |

**Removed / non-canonical options (do not use without PRD amendment):** Flask as primary API; React + Framer Motion for MVP unless scope explicitly expands.

---

## 3. System Architecture (Locked)

### 3.1 Components

1. **Interceptor (extension):** `MutationObserver`, textarea/file hooks, Shadow DOM overlay, POST to local service.
2. **Local service (FastAPI):** Engines + scoring + mitigation endpoints; **separate endpoints per modality** for predictable latency (combined `/analyze` optional later).
3. **SQLite:** `pii_entities` (risk rules metadata), `user_actions` (optional, opt-in).

### 3.2 Image pipeline order (mandatory)

`Upload / capture → YOLOv8 detection → crop regions → EasyOCR (on crops) → pattern validation (e.g. Luhn) where applicable → risk aggregation → JSON response`

### 3.3 Supporting specifications

| Document | Purpose |
|----------|---------|
| [MVP_SCOPE.md](./MVP_SCOPE.md) | Phase 1 vs deferred features |
| [API_CONTRACT.md](./API_CONTRACT.md) | REST schemas, errors, endpoints |
| [RISK_MODEL.md](./RISK_MODEL.md) | Weights, formula, Red/Amber/Green |
| [SECURITY_AND_PRIVACY.md](./SECURITY_AND_PRIVACY.md) | Local trust boundary, CORS, logging |
| [EVALUATION_AND_TEST_PLAN.md](./EVALUATION_AND_TEST_PLAN.md) | Metrics + validation protocol |
| [MVP_ACCEPTANCE_CRITERIA.md](./MVP_ACCEPTANCE_CRITERIA.md) | Go/no-go checklist |
| [DATABASE_SCHEMA.md](./DATABASE_SCHEMA.md) | SQLite reference schema |

---

## 4. Functional Overview (Unchanged Intent)

- Intercept text and images before post/send where technically possible.
- Return structured detections with coordinates (text spans or image boxes) and confidence.
- Present Grammarly-style overlay: highlights, risk gauge, education, **Apply mitigation** / **Ignore**.
- Optional: metadata scrubbing, video sampling—**deferred** (see MVP_SCOPE.md).

---

## 5. Implementation Roadmap (Sprint-Ordered)

| Order | Deliverable |
|-------|-------------|
| 1 | FastAPI skeleton: `/health`, `/analyze/text`, `/analyze/image`, shared error model |
| 2 | Presidio integration + span output |
| 3 | YOLOv8 + EasyOCR path + bbox in JSON |
| 4 | Risk scoring module (see RISK_MODEL.md) |
| 5 | Chrome extension MV3: localhost bridge, Shadow DOM strip, one target site or generic textarea |
| 6 | Mitigation: redaction + OpenCV blur endpoint |
| 7 | SQLite + opt-in `user_actions` |
| 8 | Tests + evaluation runs per EVALUATION_AND_TEST_PLAN.md |

---

## 6. Dissertation Alignment (Brief)

- **Local-only:** Emphasize `127.0.0.1` / loopback; no third-party AI APIs in baseline.
- **Confidence:** Always report model/Presidio confidence and tie to risk (see RISK_MODEL.md).
- **Traceability:** Map controls in SECURITY_AND_PRIVACY.md to stated privacy goals.

---

*End of PRD v1.1 core document.*
