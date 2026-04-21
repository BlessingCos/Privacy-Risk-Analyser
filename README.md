# AI Privacy Risk Analyzer

**Local-first** Chrome extension + **FastAPI** backend for PII detection and mitigation, aligned with [docs/PRD_v1.1.md](docs/PRD_v1.1.md) and [docs/API_CONTRACT.md](docs/API_CONTRACT.md).

## Quick start

### 1. Backend (Python 3.10+)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python run.py
```

The API listens on **http://127.0.0.1:8000** (see [app/config.py](backend/app/config.py)). First run downloads **YOLOv8n** weights and initializes **EasyOCR** (can take several minutes).

### 2. Extension

Chrome → **Extensions** → enable **Developer mode** → **Load unpacked** → choose the [`extension`](extension/) folder.

Open the extension popup to confirm **API OK**.

**Quick demo (recommended):** with the server running, open **[http://127.0.0.1:8000/demo](http://127.0.0.1:8000/demo)** — a local page with a sample textarea and file input so you do not need Facebook/X or `file://` permissions.

You can also use any site with a `<textarea>` or image upload; the floating **Privacy check** panel appears bottom-right.

Details: [extension/README.md](extension/README.md).

### 3. Optional environment

| Variable | Default | Purpose |
|----------|---------|---------|
| `PRA_HOST` | `127.0.0.1` | Bind address |
| `PRA_PORT` | `8000` | Port |

## Project layout

| Path | Role |
|------|------|
| [backend/](backend/) | FastAPI: `/health`, `/analyze/text`, `/analyze/image`, `/mitigate/*` |
| [extension/](extension/) | MV3 content script + Shadow DOM UI |
| [docs/](docs/) | PRD, API contract, risk model, security |

## Documentation index

| Document | Description |
|----------|-------------|
| [PRD v1.1](docs/PRD_v1.1.md) | Canonical stack, architecture, roadmap |
| [MVP scope](docs/MVP_SCOPE.md) | Phase 1 vs deferred features |
| [API contract](docs/API_CONTRACT.md) | REST schemas and errors |
| [Risk model](docs/RISK_MODEL.md) | Weights, formula, bands |
| [Security & privacy](docs/SECURITY_AND_PRIVACY.md) | Local trust boundary, CORS, logging |
| [Evaluation & test plan](docs/EVALUATION_AND_TEST_PLAN.md) | Metrics and validation |
| [MVP acceptance criteria](docs/MVP_ACCEPTANCE_CRITERIA.md) | Go/no-go checklist |
| [Database schema](docs/DATABASE_SCHEMA.md) | SQLite tables |

## API smoke test

With the server running:

```bash
curl -s http://127.0.0.1:8000/health
curl -s -H "Content-Type: application/json" -d "{\"text\":\"Contact me at test@example.com\"}" http://127.0.0.1:8000/analyze/text
```

OpenAPI: **http://127.0.0.1:8000/docs**
