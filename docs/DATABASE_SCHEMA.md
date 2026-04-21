# SQLite Schema (Reference)

Aligned with PRD v1.1 and MVP scope.

## Table: `pii_entities`

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `entity_name` | TEXT | UNIQUE NOT NULL (e.g. `EMAIL_ADDRESS`, `ZW_LICENSE_PLATE`) |
| `risk_weight` | REAL | NOT NULL, CHECK (0.0 <= risk_weight <= 1.0) |
| `description` | TEXT | User-facing “Show more” copy |

## Table: `user_actions` (opt-in)

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `timestamp` | TEXT | ISO 8601 UTC |
| `detected_entity` | TEXT | Entity type string, not raw content |
| `user_response` | TEXT | `Applied` \| `Ignored` |
| `request_id` | TEXT | Optional link to anonymous session |

**Note:** No raw post text or image blobs in this table unless a separate “research mode” PRD amendment authorizes it.
