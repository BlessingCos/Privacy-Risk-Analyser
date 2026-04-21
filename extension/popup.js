const API = "http://127.0.0.1:8000/health";

const el = document.getElementById("status");

fetch(API)
  .then((r) => r.json())
  .then((j) => {
    el.textContent = `API OK — v${j.version}`;
    el.className = "ok";
  })
  .catch(() => {
    el.textContent = "Cannot reach localhost:8000 — start the backend.";
    el.className = "err";
  });
