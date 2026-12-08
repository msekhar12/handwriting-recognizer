// Drawing page: draw on the canvas, then send it to POST /v1/recognize.
// Canvas settings must match what the shared preprocessing expects:
// white strokes on black, 280x280 bitmap, pen about 20 px wide.
(() => {
  const PEN_WIDTH = 20;
  const IDLE_MS = 300;   // wait after the pen lifts, so two-stroke digits (4, 7) are finished

  const canvas = document.getElementById("pad");
  const ctx = canvas.getContext("2d");
  const digitEl = document.getElementById("digit");
  const guessesEl = document.getElementById("guesses");
  const statusEl = document.getElementById("status");

  let drawing = false;
  let last = null;
  let timer = null;
  let requestId = 0;   // ignore answers to older requests that arrive late

  function resetCanvas() {
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "#fff";
    ctx.fillStyle = "#fff";
    ctx.lineWidth = PEN_WIDTH;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
  }

  // Convert a pointer position to canvas bitmap coordinates (the canvas may be displayed smaller).
  function point(e) {
    const r = canvas.getBoundingClientRect();
    return {
      x: (e.clientX - r.left) * (canvas.width / r.width),
      y: (e.clientY - r.top) * (canvas.height / r.height),
    };
  }

  function dot(p) {
    ctx.beginPath();
    ctx.arc(p.x, p.y, PEN_WIDTH / 2, 0, Math.PI * 2);
    ctx.fill();
  }

  canvas.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    canvas.setPointerCapture(e.pointerId);
    clearTimeout(timer);
    drawing = true;
    last = point(e);
    dot(last);
  });

  canvas.addEventListener("pointermove", (e) => {
    if (!drawing) return;
    const p = point(e);
    ctx.beginPath();
    ctx.moveTo(last.x, last.y);
    ctx.lineTo(p.x, p.y);
    ctx.stroke();
    last = p;
  });

  function endStroke() {
    if (!drawing) return;
    drawing = false;
    clearTimeout(timer);
    timer = setTimeout(recognize, IDLE_MS);
  }
  canvas.addEventListener("pointerup", endStroke);
  canvas.addEventListener("pointercancel", endStroke);

  function setStatus(text, isError = false) {
    statusEl.textContent = text;
    statusEl.classList.toggle("error", isError);
  }

  function showResult(body) {
    guessesEl.replaceChildren();
    const ch = body.characters[0];
    if (!ch) {
      digitEl.textContent = "?";
      return;
    }
    digitEl.textContent = body.text;
    for (const g of [{ char: ch.char, confidence: ch.confidence }, ...ch.alternatives]) {
      const li = document.createElement("li");
      const pct = Math.round(g.confidence * 1000) / 10;
      li.innerHTML = `<span></span><div class="bar"><span></span></div><span class="pct"></span>`;
      li.children[0].textContent = g.char;
      li.children[1].firstElementChild.style.width = `${pct}%`;
      li.children[2].textContent = `${pct}%`;
      guessesEl.appendChild(li);
    }
  }

  async function recognize() {
    const id = ++requestId;
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
    const form = new FormData();
    form.append("image", blob, "drawing.png");
    setStatus("Reading…");
    try {
      const res = await fetch("/v1/recognize", { method: "POST", body: form });
      const body = await res.json();
      if (id !== requestId) return;
      if (!res.ok) {
        setStatus(body.error ? body.error.message : `Server error (${res.status})`, true);
        return;
      }
      showResult(body);
      setStatus("");
    } catch {
      if (id !== requestId) return;
      setStatus("Can't reach the server. Is it running?", true);
    }
  }

  function clear() {
    clearTimeout(timer);
    requestId++;
    resetCanvas();
    digitEl.textContent = "?";
    guessesEl.replaceChildren();
    setStatus("");
  }

  document.getElementById("clear").addEventListener("click", clear);
  document.addEventListener("keydown", (e) => {
    if (e.code === "Space" && e.target === document.body) {
      e.preventDefault();
      clear();
    }
  });

  resetCanvas();
})();
