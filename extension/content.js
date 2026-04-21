(function () {
  const API_BASE = "http://127.0.0.1:8000";
  const DEBOUNCE_MS = 600;

  let host = null;
  let shadow = null;
  let lastText = "";
  let lastTextScan = null;
  let lastImageFile = null;
  let lastImageScan = null;
  let lastTextarea = null;

  function ensurePanel() {
    if (host) return;
    host = document.createElement("div");
    host.id = "pra-privacy-host";
    host.style.cssText =
      "all:initial;position:fixed;bottom:16px;right:16px;z-index:2147483646;font-family:system-ui,sans-serif;";
    document.documentElement.appendChild(host);
    shadow = host.attachShadow({ mode: "closed" });
    shadow.innerHTML = `
      <style>
        * { box-sizing: border-box; }
        .wrap {
          width: 320px;
          max-height: 70vh;
          overflow: auto;
          background: #0f172a;
          color: #e2e8f0;
          border-radius: 12px;
          box-shadow: 0 12px 40px rgba(0,0,0,.35);
          border: 1px solid #334155;
          font-size: 13px;
        }
        .head {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 10px 12px;
          background: linear-gradient(135deg, #1e3a5f, #0f172a);
          border-radius: 12px 12px 0 0;
          font-weight: 600;
        }
        .shield { width: 22px; height: 22px; border-radius: 50%; background: #38bdf8; animation: pulse 2s infinite; }
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.65} }
        .score {
          margin-left: auto;
          padding: 4px 10px;
          border-radius: 999px;
          font-size: 12px;
          font-weight: 700;
        }
        .green { background: #166534; color: #bbf7d0; }
        .amber { background: #a16207; color: #fef08a; }
        .red { background: #991b1b; color: #fecaca; }
        .body { padding: 10px 12px 12px; }
        .item {
          margin-top: 8px;
          padding: 8px;
          background: #1e293b;
          border-radius: 8px;
          border-left: 3px solid #38bdf8;
        }
        .muted { color: #94a3b8; font-size: 11px; margin-top: 4px; }
        button {
          margin-top: 8px;
          margin-right: 6px;
          padding: 6px 12px;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          font-size: 12px;
        }
        .btn-primary { background: #38bdf8; color: #0f172a; font-weight: 600; }
        .btn-secondary { background: #334155; color: #e2e8f0; }
        .collapsed .more { display: none; }
        .toggle { color: #38bdf8; cursor: pointer; font-size: 11px; margin-top: 4px; }
        .err { color: #fca5a5; font-size: 12px; }
      </style>
      <div class="wrap">
        <div class="head">
          <div class="shield" title="PRA"></div>
          <span>Privacy check</span>
          <span id="pra-score" class="score green">—</span>
        </div>
        <div class="body" id="pra-body">
          <div class="muted">Type in a field or attach an image — analysis runs locally.</div>
        </div>
      </div>
    `;
  }

  function setScore(aggregate) {
    const el = shadow.getElementById("pra-score");
    if (!aggregate) {
      el.textContent = "—";
      el.className = "score green";
      return;
    }
    const s = aggregate.risk_score_0_to_10;
    const b = aggregate.risk_band;
    el.textContent = `${s} / 10`;
    el.className = "score " + (b === "red" ? "red" : b === "amber" ? "amber" : "green");
  }

  function renderTextUI(data) {
    const body = shadow.getElementById("pra-body");
    const det = data.detections || [];
    let html = `<div class="muted">${escapeHtml(data.aggregate?.rationale || "")}</div>`;
    det.forEach((d, i) => {
      const show = d.explanation || d.label || d.entity_type;
      html += `<div class="item collapsed" data-i="${i}">
        <strong>${escapeHtml(d.entity_type)}</strong> · ${(d.confidence * 100).toFixed(0)}%
        <div class="muted">${escapeHtml(show)}</div>
        <div class="toggle">Show more ▾</div>
        <div class="more muted">${escapeHtml(d.explanation || "")}</div>
      </div>`;
    });
    html += `<button class="btn-primary" id="pra-redact">Apply text redaction</button>`;
    html += `<button class="btn-secondary" id="pra-ignore">Ignore</button>`;
    body.innerHTML = html;
    body.querySelectorAll(".toggle").forEach((t) => {
      t.addEventListener("click", () => t.closest(".item").classList.toggle("collapsed"));
    });
    const ta = lastTextarea;
    body.querySelector("#pra-redact")?.addEventListener("click", async () => {
      if (!(ta && ta.tagName === "TEXTAREA")) {
        alert("Click inside the textarea you scanned, then press Apply again.");
        return;
      }
      const spans = det.filter((x) => x.span).map((x) => x.span);
      if (!spans.length) return;
      try {
        const r = await fetch(API_BASE + "/mitigate/text-redact", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: ta.value, spans, replacement: "[REDACTED]" }),
        });
        const j = await r.json();
        if (j.text) ta.value = j.text;
      } catch (e) {
        console.error(e);
      }
    });
    body.querySelector("#pra-ignore")?.addEventListener("click", () => {
      body.innerHTML = `<div class="muted">Ignored for this session.</div>`;
    });
  }

  function renderImageUI(data, file) {
    const body = shadow.getElementById("pra-body");
    const det = data.detections || [];
    let html = `<div class="muted">${escapeHtml(data.aggregate?.rationale || "")}</div>`;
    det.forEach((d) => {
      html += `<div class="item"><strong>${escapeHtml(d.entity_type)}</strong> · ${(d.confidence * 100).toFixed(0)}%
        <div class="muted">${escapeHtml(d.explanation || "")}</div></div>`;
    });
    if ((data.warnings || []).length) {
      html += `<div class="muted">Warnings: ${data.warnings.map(escapeHtml).join(", ")}</div>`;
    }
    html += `<button class="btn-primary" id="pra-blur">Apply blur to regions</button>`;
    html += `<button class="btn-secondary" id="pra-ignore2">Ignore</button>`;
    body.innerHTML = html;
    body.querySelector("#pra-blur")?.addEventListener("click", async () => {
      const regions = det.filter((d) => d.bbox).map((d) => d.bbox);
      if (!regions.length || !file) return;
      const fd = new FormData();
      fd.append("file", file, file.name || "image.jpg");
      fd.append("regions", JSON.stringify(regions));
      fd.append("blur_strength", "15");
      try {
        const r = await fetch(API_BASE + "/mitigate/image-blur", { method: "POST", body: fd });
        if (!r.ok) throw new Error("blur failed");
        const blob = await r.blob();
        const url = URL.createObjectURL(blob);
        window.open(url, "_blank");
      } catch (e) {
        console.error(e);
        alert("Blur failed — is the API running?");
      }
    });
    body.querySelector("#pra-ignore2")?.addEventListener("click", () => {
      body.innerHTML = `<div class="muted">Ignored.</div>`;
    });
  }

  function escapeHtml(s) {
    if (!s) return "";
    const d = document.createElement("div");
    d.textContent = s;
    return d.innerHTML;
  }

  async function scanText(text) {
    if (!text || text === lastText) return;
    lastText = text;
    try {
      const r = await fetch(API_BASE + "/analyze/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, locale: "en" }),
      });
      if (!r.ok) throw new Error("API error");
      const data = await r.json();
      lastTextScan = data;
      setScore(data.aggregate);
      renderTextUI(data);
    } catch (e) {
      const body = shadow.getElementById("pra-body");
      body.innerHTML = `<div class="err">Cannot reach ${API_BASE}. Start: <code>python run.py</code> in backend folder.</div>`;
    }
  }

  async function scanImage(file) {
    if (!file || !file.type.startsWith("image/")) return;
    lastImageFile = file;
    const fd = new FormData();
    fd.append("file", file);
    try {
      const r = await fetch(API_BASE + "/analyze/image", { method: "POST", body: fd });
      if (!r.ok) throw new Error("API error");
      const data = await r.json();
      lastImageScan = data;
      setScore(data.aggregate);
      renderImageUI(data, file);
    } catch (e) {
      const body = shadow.getElementById("pra-body");
      body.innerHTML = `<div class="err">Image scan failed — check API.</div>`;
    }
  }

  function debounce(fn, ms) {
    let t;
    return function (...args) {
      clearTimeout(t);
      t = setTimeout(() => fn.apply(this, args), ms);
    };
  }

  const debouncedScan = debounce((t) => scanText(t), DEBOUNCE_MS);

  function hookTextareas() {
    document.querySelectorAll("textarea").forEach((ta) => {
      if (ta.dataset.praHooked) return;
      ta.dataset.praHooked = "1";
      ta.addEventListener("focus", () => {
        lastTextarea = ta;
      });
      ta.addEventListener("input", () => {
        lastTextarea = ta;
        debouncedScan(ta.value);
      });
    });
  }

  function hookFileInputs() {
    document.querySelectorAll('input[type="file"]').forEach((inp) => {
      if (inp.dataset.praHooked) return;
      inp.dataset.praHooked = "1";
      inp.addEventListener("change", () => {
        const f = inp.files && inp.files[0];
        if (f) scanImage(f);
      });
    });
  }

  const obs = new MutationObserver(() => {
    hookTextareas();
    hookFileInputs();
  });

  ensurePanel();
  hookTextareas();
  hookFileInputs();
  obs.observe(document.body, { childList: true, subtree: true });
})();
