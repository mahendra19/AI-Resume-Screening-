// =============================================================================
//  ResumeAI — Dashboard  (fully self-contained, no window.ResumeAI dependency)
// =============================================================================

// ─── Colour helpers (duplicated locally so this file is self-contained) ──────
function scoreColor(s) {
  if (s >= 80) return "#06ffa5";
  if (s >= 60) return "#00d4ff";
  if (s >= 40) return "#ffb800";
  return "#ff3d71";
}

function letterGrade(s) {
  if (s >= 95) return "A+";
  if (s >= 87) return "A";
  if (s >= 80) return "A\u2212";
  if (s >= 73) return "B+";
  if (s >= 65) return "B";
  if (s >= 58) return "B\u2212";
  if (s >= 50) return "C+";
  if (s >= 43) return "C";
  if (s >= 35) return "D";
  return "F";
}

function esc(str) {
  return String(str == null ? "" : str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ─── Score ring ───────────────────────────────────────────────────────────────
function makeRing(score, size, stroke) {
  size   = size   || 110;
  stroke = stroke || 9;
  var r      = (size - stroke) / 2;
  var c      = 2 * Math.PI * r;
  var color  = scoreColor(score);
  var offset = c - (score / 100) * c;
  var grade  = letterGrade(score);

  var wrap = document.createElement("div");
  wrap.className = "ring";
  wrap.style.cssText = "width:" + size + "px;height:" + size + "px;";
  wrap.innerHTML =
    '<svg width="' + size + '" height="' + size + '" aria-hidden="true">' +
      '<circle cx="' + size/2 + '" cy="' + size/2 + '" r="' + r + '" fill="none"' +
        ' stroke="rgba(255,255,255,0.05)" stroke-width="' + stroke + '"/>' +
      '<circle cx="' + size/2 + '" cy="' + size/2 + '" r="' + r + '" fill="none"' +
        ' stroke="' + color + '" stroke-width="' + stroke + '"' +
        ' stroke-linecap="round"' +
        ' stroke-dasharray="' + c + '" stroke-dashoffset="' + c + '"' +
        ' style="transition:stroke-dashoffset 0.9s cubic-bezier(0.23,1,0.32,1)"/>' +
    '</svg>' +
    '<div class="ring-num">' +
      '<span class="ring-score" style="font-size:' + (size/4.2) + 'px">' + score + '</span>' +
      '<span class="ring-grade" style="color:' + color + '">' + grade + '</span>' +
    '</div>';

  setTimeout(function() {
    var arc = wrap.querySelector("circle:last-child");
    if (arc) arc.style.strokeDashoffset = offset;
  }, 60);
  return wrap;
}

// ─── Progress bar ─────────────────────────────────────────────────────────────
function makeBar(label, score) {
  var color = scoreColor(score);
  var row = document.createElement("div");
  row.className = "bar-row";
  row.innerHTML =
    '<div class="bar-label">' +
      '<span>' + esc(label) + '</span>' +
      '<span class="val">' + score + '<span style="font-weight:400;color:var(--text-muted)">/100</span></span>' +
    '</div>' +
    '<div class="bar-track"><div class="bar-fill" style="width:0%;background:' + color + '"></div></div>';
  setTimeout(function() {
    var f = row.querySelector(".bar-fill");
    if (f) f.style.width = score + "%";
  }, 80);
  return row;
}

// ─── Skill pill ───────────────────────────────────────────────────────────────
function makePill(text, tone) {
  tone = tone || "default";
  var span = document.createElement("span");
  span.className = "pill " + tone;
  span.textContent = text;
  return span;
}

// ─── Job card ─────────────────────────────────────────────────────────────────
function makeJobCard(m) {
  var card = document.createElement("div");
  card.className = "job-card";

  var pillsHtml = "";
  (m.matchedSkills || []).slice(0, 4).forEach(function(s) {
    pillsHtml += '<span class="pill good">' + esc(s) + '</span>';
  });
  (m.missingSkills || []).slice(0, 3).forEach(function(s) {
    pillsHtml += '<span class="pill missing">' + esc(s) + '</span>';
  });

  var reasonsHtml = (m.reasons || []).map(function(r) {
    return '<li>' + esc(r) + '</li>';
  }).join("");

  var linksHtml = Object.entries(m.links || {}).map(function(pair) {
    return '<a class="apply-link" href="' + esc(pair[1]) + '" target="_blank" rel="noopener noreferrer">' + esc(pair[0]) + '</a>';
  }).join("");

  card.innerHTML =
    '<div class="job-card-head">' +
      '<div class="job-card-left">' +
        '<div class="job-grade" style="color:' + esc(m.gradeColor) + '">' + esc(m.gradeLabel) + '</div>' +
        '<div class="job-title">' + esc(m.jobTitle) + '</div>' +
        '<div class="job-sub">' +
          '<span>\uD83C\uDF93 ' + esc(m.educationRequirement) + '</span>' +
          '<span>\uD83E\uDDD1\u200D\uD83D\uDCBC ' + esc(m.experienceRequirement) + '</span>' +
        '</div>' +
      '</div>' +
      '<div class="ring-slot-sm"></div>' +
    '</div>' +
    '<div class="job-pills">' + pillsHtml + '</div>' +
    '<ul class="job-reasons">' + reasonsHtml + '</ul>' +
    '<div class="apply-row">' + linksHtml + '</div>';

  var ringSlot = card.querySelector(".ring-slot-sm");
  if (ringSlot) ringSlot.appendChild(makeRing(m.matchScore, 64, 6));
  return card;
}

// ─── DOM refs ─────────────────────────────────────────────────────────────────
var dashGrid     = document.getElementById("dash-grid");
var dashEmpty    = document.getElementById("dash-empty");
var dashLoading  = document.getElementById("dash-loading");
var overlay      = document.getElementById("result-overlay");
var overlayBody  = document.getElementById("overlay-body");
var overlayClose = document.getElementById("overlay-close");
var overlayBg    = document.getElementById("overlay-backdrop");

// ─── Load history ─────────────────────────────────────────────────────────────
function loadHistory() {
  fetch("/api/history")
    .then(function(r) { return r.json(); })
    .then(function(data) {
      if (dashLoading) dashLoading.style.display = "none";

      if (!Array.isArray(data) || data.length === 0) {
        if (dashEmpty) dashEmpty.classList.remove("hidden");
        return;
      }

      if (dashGrid) {
        dashGrid.classList.remove("hidden");
        dashGrid.innerHTML = "";
        data.forEach(function(item) {
          dashGrid.appendChild(buildHistoryCard(item));
        });
      }
    })
    .catch(function(e) {
      console.error("Failed to load history:", e);
      if (dashLoading) dashLoading.style.display = "none";
      if (dashEmpty) dashEmpty.classList.remove("hidden");
    });
}

// ─── Build history card ───────────────────────────────────────────────────────
function buildHistoryCard(item) {
  var card  = document.createElement("div");
  card.className = "history-card";
  card.setAttribute("role", "button");
  card.setAttribute("tabindex", "0");
  card.setAttribute("aria-label", "Open analysis from " + esc(item.createdAt));

  var color = scoreColor(item.overallScore);
  var grade = letterGrade(item.overallScore);

  var topJobHtml = "";
  if (item.topJobTitle) {
    topJobHtml =
      '<div class="history-top-job">' +
        '<span>\uD83C\uDFC6</span>' +
        '<span class="history-top-job-title">' + esc(item.topJobTitle) + '</span>' +
        '<span style="margin-left:auto;font-size:12px;color:var(--text-muted);flex-shrink:0">' + (item.topJobScore || 0) + '%</span>' +
      '</div>';
  }

  card.innerHTML =
    '<div class="history-card-head">' +
      '<div class="history-score-badge" style="border-color:' + color + '33;background:' + color + '10">' +
        '<span class="history-score-num" style="color:' + color + '">' + item.overallScore + '</span>' +
        '<span class="history-score-grade" style="color:' + color + '">' + grade + '</span>' +
      '</div>' +
      '<span class="history-date">' + esc(item.createdAt) + '</span>' +
    '</div>' +
    '<div class="history-sub-bars">' +
      subBar("Skills", item.skillsScore) +
      subBar("Exp", item.experienceScore) +
      subBar("Edu", item.educationScore) +
    '</div>' +
    '<div class="history-snippet">' + esc(item.resumeSnippet) + '</div>' +
    topJobHtml;

  function open() { openAnalysis(item.id); }
  card.addEventListener("click", open);
  card.addEventListener("keydown", function(e) {
    if (e.key === "Enter" || e.key === " ") open();
  });
  return card;
}

function subBar(label, score) {
  var color = scoreColor(score);
  return '<div class="history-sub-bar">' +
    '<div class="history-sub-label">' + esc(label) + '</div>' +
    '<div class="history-sub-track">' +
      '<div class="history-sub-fill" style="width:' + score + '%;background:' + color + '"></div>' +
    '</div>' +
  '</div>';
}

// ─── Open overlay ─────────────────────────────────────────────────────────────
function openAnalysis(id) {
  if (!overlay || !overlayBody) return;
  overlayBody.innerHTML =
    '<div style="text-align:center;padding:48px 20px;color:var(--text-muted)">' +
      '<div style="font-size:24px;margin-bottom:12px">⏳</div>Loading…' +
    '</div>';
  overlay.classList.remove("hidden");
  document.body.style.overflow = "hidden";

  fetch("/api/history/" + id)
    .then(function(r) { return r.json(); })
    .then(function(data) {
      var result = data.result || {};
      renderOverlay(result.analysis, result.matches || []);
    })
    .catch(function(e) {
      overlayBody.innerHTML =
        '<div style="color:var(--text-muted);padding:24px">Failed to load: ' + esc(String(e)) + '</div>';
    });
}

function renderOverlay(analysis, matches) {
  if (!overlayBody || !analysis) return;
  overlayBody.innerHTML = "";

  // Score panel
  var scorePanel = document.createElement("div");
  scorePanel.className = "score-panel card";
  scorePanel.style.marginBottom = "24px";

  var ringWrap = document.createElement("div");
  ringWrap.className = "score-ring-wrap";
  ringWrap.appendChild(makeRing(analysis.overallScore, 110, 9));
  var ringLabel = document.createElement("div");
  ringLabel.className = "score-ring-label";
  ringLabel.textContent = "Resume Score";
  ringWrap.appendChild(ringLabel);
  scorePanel.appendChild(ringWrap);

  var barsDiv = document.createElement("div");
  barsDiv.className = "bars";
  barsDiv.appendChild(makeBar("Skills",     analysis.skillsScore));
  barsDiv.appendChild(makeBar("Experience", analysis.experienceScore));
  barsDiv.appendChild(makeBar("Education",  analysis.educationScore));
  scorePanel.appendChild(barsDiv);
  overlayBody.appendChild(scorePanel);

  // Summary
  if (analysis.summary) {
    var sum = document.createElement("p");
    sum.className = "summary-text";
    sum.textContent = analysis.summary;
    overlayBody.appendChild(sum);
  }

  // Skills
  var skills = analysis.skills || [];
  if (skills.length > 0) {
    var block = document.createElement("div");
    block.className = "block";
    block.innerHTML = '<div class="block-title">Detected Skills</div>';
    var pills = document.createElement("div");
    pills.className = "pills";
    skills.forEach(function(s) { pills.appendChild(makePill(s, "good")); });
    block.appendChild(pills);
    overlayBody.appendChild(block);
  }

  // Suggestions
  var sugs = analysis.suggestions || [];
  if (sugs.length > 0) {
    var block2 = document.createElement("div");
    block2.className = "block";
    block2.innerHTML = '<div class="block-title">Suggestions</div>';
    var ul = document.createElement("ul");
    ul.className = "suggestions";
    sugs.forEach(function(s) {
      var li = document.createElement("li");
      li.textContent = s;
      ul.appendChild(li);
    });
    block2.appendChild(ul);
    overlayBody.appendChild(block2);
  }

  // Jobs
  if (matches.length > 0) {
    var header = document.createElement("div");
    header.className = "results-section-header";
    header.innerHTML =
      '<div class="block-title big">Job Matches</div>' +
      '<span class="matches-count">' + matches.length + ' matches</span>';
    overlayBody.appendChild(header);

    var grid = document.createElement("div");
    grid.className = "job-grid";
    matches.forEach(function(m) { grid.appendChild(makeJobCard(m)); });
    overlayBody.appendChild(grid);
  }
}

// ─── Close overlay ────────────────────────────────────────────────────────────
function closeOverlay() {
  if (overlay) overlay.classList.add("hidden");
  document.body.style.overflow = "";
}
if (overlayClose) overlayClose.addEventListener("click", closeOverlay);
if (overlayBg)    overlayBg.addEventListener("click",    closeOverlay);
document.addEventListener("keydown", function(e) { if (e.key === "Escape") closeOverlay(); });

// ─── Model info bar ───────────────────────────────────────────────────────────
function loadModelInfo() {
  fetch("/api/model_info")
    .then(function(r) { return r.json(); })
    .then(function(d) {
      var shell = document.querySelector(".shell");
      if (!shell) return;

      // Insert model info bar at the top
      var bar = document.createElement("div");
      bar.className = "model-info-bar";
      bar.innerHTML =
        '<div class="model-info-dot"></div>' +
        '<span class="model-info-name">' + esc(d.modelName) + '</span>' +
        '<span class="model-info-badge ' + (d.isFinetuned ? "finetuned" : "base") + '">' +
          (d.isFinetuned ? "Fine-tuned" : "Base Model") +
        '</span>' +
        '<span class="model-info-stats">' +
          d.jobsCount.toLocaleString() + ' jobs · ' + d.skillsCount.toLocaleString() + ' skills' +
        '</span>';
      shell.insertBefore(bar, shell.firstChild);
    })
    .catch(function() {});
}

// ─── Init ─────────────────────────────────────────────────────────────────────
loadHistory();
loadModelInfo();
