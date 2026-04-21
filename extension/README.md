# Browser extension (Manifest V3)

1. Start the backend (`../backend`, see root README).
2. Chrome → **Extensions** → **Developer mode** → **Load unpacked** → select this `extension` folder.
3. Open **[http://127.0.0.1:8000/demo](http://127.0.0.1:8000/demo)** (served by FastAPI) for a ready-made textarea + file picker, or any page with a `<textarea>` / image input.
4. Use the floating **Privacy check** panel (bottom-right).

The content script posts to `http://127.0.0.1:8000` (see `content.js`).

**Note:** Inline underlines inside third-party textareas (e.g. X/Facebook) require a mirror-layer technique; this MVP shows findings in the Shadow DOM panel instead.
