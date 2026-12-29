const viewTitles = {
  dashboard: ["Student Dashboard", "Welcome back, Agency Intern • Digital Marketing with AI Agents"],
  worldmap: ["Course World Map", "4 Phases • 18 Modules • Gamified Learning Progression"],
  simulations: ["Simulation Lab", "Interactive Digital Marketing practice using labeled educational data"],
  workflow: ["AI Agent Workflow Builder", "Visual node-based workflow designer & safe simulator"],
  profile: ["Student Profile & Skills", "XP, badges, and digital marketing skill mastery"],
  staff: ["Staff / Mentor Dashboard", "Assigned students & practical assignment review queue"],
  admin: ["Admin Console", "Users, RBAC, 18-module CMS, XP rules, and certificates"]
};

let currentRole = "student";
const REVIEW_QUEUE = [
  { id: 1, student: "Kavya R.", task: "M05 – 30-Day Social Media Calendar", status: "Under Review" },
  { id: 2, student: "Arjun M.", task: "M03 – SEO Audit & Keyword Plan", status: "Submitted" },
  { id: 3, student: "Priya S.", task: "M04 – Blog Outline & Content Brief", status: "Under Review" }
];

function switchView(viewId) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(b => b.classList.remove("active"));
  document.getElementById("view-" + viewId).classList.add("active");
  document.querySelector(`.nav-item[data-view="${viewId}"]`).classList.add("active");
  const [title, sub] = viewTitles[viewId];
  document.getElementById("page-title").textContent = title;
  document.getElementById("page-subtitle").textContent = sub;
}

