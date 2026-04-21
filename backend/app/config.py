"""Runtime configuration."""

import os

API_VERSION = "1.1.0"
HOST = os.getenv("PRA_HOST", "127.0.0.1")
PORT = int(os.getenv("PRA_PORT", "8000"))
MAX_JSON_BYTES = int(os.getenv("PRA_MAX_JSON_BYTES", str(1 * 1024 * 1024)))
MAX_IMAGE_BYTES = int(os.getenv("PRA_MAX_IMAGE_BYTES", str(15 * 1024 * 1024)))
LOCAL_TOKEN = os.getenv("PRA_LOCAL_TOKEN", "")

# Comma-separated origins, or * for dev
CORS_ORIGINS = os.getenv(
    "PRA_CORS_ORIGINS",
    "http://localhost,http://127.0.0.1,chrome-extension://",
).split(",")
