// =============================================================================
//  ResumeAI — Main SPA script v3
//  Particle canvas · Typewriter · Stat counters · 3D tilt · Ripple · Shimmer
// =============================================================================

// ── State ────────────────────────────────────────────────────────────────────
let inputMode      = "paste";
let selectedFile   = null;
let selectedSampleId = null;
let samples        = [];

// ── Stage refs ───────────────────────────────────────────────────────────────
const stages = {
  hero:    document.getElementById("stage-hero"),
  input:   document.getElementById("stage-input"),
  loading: document.getElementById("stage-loading"),
  results: document.getElementById("stage-results"),
};

function showStage(name) {
  Object.entries(stages).forEach(([key, el]) => {
    if (el) el.classList.toggle("hidden", key !== name);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// =========================================================================
//  PARTICLE CANVAS — Hero
// =========================================================================
(function initHeroCanvas() {
  const canvas = document.getElementById("hero-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  let W, H;
  const PARTICLE_COUNT = 70;
  const particles = [];

  function resize() {
    const parent = canvas.parentElement;
    W = canvas.width  = parent ? parent.offsetWidth  : window.innerWidth;
    H = canvas.height = parent ? parent.offsetHeight : 520;
  }
  resize();
  window.addEventListener("resize", resize);

  const COLORS = ["rgba(0,212,255,", "rgba(168,85,247,", "rgba(0,255,135,"];
  for (let i = 0; i < PARTICLE_COUNT; i++) {
    particles.push({
      x:  Math.random() * window.innerWidth,
      y:  Math.random() * 520,
      vx: (Math.random() - 0.5) * 0.5,
      vy: (Math.random() - 0.5) * 0.5,
      r:  Math.random() * 1.8 + 0.4,
      a:  Math.random() * 0.45 + 0.1,
      c:  COLORS[Math.floor(Math.random() * COLORS.length)],
    });
  }

  function tick() {
    ctx.clearRect(0, 0, W, H);
    particles.forEach(p => {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0) p.x = W; if (p.x > W) p.x = 0;
      if (p.y < 0) p.y = H; if (p.y > H) p.y = 0;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.c + p.a + ")";
      ctx.fill();
    });
    // Connecting lines
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const dx = particles[i].x - particles[j].x;
        const dy = particles[i].y - particles[j].y;
        const d  = Math.sqrt(dx * dx + dy * dy);
        if (d < 130) {
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.strokeStyle = "rgba(0,212,255," + (0.08 * (1 - d / 130)) + ")";
          ctx.lineWidth = 0.5;
          ctx.stroke();
        }
      }
    }
    requestAnimationFrame(tick);
  }
  tick();
})();

// =========================================================================
//  TYPEWRITER — Hero tagline
// =========================================================================
(function initTypewriter() {
  const el = document.getElementById("hero-tagline");
  if (!el) return;
  const text = "Paste your resume and get an instant score, skill gap analysis, and AI-matched job recommendations from 9,500+ real postings.";
  let i = 0;
  el.innerHTML = '<span class="cursor"></span>';
  const cursor = el.querySelector(".cursor");

  function type() {
    if (i < text.length) {
      el.insertBefore(document.createTextNode(text[i]), cursor);
      i++;
      setTimeout(type, i < 30 ? 28 : 15);
    }
  }
  setTimeout(type, 700);
})();

// =========================================================================
//  STAT COUNTERS — Count up animation
// =========================================================================
(function initCounters() {
  document.querySelectorAll(".stat-num[data-count]").forEach(el => {
    const target = parseInt(el.dataset.count, 10);
    const suffix = el.dataset.suffix || "";
    const dur    = 1800;
    const start  = performance.now();
    function step(now) {
      const p = Math.min((now - start) / dur, 1);
      const ease = 1 - Math.pow(1 - p, 3); // cubic ease-out
      el.textContent = Math.round(ease * target).toLocaleString() + suffix;
      if (p < 1) requestAnimationFrame(step);
    }
    // Start after a short delay
    setTimeout(() => requestAnimationFrame(step), 400);
  });
})();

// =========================================================================
//  BUTTON RIPPLE
// =========================================================================
document.querySelectorAll(".btn").forEach(btn => {
  btn.addEventListener("click", function(e) {
    const rect = btn.getBoundingClientRect();
    const ripple = document.createElement("span");
    ripple.className = "ripple";
    const size = Math.max(rect.width, rect.height) * 2;
    ripple.style.width = ripple.style.height = size + "px";
    ripple.style.left  = (e.clientX - rect.left  - size / 2) + "px";
    ripple.style.top   = (e.clientY - rect.top   - size / 2) + "px";
    btn.appendChild(ripple);
    setTimeout(() => ripple.remove(), 600);
  });
});

// =========================================================================
//  COLOUR / GRADE HELPERS
// =========================================================================
function scoreColor(score) {
  if (score >= 80) return "#00ff87";   // neon green
  if (score >= 60) return "#00d4ff";   // cyan
  if (score >= 40) return "#ffb800";   // amber
  return "#ff2d6b";                    // rose
}

function letterGrade(score) {
  if (score >= 95) return "A+";
  if (score >= 87) return "A";
  if (score >= 80) return "A\u2212";
  if (score >= 73) return "B+";
  if (score >= 65) return "B";
  if (score >= 58) return "B\u2212";
  if (score >= 50) return "C+";
  if (score >= 43) return "C";
  if (score >= 35) return "D";
  return "F";
}

// =========================================================================
//  UI BUILDERS
// =========================================================================
function buildScoreRing(score, size = 120, stroke = 10) {
  const r      = (size - stroke) / 2;
  const c      = 2 * Math.PI * r;
  const color  = scoreColor(score);
  const offset = c - (score / 100) * c;
  const grade  = letterGrade(score);

  const wrap = document.createElement("div");
  wrap.className = "ring";
  wrap.style.cssText = `width:${size}px;height:${size}px;`;
  wrap.innerHTML = `
    <svg width="${size}" height="${size}" aria-hidden="true">
      <circle class="ring-bg-circle"
        cx="${size/2}" cy="${size/2}" r="${r}" fill="none"
        stroke="rgba(255,255,255,0.05)" stroke-width="${stroke}" />
      <circle class="ring-arc"
        cx="${size/2}" cy="${size/2}" r="${r}" fill="none"
        stroke="${color}" stroke-width="${stroke}"
        stroke-linecap="round"
        stroke-dasharray="${c}" stroke-dashoffset="${c}" />
    </svg>
    <div class="ring-num">
      <span class="ring-score" style="font-size:${size/4.5}px" data-target="${score}">0</span>
      <span class="ring-grade" style="color:${color}">${grade}</span>
    </div>`;

  // Animate arc + counter after short delay
  setTimeout(() => {
    const arc = wrap.querySelector(".ring-arc");
    if (arc) {
      arc.style.filter = `drop-shadow(0 0 8px ${color})`;
      arc.style.strokeDashoffset = offset;
    }
    // Count-up inside the ring
    const numEl = wrap.querySelector(".ring-score");
    if (numEl) animateCounter(numEl, score, 1200);
  }, 120);

  return wrap;
}

function animateCounter(el, target, dur = 1000) {
  const start = performance.now();
  function step(now) {
    const p    = Math.min((now - start) / dur, 1);
    const ease = 1 - Math.pow(1 - p, 3);
    el.textContent = Math.round(ease * target);
    if (p < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

function buildBar(label, score) {
  const color = scoreColor(score);
  const row   = document.createElement("div");
  row.className = "bar-row";
  row.innerHTML = `
    <div class="bar-label">
      <span>${label}</span>
      <span class="val"><span class="bar-num">0</span><span style="font-weight:400;color:var(--text-muted)">/100</span></span>
    </div>
    <div class="bar-track">
      <div class="bar-fill" style="width:0%;background:linear-gradient(90deg,${color}aa,${color})"></div>
    </div>`;
  setTimeout(() => {
    const fill = row.querySelector(".bar-fill");
    if (fill) fill.style.width = score + "%";
    const numEl = row.querySelector(".bar-num");
    if (numEl) animateCounter(numEl, score, 900);
  }, 80);
  return row;
}

function buildPill(text, tone = "default") {
  const span = document.createElement("span");
  span.className = `pill ${tone}`;
  span.textContent = text;
  return span;
}

function buildJobCard(match) {
  const card = document.createElement("div");
  card.className = "job-card";
  card.style.position = "relative";

  const pillHtml = [
    ...( match.matchedSkills || []).slice(0, 4).map(s => `<span class="pill good">${escHtml(s)}</span>`),
    ...(match.missingSkills  || []).slice(0, 3).map(s => `<span class="pill missing">${escHtml(s)}</span>`),
  ].join("");

  const reasonsHtml = (match.reasons || []).map(r => `<li>${escHtml(r)}</li>`).join("");

  const linksHtml = Object.entries(match.links || {}).map(([name, url]) =>
    `<a class="apply-link" href="${url}" target="_blank" rel="noopener noreferrer">${escHtml(name)}</a>`
  ).join("");

  card.innerHTML = `
    <div class="job-card-head">
      <div class="job-card-left">
        <div class="job-grade" style="color:${escHtml(match.gradeColor)}">${escHtml(match.gradeLabel)}</div>
        <div class="job-title">${escHtml(match.jobTitle)}</div>
        <div class="job-sub">
          <span>🎓 ${escHtml(match.educationRequirement)}</span>
          <span>💼 ${escHtml(match.experienceRequirement)}</span>
        </div>
      </div>
      <div class="ring-slot-sm"></div>
    </div>
    <div class="job-pills">${pillHtml}</div>
    <ul class="job-reasons">${reasonsHtml}</ul>
    <div class="apply-row">${linksHtml}</div>`;

  card.querySelector(".ring-slot-sm").appendChild(buildScoreRing(match.matchScore, 66, 6));

  // 3-D hover tilt
  card.addEventListener("mousemove", e => {
    const rect = card.getBoundingClientRect();
    const cx = rect.left + rect.width  / 2;
    const cy = rect.top  + rect.height / 2;
    const rx = -(e.clientY - cy) / (rect.height / 2) * 8;
    const ry =  (e.clientX - cx) / (rect.width  / 2) * 8;
    card.style.transform = `perspective(800px) rotateX(${rx}deg) rotateY(${ry}deg) translateY(-4px)`;
  });
  card.addEventListener("mouseleave", () => { card.style.transform = ""; });

  return card;
}

function escHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// =========================================================================
//  LOAD SAMPLES
// =========================================================================
async function loadSamples() {
  try {
    const res  = await fetch("/api/samples");
    const data = await res.json();
    samples = data.samples || [];
    renderSampleGrid();
  } catch (e) { console.error("loadSamples:", e); }
}

function renderSampleGrid() {
  const grid = document.getElementById("sample-grid");
  if (!grid) return;
  const icons = { frontend: "💻", ml_engineer: "🤖", data_analyst: "📊", fresher: "🌱" };
  grid.innerHTML = "";
  samples.forEach(s => {
    const card = document.createElement("div");
    card.className = "sample-card";
    card.dataset.id = s.id;
    card.innerHTML = `
      <div class="sample-card-icon">${icons[s.id] || "📄"}</div>
      <div class="sample-card-title">${escHtml(s.label)}</div>`;
    card.addEventListener("click", () => {
      document.querySelectorAll(".sample-card").forEach(c => c.classList.remove("selected"));
      card.classList.add("selected");
      selectedSampleId = s.id;
    });
    grid.appendChild(card);
  });
}

// =========================================================================
//  MODEL INFO BAR (analyze page)
// =========================================================================
async function loadModelInfoBar() {
  try {
    const res = await fetch("/api/model_info");
    const d   = await res.json();
    const shell = document.querySelector(".shell");
    if (!shell) return;
    const first = shell.firstElementChild;
    const bar = document.createElement("div");
    bar.className = "model-info-bar";
    bar.innerHTML =
      '<div class="model-info-dot"></div>' +
      '<span class="model-info-name">' + escHtml(d.modelName) + '</span>' +
      '<span class="model-info-badge ' + (d.isFinetuned ? "finetuned" : "base") + '">' +
        (d.isFinetuned ? "Fine-tuned ✦" : "Base Model") +
      '</span>' +
      '<span class="model-info-stats">' +
        d.jobsCount.toLocaleString() + " jobs · " + d.skillsCount.toLocaleString() + " skills" +
      '</span>';
    if (first) shell.insertBefore(bar, first);
    else shell.appendChild(bar);
  } catch(e) {}
}

loadSamples();
loadModelInfoBar();

// =========================================================================
//  STAGE TRANSITIONS
// =========================================================================
const btnGetStarted = document.getElementById("btn-get-started");
const btnHeroSample = document.getElementById("btn-hero-sample");
const btnBackHero   = document.getElementById("btn-back-hero");
const btnReset      = document.getElementById("btn-reset");

if (btnGetStarted) btnGetStarted.addEventListener("click", () => showStage("input"));

if (btnHeroSample) btnHeroSample.addEventListener("click", () => {
  showStage("input");
  setMode("sample");
});

if (btnBackHero) btnBackHero.addEventListener("click", () => showStage("hero"));

if (btnReset) btnReset.addEventListener("click", () => {
  const ta = document.getElementById("resume-textarea");
  if (ta) ta.value = "";
  selectedFile = null;
  selectedSampleId = null;
  const lbl = document.getElementById("dropzone-label");
  if (lbl) lbl.textContent = "Click to choose a PDF resume";
  document.querySelectorAll(".sample-card").forEach(c => c.classList.remove("selected"));
  hideError();
  showStage("hero");
});

// =========================================================================
//  MODE TOGGLE
// =========================================================================
function setMode(mode) {
  inputMode = mode;
  document.querySelectorAll(".mode-btn").forEach(b =>
    b.classList.toggle("active", b.dataset.mode === mode));
  ["paste","upload","sample"].forEach(m => {
    const panel = document.getElementById(`mode-${m}`);
    if (panel) panel.classList.toggle("hidden", m !== mode);
  });
}
document.querySelectorAll(".mode-btn").forEach(btn => {
  btn.addEventListener("click", () => setMode(btn.dataset.mode));
});

// =========================================================================
//  FILE UPLOAD
// =========================================================================
const fileInput = document.getElementById("file-input");
if (fileInput) {
  fileInput.addEventListener("change", e => {
    selectedFile = e.target.files[0] || null;
    const lbl = document.getElementById("dropzone-label");
    if (lbl) lbl.textContent = selectedFile ? `✅ ${selectedFile.name}` : "Click to choose a PDF resume";
  });
}
const dropzone = document.getElementById("dropzone");
if (dropzone) {
  dropzone.addEventListener("dragover", e => { e.preventDefault(); dropzone.style.borderColor = "var(--cyan)"; });
  dropzone.addEventListener("dragleave", () => { dropzone.style.borderColor = ""; });
  dropzone.addEventListener("drop", e => {
    e.preventDefault();
    dropzone.style.borderColor = "";
    const file = e.dataTransfer?.files[0];
    if (file && file.type === "application/pdf") {
      selectedFile = file;
      const lbl = document.getElementById("dropzone-label");
      if (lbl) lbl.textContent = `✅ ${file.name}`;
    }
  });
}

// =========================================================================
//  ERROR HELPERS
// =========================================================================
function showError(msg) {
  const box = document.getElementById("error-box");
  if (box) { box.textContent = msg; box.classList.remove("hidden"); }
}
function hideError() {
  const box = document.getElementById("error-box");
  if (box) box.classList.add("hidden");
}

// =========================================================================
//  LOADING STEP ANIMATOR
// =========================================================================
let _loadingTimer = null;
function animateLoadingSteps() {
  const stepIds = ["lstep-1","lstep-2","lstep-3"];
  let i = 0;
  stepIds.forEach(id => {
    const el = document.getElementById(id);
    if (el) { el.classList.remove("active","done"); }
  });
  const first = document.getElementById(stepIds[0]);
  if (first) first.classList.add("active");

  _loadingTimer = setInterval(() => {
    // Mark current done
    const prev = document.getElementById(stepIds[i]);
    if (prev) { prev.classList.remove("active"); prev.classList.add("done"); }
    i++;
    if (i < stepIds.length) {
      const cur = document.getElementById(stepIds[i]);
      if (cur) cur.classList.add("active");
    } else {
      clearInterval(_loadingTimer);
    }
  }, 1800);
}
function stopLoadingSteps() {
  if (_loadingTimer) { clearInterval(_loadingTimer); _loadingTimer = null; }
}

// =========================================================================
//  ANALYZE
// =========================================================================
const btnAnalyze = document.getElementById("btn-analyze");
if (btnAnalyze) {
  btnAnalyze.addEventListener("click", async () => {
    hideError();
    const location = (document.getElementById("location-input")?.value || "").trim();
    const topK     = document.getElementById("topk-input")?.value || 8;
    const pasted   = (document.getElementById("resume-textarea")?.value || "").trim();
    let fetchPromise;

    if (inputMode === "upload") {
      if (!selectedFile) { showError("Please choose a PDF resume, or switch to Paste text."); return; }
      const form = new FormData();
      form.append("file", selectedFile);
      form.append("location", location);
      form.append("top_k", topK);
      fetchPromise = fetch("/api/analyze", { method: "POST", body: form });
    } else if (inputMode === "sample") {
      if (!selectedSampleId) { showError("Please select a sample resume."); return; }
      fetchPromise = fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sample_id: selectedSampleId, location, top_k: Number(topK) }),
      });
    } else {
      if (!pasted) { showError("Please paste your resume text, or switch to a different input mode."); return; }
      fetchPromise = fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ resume_text: pasted, location, top_k: Number(topK) }),
      });
    }

    showStage("loading");
    animateLoadingSteps();

    try {
      const res  = await fetchPromise;
      const data = await res.json();
      stopLoadingSteps();
      if (!res.ok) {
        showStage("input");
        showError(data.error || "Something went wrong analyzing this resume.");
        return;
      }
      renderResults(data.analysis, data.matches);
      showStage("results");
    } catch (err) {
      console.error(err);
      stopLoadingSteps();
      showStage("input");
      showError("Could not reach the server. Is app.py still running?");
    }
  });
}

