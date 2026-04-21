# MVP Acceptance Criteria (Go / No-Go)

## Functional

- [ ] Extension loads in Chrome (Manifest V3) without console errors on a test page.
- [ ] `GET /health` returns `200` with `nlp`/`cv` status when services are up.
- [ ] `POST /analyze/text` returns valid JSON with `span.start`/`span.end` for at least email + phone on test strings.
- [ ] `POST /analyze/image` returns `bbox` within image dimensions for at least one deployed class (face or plate per MVP_SCOPE).
- [ ] Overlay renders in **Shadow DOM**; host page CSS does not break popover layout on test sites.
- [ ] **Apply mitigation:** text redaction works OR image blur endpoint returns altered image; user-visible confirmation.
- [ ] **Ignore** dismisses overlay for current session without crash.

## Non-functional

- [ ] Text p95 latency meets target documented in EVALUATION_AND_TEST_PLAN.md (or deviation explained).
- [ ] Image p95 latency documented for reference hardware.
- [ ] No raw PII in default server logs.
- [ ] CORS / localhost binding documented and verified for extension origin.

## Security / privacy

- [ ] API bound to `127.0.0.1` in default config.
- [ ] Optional `user_actions` logging is **off** by default or requires explicit opt-in.

## Documentation

- [ ] PRD v1.1 and linked specs committed under `docs/`.
- [ ] README explains install: Python env, `uvicorn`, extension load unpacked.

## Dissertation-ready

- [ ] One-page table: entity → weight → mitigation.
- [ ] Screenshot: highlight + popover with confidence score visible.