document.querySelectorAll(".nav-item").forEach(btn => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

function renderSkills(targetId) {
  const el = document.getElementById(targetId);
  el.innerHTML = SKILLS.map(s => `
    <div class="skill-row">
      <div class="skill-meta"><span>${s.name}</span><span>${s.value}%</span></div>
      <div class="progress-bar"><div class="progress-fill" style="width:${s.value}%"></div></div>
    </div>
  `).join("");
}

function renderWorldMap() {
  const container = document.getElementById("worldmap-container");
  container.innerHTML = PHASES.map(phase => `
    <div class="phase-block">
      <div class="phase-title">${phase.name}</div>
      <div class="nodes-grid">
        ${phase.modules.map(m => `
          <div class="map-node ${m.status}" onclick="openTopicModal('${m.id}')">
            <div class="node-top">
              <span>MODULE ${m.num}</span>
              <span>${m.status.toUpperCase()}</span>
            </div>
            <div class="node-title">${m.title}</div>
            <div class="node-xp">&#9889; +${m.xp} XP &bull; ${m.duration}</div>
          </div>
        `).join("")}
      </div>
    </div>
  `).join("");
}

let cachedModules = [];

function openTopicModal(modId) {
  const m = cachedModules.find(x => x.id === modId);
  if (!m) return;
  document.getElementById("modal-phase").textContent = m.phaseTitle || `PHASE ${m.phase}`;
  document.getElementById("modal-title").textContent = `Module ${String(m.number).padStart(2, "0")}: ${m.title}`;
  document.getElementById("modal-duration").textContent = `${Math.round((m.durationMins || 120) / 60 * 10) / 10}h`;
  document.getElementById("modal-xp").textContent = `+${m.xp} XP`;
  document.getElementById("modal-status").textContent = `${m.status} (${m.completionPercent || 0}%)`;

  const topicsHtml = (m.topics || []).map((t, idx) => {
    const done = (m.completedTopics || []).includes(idx);
    const disabled = m.status === "LOCKED" ? "disabled" : "";
    return `
      <label style="display:flex; align-items:center; gap:8px; padding:6px 8px; border-radius:8px; background:rgba(255,255,255,0.03); font-size:12px;">
        <input type="checkbox" ${done ? "checked" : ""} ${disabled} onchange="completeTopic('${m.id}', ${idx})" />
        <span>${t}</span>
      </label>
    `;
  }).join("");

  const taskHtml = m.studentTask
    ? `<div style="margin-top:10px; padding:10px; border-radius:10px; background:rgba(245,158,11,0.08); border:1px solid rgba(245,158,11,0.3); font-size:12px;">
         <strong>Student Task:</strong> ${m.studentTask.title}<br>
         <span class="muted">Deliverable: ${m.studentTask.deliverable}</span>
       </div>`
    : "";

  document.getElementById("modal-desc").innerHTML = `
    <p style="margin-bottom:8px;">${m.goal || m.desc || ""}</p>
    <div style="font-size:12px; color:var(--teal); margin-bottom:10px;"><strong>AI Agent Connection:</strong> ${m.aiAgentConnection || ""}</div>
    <div style="max-height:190px; overflow-y:auto; display:grid; gap:6px; margin-bottom:6px;">${topicsHtml}</div>
    ${taskHtml}
  `;
  document.getElementById("topic-modal").classList.add("open");
}

async function completeTopic(modId, topicIdx) {
  try {
    const res = await fetch(`/api/modules/${modId}/topics/${topicIdx}/complete`, { method: "POST" });
    if (res.ok) {
      await loadCurriculumModules();
      await loadDashboard();
      openTopicModal(modId);
    }
  } catch (err) {
    console.error("Failed to save topic progress:", err);
  }
}

async function loadCurriculumModules() {
  const res = await fetch("/api/modules");
  if (!res.ok) return;
  const data = await res.json();
  cachedModules = data.modules || [];
  const container = document.getElementById("worldmap-container");
  if (!container) return;
  const groups = {};
  for (const m of cachedModules) {
    if (!groups[m.phaseTitle]) groups[m.phaseTitle] = [];
    groups[m.phaseTitle].push(m);
  }
  container.innerHTML = Object.entries(groups).map(([phaseName, mods]) => `
    <div class="phase-block">
      <div class="phase-title">${phaseName}</div>
      <div class="nodes-grid">
        ${mods.map(m => {
          const cls = m.status === "COMPLETED" ? "done" : m.status === "AVAILABLE" || m.status === "IN_PROGRESS" ? "current" : m.isBoss ? "boss" : "locked";
          return `
            <div class="map-node ${cls}" onclick="openTopicModal('${m.id}')">
              <div class="node-top">
                <span>MODULE ${String(m.number).padStart(2, "0")}</span>
                <span>${m.completionPercent || 0}% &bull; ${m.status}</span>
              </div>
              <div class="node-title">${m.title}</div>
              <div class="node-xp">&#9889; +${m.xp} XP &bull; ${(m.topics || []).length} topics</div>
            </div>
          `;
        }).join("")}
      </div>
    </div>
  `).join("");
}

function closeTopicModal() {
  document.getElementById("topic-modal").classList.remove("open");
}

async function evaluateSeoSim() {
  const inputs = [...document.querySelectorAll("#seo-checks input")];
  const selected = inputs.filter(i => i.checked).map(i => i.value);
  const result = document.getElementById("seo-result");
  const evalBtn = document.getElementById("seo-eval-btn");
  const retryBtn = document.getElementById("seo-retry-btn");

  if (selected.length === 0) {
    result.style.color = "#f59e0b";
    result.textContent = "Please select at least one SEO issue before evaluating.";
    return;
  }

  evalBtn.disabled = true;
  inputs.forEach(i => (i.disabled = true));
  result.style.color = "var(--muted)";
  result.textContent = "Evaluating audit on server...";

  try {
    const res = await fetch("/api/simulations/seo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ selected })
    });
    const data = await res.json();
    if (!res.ok) {
      result.style.color = "#f87171";
      result.textContent = data.error || "Sign in first to evaluate and earn XP.";
      evalBtn.disabled = false;
      inputs.forEach(i => (i.disabled = false));
      return;
    }

    const perfect = data.categoriesCorrect === 4;
    result.style.color = perfect ? "#22c55e" : "#f59e0b";
    result.innerHTML = `
      <div><strong>Score: ${data.categoriesCorrect}/4 categories (${data.score}%)</strong> ${data.xpAwarded > 0 ? `&bull; <span style="color:var(--gold)">+${data.xpAwarded} XP awarded!</span>` : `&bull; No new XP (already earned or incomplete)`}</div>
      <div class="muted" style="margin-top:6px;">${data.explanation}</div>
    `;
    retryBtn.style.display = "inline-block";
    if (typeof loadDashboard === "function") loadDashboard();
  } catch {
    result.style.color = "#f87171";
    result.textContent = "Server error while evaluating audit.";
    evalBtn.disabled = false;
    inputs.forEach(i => (i.disabled = false));
  }
}