// =========================================================================
//  RENDER RESULTS
// =========================================================================
function renderResults(analysis, matches) {
  // Score ring
  const ringSlot = document.getElementById("ring-overall");
  if (ringSlot) { ringSlot.innerHTML = ""; ringSlot.appendChild(buildScoreRing(analysis.overallScore, 130, 11)); }

  // Bars
  function replaceBar(id, label, score) {
    const old = document.getElementById(id);
    if (!old) return;
    const fresh = buildBar(label, score);
    fresh.id = id;
    old.replaceWith(fresh);
  }
  replaceBar("bar-skills",     "Skills",     analysis.skillsScore);
  replaceBar("bar-experience", "Experience", analysis.experienceScore);
  replaceBar("bar-education",  "Education",  analysis.educationScore);

  // Summary
  const sumEl = document.getElementById("summary-text");
  if (sumEl) sumEl.textContent = analysis.summary;

  // Skills pills
  const pillsWrap = document.getElementById("skills-pills");
  if (pillsWrap) {
    pillsWrap.innerHTML = "";
    if (!analysis.skills.length) {
      pillsWrap.innerHTML = '<span style="color:var(--text-muted);font-size:13px">No specific skills detected — try adding a dedicated Skills section.</span>';
    } else {
      analysis.skills.forEach(s => pillsWrap.appendChild(buildPill(s, "good")));
    }
  }

  // Suggestions
  const sugList = document.getElementById("suggestions-list");
  if (sugList) {
    sugList.innerHTML = "";
    analysis.suggestions.forEach(s => {
      const li = document.createElement("li");
      li.textContent = s;
      sugList.appendChild(li);
    });
  }

  // Job count
  const countEl = document.getElementById("matches-count");
  if (countEl) countEl.textContent = `${matches.length} matches found`;

  // Job cards
  const grid = document.getElementById("job-grid");
  if (grid) { grid.innerHTML = ""; matches.forEach(m => grid.appendChild(buildJobCard(m))); }
}

// Export for dashboard.js (fallback)
window.ResumeAI = { buildScoreRing, buildBar, buildPill, buildJobCard, renderResults, scoreColor, letterGrade, escHtml, animateCounter };
