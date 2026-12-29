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

function openTopicModal(modId) {
  let found = null, phaseName = "";
  for (const p of PHASES) {
    const m = p.modules.find(x => x.id === modId);
    if (m) { found = m; phaseName = p.name; break; }
  }
  if (!found) return;
  document.getElementById("modal-phase").textContent = phaseName;
  document.getElementById("modal-title").textContent = `Module ${found.num}: ${found.title}`;
  document.getElementById("modal-desc").textContent = found.desc;
  document.getElementById("modal-duration").textContent = found.duration;
  document.getElementById("modal-xp").textContent = `+${found.xp} XP`;
  document.getElementById("modal-status").textContent = found.status.toUpperCase();
  document.getElementById("topic-modal").classList.add("open");
}

function closeTopicModal() {
  document.getElementById("topic-modal").classList.remove("open");
}

function evaluateSeoSim() {
  const checked = [...document.querySelectorAll("#seo-checks input:checked")].map(i => i.value);
  const result = document.getElementById("seo-result");
  if (checked.length === 4) {
    result.style.color = "#22c55e";
    result.textContent = "Perfect! 4/4 SEO issues identified (+50 simulated XP).";
  } else {
    result.style.color = "#f59e0b";
    result.textContent = `You found ${checked.length}/4 issues. Inspect title, meta description, duplicate H1, and image alt text.`;
  }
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
  document.getElementById("auth-modal").classList.add("open");
}

function closeAuthModal() {
  document.getElementById("auth-modal").classList.remove("open");
}

function setRole(role) {
  currentRole = role;
  document.getElementById("role-badge-label").textContent = "Active Role: " + role.toUpperCase();
  const staffBtn = document.querySelector('.nav-item[data-view="staff"]');
  const adminBtn = document.querySelector('.nav-item[data-view="admin"]');
  if (staffBtn) staffBtn.style.display = (role === "staff" || role === "admin") ? "flex" : "none";
  if (adminBtn) adminBtn.style.display = (role === "admin") ? "flex" : "none";
  closeAuthModal();
  if (role === "staff") switchView("staff");
  else if (role === "admin") switchView("admin");
  else switchView("dashboard");
}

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