let simCatalog = [];

async function loadSimCatalog() {
  try {
    const res = await fetch("/api/simulations");
    if (!res.ok) return;
    const data = await res.json();
    simCatalog = data.simulations || [];
    const cnt = document.getElementById("sim-catalog-count");
    if (cnt) cnt.textContent = `${data.completedCount || 0}/${data.totalCount || 18} Completed`;
    renderSimCatalog();
  } catch (err) {
    console.error("Failed to load simulations:", err);
  }
}

function renderSimCatalog() {
  const grid = document.getElementById("sim-catalog-grid");
  if (!grid) return;
  const q = (document.getElementById("sim-search")?.value || "").toLowerCase();
  const phase = document.getElementById("sim-phase-filter")?.value || "all";
  const filtered = simCatalog.filter(s => {
    const matchQ = !q || s.title.toLowerCase().includes(q) || s.scenario.toLowerCase().includes(q);
    const matchP = phase === "all" || String(s.phase) === phase;
    return matchQ && matchP;
  });
  grid.innerHTML = filtered.length
    ? filtered.map(s => `
        <div class="map-node ${s.completed ? 'done' : 'current'}" onclick="openSimRunner('${s.id}')">
          <div class="node-top">
            <span>M${String(s.moduleNumber).padStart(2, "0")} &bull; ${s.difficulty}</span>
            <span>${s.completed ? "DONE" : "TRY"}</span>
          </div>
          <div class="node-title">${s.title}</div>
          <div class="node-xp">&#9889; +${s.xp} XP</div>
        </div>
      `).join("")
    : `<p class="muted">No simulations match your filter.</p>`;
}

function openSimRunner(simId) {
  const s = simCatalog.find(x => x.id === simId);
  const runner = document.getElementById("sim-active-runner");
  if (!s || !runner) return;
  const datasetHtml = s.dataset ? `
    <div class="table-wrap" style="margin:10px 0;">
      <table class="data-table">
        <thead><tr>${s.dataset.headers.map(h => `<th>${h}</th>`).join("")}</tr></thead>
        <tbody>${s.dataset.rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody>
      </table>
    </div>` : "";
  runner.style.display = "block";
  runner.innerHTML = `
    <div style="padding:18px; border-radius:12px; background:rgba(59,130,246,0.08); border:1px solid rgba(59,130,246,0.35);">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <strong>${s.title} (${s.difficulty}) &bull; <span style="color:var(--gold)">+${s.xp} XP</span></strong>
        <button class="modal-close" onclick="document.getElementById('sim-active-runner').style.display='none'">&times;</button>
      </div>
      <div style="font-size:12px; color:var(--teal); margin-bottom:6px;"><strong>Learning Objective:</strong> ${s.learningObjective || ""}</div>
      <div class="muted" style="font-size:12px; margin-bottom:8px;"><strong>Concept Brief:</strong> ${s.conceptBrief || ""}</div>
      <p style="font-size:13px; margin-bottom:8px;"><strong>Agency Scenario:</strong> ${s.scenario}</p>
      ${datasetHtml}
      <div class="check-group" id="runner-opts">
        ${s.options.map((opt, i) => `<label><input type="radio" name="sim_opt" value="${i}" /> ${opt}</label>`).join("")}
      </div>
      <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
        <button class="btn btn-primary btn-sm" onclick="submitCatalogSim('${s.id}')">Submit Decision</button>
        <button class="btn btn-sm" style="background:rgba(255,255,255,0.08);" onclick="document.getElementById('runner-hint').style.display='block'">Show Hint</button>
      </div>
      <div id="runner-hint" class="muted" style="display:none; margin-top:8px; font-size:12px;"><strong>Hint:</strong> ${s.hint || ""}</div>
      <div id="runner-result" class="sim-result"></div>
    </div>
  `;
}

