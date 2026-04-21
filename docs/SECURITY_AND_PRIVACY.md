# Security & Privacy Controls — Local-First DLP

## 1. Threat Model (Baseline)

| Threat | Mitigation |
|--------|------------|
| Data exfiltration to cloud APIs | **No** OpenAI/Google calls in baseline; all inference local. |
| Network interception of localhost | Low risk; bind `127.0.0.1`; optional loopback firewall note in dissertation. |
| Malicious web page calling local API | **CORS** allowlist; reject browser origins not extension; optional shared secret header (see §4). |
| Malicious extension / supply chain | Standard extension review; pin dependencies; sign builds if distributing. |
| Logging sensitive content | **No raw text/image in logs by default**; opt-in redacted events only. |
| SQLite theft | Local disk access = full compromise; document as out-of-scope for app-layer DLP. |

---

## 2. Trust Boundary

```
User Browser (extension content scripts + background)
        → HTTP → 127.0.0.1:8000 (FastAPI)
        → SQLite file on user disk (optional)
```

**No external network** required for core functionality.

---

## 3. Localhost Binding

- FastAPI/uvicorn: `host="127.0.0.1"` (not `0.0.0.0`) unless explicitly needed for LAN demo; if LAN enabled, **document risk** and add auth.

---

## 4. CORS

- Allow origins:
  - `chrome-extension://<EXTENSION_ID>` (production ID)
  - `http://localhost` for local dev pages if needed
- Methods: `GET`, `POST`, `OPTIONS`
- Headers: `Content-Type`, `Accept`, optional `X-Request-ID`

**Optional hardening:** Static `X-Local-Token` header set by extension and verified by server (rotated on install).

---

## 5. Request Validation

- Max body / file sizes (see API_CONTRACT.md).
- Reject unexpected MIME types.
- Timeouts on OCR and model inference with graceful degradation (`503` or partial result + `warnings`).

---

## 6. Logging Policy

| Mode | What is stored |
|------|----------------|
| **Default** | No user content; only `request_id`, timestamps, counts, `risk_band` |
| **Opt-in diagnostics** | Redacted hashes of entity types, no raw PII |
| **user_actions table** | `timestamp`, `detected_entity` (type string), `user_response` — **no** raw text unless user explicitly enables “research mode” |

**Retention:** User-configurable; default **30 days** for `user_actions`, then purge job or manual delete.

---

## 7. Compliance Traceability (Draft)

| Stated goal | Technical control |
|-------------|-------------------|
| Data minimization | Local processing; minimal logging |
| Purpose limitation | Analysis only for DLP feedback; no marketing |
| User control | Apply / Ignore; opt-in logs |
| Transparency | Confidence + explanation in API response |

---

## 8. EXIF / Metadata (Deferred)

When implemented: strip GPS only on user request; document before/after in privacy policy appendix.
