# MVP Scope — Phase Definitions

## Phase 1 — MVP (Must ship)

### Text (NLP)

- **Targets:** Email, phone, physical address, IP address (as supported by Presidio recognizers + config).
- **Output:** Character start/end, entity type, confidence, link to risk weight.

### Images (CV)

- **Minimum viable CV scope (choose path and document in build notes):**
  - **Path A:** Generic “sensitive document” proxy class **or**
  - **Path B:** License plates **if** a usable dataset exists.
- **Pipeline:** Detection → OCR on crops → optional pattern validation for numeric artifacts.
- **Output:** Bounding boxes `(x, y, width, height)` in pixel coordinates relative to analyzed image.

### UI / UX

- Light blue underlines (text) and bounding box highlight (images).
- Hover popover: risk score 1–10, short description, **Show more** (static copy from DB or config), **Apply mitigation**, **Ignore**.
- Sentinel icon on attachments (optional if time; can be Phase 2 polish).

### Mitigation

- **Text:** Replace spans with `[REDACTED]` or `****` (configurable).
- **Image:** Server-side Gaussian blur on specified regions (OpenCV).

### Backend

- FastAPI with `/health`, `/analyze/text`, `/analyze/image`, mitigation endpoints per [API_CONTRACT.md](./API_CONTRACT.md).
- SQLite: `pii_entities` (rules), optional `user_actions` if user opts in.

### Non-goals for MVP

- Video / live stream temporal sampling (1 frame / 30 frames).
- Full taxonomy: ID, utility bills, credit cards **unless** validated custom weights + test data exist—otherwise defer to Phase 2.
- Framer Motion / React extension shell.
- Rich analytics dashboards; only minimal local logging if opted in.

---

## Phase 2 — Enhanced CV & documents

- Additional YOLO classes (IDs, cards, bills) with measured mAP.
- EXIF/GPS stripping (optional toggle).
- Broader site-specific injectors (Facebook, X, Instagram, LinkedIn) with regression tests.

---

## Phase 3 — Video & performance

- Temporal sampling (e.g. 1 of every N frames), configurable N.
- Performance budgets and GPU optional path.

---

## Dependency rule

Any feature moving from deferred → MVP requires: **dataset availability**, **acceptance test**, and **PRD patch version** (e.g. v1.2).