async function submitCatalogSim(simId) {
  const chosen = document.querySelector('#runner-opts input[name="sim_opt"]:checked');
  const out = document.getElementById("runner-result");
  if (!chosen) {
    out.style.color = "#f59e0b";
    out.textContent = "Please choose an option first.";
    return;
  }
  const res = await fetch(`/api/simulations/${simId}/submit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ selectedIndex: Number(chosen.value) })
  });
  const data = await res.json();
  if (!res.ok) {
    out.style.color = "#f87171";
    out.textContent = data.error || "Submission failed.";
    return;
  }
  out.style.color = data.passed ? "#22c55e" : "#f59e0b";
  out.innerHTML = `${data.passed ? `Correct! +${data.xpAwarded} XP awarded` : "Not quite — review explanation below"}<br><span class="muted">${data.explanation}</span>`;
  await loadSimCatalog();
  if (typeof loadDashboard === "function") loadDashboard();
}

function retrySeoSim() {
  document.querySelectorAll("#seo-checks input").forEach(i => {
    i.checked = false;
    i.disabled = false;
  });
  document.getElementById("seo-eval-btn").disabled = false;
  document.getElementById("seo-retry-btn").style.display = "none";
  document.getElementById("seo-result").innerHTML = "";
}

function runWorkflowSim() {
  const nodes = [...document.querySelectorAll("#workflow-chain .wf-node")];
  const log = document.getElementById("wf-log");
  log.innerHTML = "";
  nodes.forEach((n, idx) => {
    setTimeout(() => {
      nodes.forEach(x => x.classList.remove("active-run"));
      n.classList.add("active-run");
      log.innerHTML += `[SIM] Step ${idx + 1}: ${n.innerText.replace(/\s+/g, " ")} — OK<br>`;
    }, idx * 450);
  });
}

function openAuthModal() {
  document.getElementById("login-error").textContent = "";
  document.getElementById("auth-modal").classList.add("open");
}

function closeAuthModal() {
  document.getElementById("auth-modal").classList.remove("open");
}

async function handleLogin(e) {
  e.preventDefault();
  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  const errEl = document.getElementById("login-error");
  const btn = document.getElementById("login-submit-btn");
  errEl.textContent = "";
  btn.disabled = true;
  btn.textContent = "Signing in...";

  try {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    const data = await res.json();
    if (!res.ok) {
      errEl.textContent = data.error || "Login failed.";
      return;
    }
    applyAuthenticatedUser(data.user);
    closeAuthModal();
  } catch {
    errEl.textContent = "Unable to reach server. Make sure node server/server.js is running.";
  } finally {
    btn.disabled = false;
    btn.textContent = "Sign In";
  }
}

async function loadDashboard() {
  try {
    const res = await fetch("/api/dashboard");
    if (!res.ok) return;
    const data = await res.json();

    // Update topbar & KPIs from real DB records
    const xpPill = document.querySelector(".pill-xp");
    const lvlPill = document.querySelector(".pill-level");
    const streakEl = document.getElementById("streak-display");
    if (xpPill) xpPill.textContent = `⚡ ${data.totalXp} XP`;
    if (lvlPill) lvlPill.textContent = `Lvl ${data.level}`;
    if (streakEl) streakEl.textContent = `🔥 ${data.streakDays} Days`;

    const kpis = document.querySelectorAll("#view-dashboard .kpi");
    if (kpis.length >= 4) {
      kpis[0].querySelector(".kpi-value").textContent = `${data.progressPercent}%`;
      kpis[0].querySelector(".progress-fill").style.width = `${data.progressPercent}%`;
      kpis[0].querySelector(".kpi-foot").textContent = `${data.completedModules} of ${data.totalModules} modules completed`;
      kpis[1].querySelector(".kpi-value").textContent = data.totalXp;
      kpis[1].querySelector(".kpi-foot").textContent = `Level ${data.level} (DB-backed)`;
      kpis[3].querySelector(".kpi-value").textContent = data.pendingSubmissions;
    }

    // Real leaderboard from DB
    const lb = document.querySelector(".leaderboard");
    if (lb && Array.isArray(data.leaderboard)) {
      lb.innerHTML = data.leaderboard.length
        ? data.leaderboard.map((u, i) => `<li class="${u.isMe ? 'me' : ''}"><span>${i + 1}. ${u.name}</span><span>${u.xp} XP</span></li>`).join("")
        : `<li><span class="muted">No student XP recorded yet.</span></li>`;
    }

    // Real module states on World Map
    if (Array.isArray(data.modules)) {
      const container = document.getElementById("worldmap-container");
      const groups = {};
      for (const m of data.modules) {
        if (!groups[m.phaseTitle]) groups[m.phaseTitle] = [];
        groups[m.phaseTitle].push(m);
      }
      container.innerHTML = Object.entries(groups).map(([phaseName, mods]) => `
        <div class="phase-block">
          <div class="phase-title">${phaseName}</div>
          <div class="nodes-grid">
            ${mods.map(m => {
              const cls = m.status === "COMPLETED" ? "done" : m.status === "AVAILABLE" ? "current" : m.isBoss ? "boss" : "locked";
              return `
                <div class="map-node ${cls}" onclick="openTopicModal('${m.id}')">
                  <div class="node-top">
                    <span>MODULE ${String(m.number).padStart(2, "0")}</span>
                    <span>${m.status}</span>
                  </div>
                  <div class="node-title">${m.title}</div>
                  <div class="node-xp">&#9889; +${m.xp} XP &bull; ${Math.round(m.durationMins / 60 * 10) / 10}h</div>
                </div>
              `;
            }).join("")}
          </div>
        </div>
      `).join("");
    }
  } catch (err) {
    console.error("Dashboard load error:", err);
  }
}

function applyAuthenticatedUser(user) {
  const role = user.role.toLowerCase();
  currentRole = role;
  document.getElementById("role-badge-label").textContent = `${user.fullName} (${user.role})`;
  const staffBtn = document.querySelector('.nav-item[data-view="staff"]');
  const adminBtn = document.querySelector('.nav-item[data-view="admin"]');
  if (staffBtn) staffBtn.style.display = (role === "staff" || role === "admin") ? "flex" : "none";
  if (adminBtn) adminBtn.style.display = (role === "admin") ? "flex" : "none";
  loadDashboard();
  loadCurriculumModules();
  loadSimCatalog();
  if (role === "staff") switchView("staff");
  else if (role === "admin") switchView("admin");
  else switchView("dashboard");
}

async function checkSession() {
  try {
    const res = await fetch("/api/auth/me");
    if (res.ok) {
      const data = await res.json();
      applyAuthenticatedUser(data.user);
    } else {
      openAuthModal();
    }
  } catch {
    openAuthModal();
  }
}

checkSession();

function renderReviewQueue() {
  const body = document.getElementById("review-queue-body");
  if (!body) return;
  body.innerHTML = REVIEW_QUEUE.map(item => `
    <tr>
      <td><strong>${item.student}</strong></td>
      <td>${item.task}</td>
      <td><span class="badge ${item.status === 'Approved' ? 'badge-teal' : item.status === 'Revision Required' ? 'badge-gold' : 'badge-purple'}">${item.status}</span></td>
      <td>
        <button class="btn btn-sm btn-primary" onclick="updateReview(${item.id}, 'Approved')">Approve</button>
        <button class="btn btn-sm" style="background:rgba(245,158,11,0.22); color:#fcd34d;" onclick="updateReview(${item.id}, 'Revision Required')">Revise</button>
      </td>
    </tr>
  `).join("");
  const pending = REVIEW_QUEUE.filter(r => r.status !== "Approved").length;
  const counter = document.getElementById("staff-pending-count");
  if (counter) counter.textContent = pending;
}

function updateReview(id, status) {
  const item = REVIEW_QUEUE.find(r => r.id === id);
  if (item) {
    item.status = status;
    renderReviewQueue();
  }
}

renderSkills("dashboard-skills");
renderSkills("profile-skills");
renderWorldMap();
renderReviewQueue();
