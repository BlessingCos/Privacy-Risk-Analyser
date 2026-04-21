# Risk Model — Weights, Formula, and Bands

## 1. Entity Weight Table (Baseline)

| Entity | Weight | Default risk level (documentation) | Notes |
|--------|--------|-----------------------------------|--------|
| Credit card / payment number | 1.0 | Critical | After Luhn + pattern validation when applicable |
| National ID / government ID | 0.9 | High | Region-specific recognizers |
| License plate | 0.7 | High–Medium | Context: public vs private |
| Email | 0.5 | Medium | Phishing/spam |
| Phone | 0.5 | Medium | |
| Physical address | 0.6 | Medium–High | |
| IP address | 0.4 | Medium | Context-dependent |
| Generic name (if used) | 0.2 | Low | High false-positive rate |

Weights are stored in SQLite `pii_entities` and **must** be loadable at runtime for dissertation “tunable policy” narrative.

---

## 2. Confidence-Adjusted Contribution

For each detection \(i\):

\[
c_i = \min(1.0,\, \text{confidence}_i)
\]

\[
\text{raw}_i = w_i \cdot c_i \cdot m_{\text{source}}
\]

**Source multipliers** \(m_{\text{source}}\):

| `source` | Multiplier | Rationale |
|----------|------------|-----------|
| `text` (Presidio) | 1.0 | Direct span |
| `image` (YOLO) | 1.0 | Visual detection |
| `ocr` | 0.95 | Extra OCR error layer |

---

## 3. Aggregation Across Detections

Let \(R = \sum_i \text{raw}_i\).

**Cap** to avoid unbounded score from many low-risk hits:

\[
R_{\text{capped}} = \min(R,\, 6.0)
\]

Map to **0–10** display scale:

\[
\text{risk\_score\_0\_to\_10} = \text{round}\left( \min\left(10,\, R_{\text{capped}} \cdot \frac{10}{6} \right),\, 1 \right)
\]

*(If you prefer a softer curve, replace linear map with \(10 \cdot (1 - e^{-R/4})\); document change in PRD patch.)*

---

## 4. Risk Bands (Deterministic)

| `risk_score_0_to_10` | `risk_band` | UI |
|----------------------|-------------|-----|
| [0, 3.3) | `green` | Minimal/no alarm |
| [3.3, 7.0) | `amber` | Warning |
| [7.0, 10] | `red` | Strong warning |

Thresholds are **configurable constants** in one module (e.g. `risk_thresholds.py`) for reproducibility.

---

## 5. Conflict Handling

- **Multiple entities same span:** Keep highest **raw** contribution only (dedupe by merged span).
- **Text + image same post:** Extension may call both endpoints; **client-side aggregator** takes `max(risk_score)` or sum with cap—**MVP rule:** use **maximum** of text vs image aggregate score for a single “post review” panel (document in extension README).

---

## 6. Appendix — Sensitivity Matrix (Dissertation Table)

Copy weights from Section 1; add column “Mitigation recommended” (Y/N) per entity for user education strings in DB.
