/**
 * LASAK EDU – Full-Stack HTTP & REST API Server (Zero External Dependencies)
 * Connects the responsive frontend in /app to persistent DB storage with real auth & RBAC.
 */
const http = require("http");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { loadDb, saveDb, hashPassword, verifyPassword, getStudentXp, getStudentStreak } = require("./db");
const { getSessionUser, setSessionCookie, clearSessionCookie } = require("./auth");
const { calculateLevel } = require("./progressionEngine");
const { validateWorkflow, simulateWorkflow } = require("./workflowSimulator");
const { CURRICULUM } = require("./curriculum");
const { generateQuizForModule, stripAnswers, evaluateQuizSubmission } = require("./quizEngine");
const { computeEarnedBadges } = require("./badgeEngine");
const { getPublicSimulations, evaluateSimulation } = require("./simulationCatalog");

const APP_DIR = path.join(__dirname, "..", "app");
const PORT = Number(process.env.PORT || 3000);

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".svg": "image/svg+xml"
};

function sendJson(res, status, data) {
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "X-Content-Type-Options": "nosniff" });
  res.end(JSON.stringify(data));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let raw = "";
    req.on("data", chunk => {
      raw += chunk;
      if (raw.length > 1_000_000) reject(new Error("Payload too large"));
    });
    req.on("end", () => {
      if (!raw) return resolve({});
      try { resolve(JSON.parse(raw)); } catch { reject(new Error("Invalid JSON")); }
    });
    req.on("error", reject);
  });
}

function awardXp(db, studentId, eventType, referenceId, amount) {
  const exists = db.xpTransactions.some(
    t => t.studentId === studentId && t.eventType === eventType && t.referenceId === referenceId
  );
  if (exists) return { awarded: false };
  db.xpTransactions.push({
    id: "xp_" + crypto.randomBytes(6).toString("hex"),
    studentId,
    eventType,
    referenceId,
    amount,
    createdAt: new Date().toISOString()
  });
  return { awarded: true, amount };
}

function getModuleStatus(db, userId, mod) {
  const userProg = db.progress[userId] || {};
  if (userProg[mod.id]?.status) return userProg[mod.id].status;
  if (mod.number === 1) return "AVAILABLE";
  const prev = db.modules.find(m => m.number === mod.number - 1);
  if (prev && userProg[prev.id]?.status === "COMPLETED") return "AVAILABLE";
  return "LOCKED";
}

function createServer() {
  return http.createServer(async (req, res) => {
    const url = new URL(req.url, `http://${req.headers.host || "localhost"}`);
    const pathname = url.pathname;

    try {
      // --- API ROUTES ---
      if (pathname.startsWith("/api/")) {
        const db = loadDb();

        // Auth: Login
        if (pathname === "/api/auth/login" && req.method === "POST") {
          const { email, password } = await readBody(req);
          if (!email || !password) return sendJson(res, 400, { error: "Email and password are required." });
          const user = db.users.find(u => u.email.toLowerCase() === String(email).toLowerCase() && u.isActive);
          if (!user || !verifyPassword(String(password), user.passwordHash)) {
            return sendJson(res, 401, { error: "Invalid email or password." });
          }
          setSessionCookie(res, user);
          db.auditLogs.push({
            id: "log_" + crypto.randomBytes(4).toString("hex"),
            actorId: user.id,
            action: "LOGIN",
            entityId: user.id,
            createdAt: new Date().toISOString()
          });
          saveDb(db);
          return sendJson(res, 200, {
            user: { id: user.id, email: user.email, fullName: user.fullName, role: user.role }
          });
        }

        // Auth: Logout
        if (pathname === "/api/auth/logout" && req.method === "POST") {
          clearSessionCookie(res);
          return sendJson(res, 200, { ok: true });
        }

        // Auth: Me
        const sessionUser = getSessionUser(req, db);
        if (pathname === "/api/auth/me" && req.method === "GET") {
          if (!sessionUser) return sendJson(res, 401, { error: "Not authenticated" });
          return sendJson(res, 200, { user: sessionUser });
        }

        // All remaining API routes require authentication
        if (!sessionUser) return sendJson(res, 401, { error: "Authentication required." });

        // Dashboard (real DB-driven stats)
        if (pathname === "/api/dashboard" && req.method === "GET") {
          const xp = getStudentXp(db, sessionUser.id);
          const streak = getStudentStreak(db, sessionUser.id);
          const modulesWithStatus = db.modules.map(m => ({
            ...m,
            status: getModuleStatus(db, sessionUser.id, m)
          }));
          const completedCount = modulesWithStatus.filter(m => m.status === "COMPLETED").length;
          const mySubmissions = db.submissions.filter(s => s.studentId === sessionUser.id);
          const pendingSubmissions = mySubmissions.filter(s => s.status !== "APPROVED").length;

          const leaderboard = db.users
            .filter(u => u.role === "STUDENT")
            .map(u => ({ name: u.fullName, xp: getStudentXp(db, u.id), isMe: u.id === sessionUser.id }))
            .sort((a, b) => b.xp - a.xp);

          return sendJson(res, 200, {
            user: sessionUser,
            totalXp: xp,
            level: calculateLevel(xp),
            streakDays: streak,
            completedModules: completedCount,
            totalModules: db.modules.length,
            progressPercent: Math.round((completedCount / db.modules.length) * 100),
            pendingSubmissions,
            modules: modulesWithStatus,
            notifications: db.notifications.filter(n => n.userId === sessionUser.id).slice(-10).reverse(),
            leaderboard,
            settings: db.settings
          });
        }

        // Modules list (enriched from server/curriculum.js as single source of truth)
        if (pathname === "/api/modules" && req.method === "GET") {
          const userProg = db.progress[sessionUser.id] || {};
          const modules = db.modules.map(m => {
            const c = CURRICULUM.find(x => x.id === m.id) || {};
            const completedTopics = userProg[m.id]?.completedTopics || [];
            const totalTopics = (c.topics || []).length;
            const percent = totalTopics > 0 ? Math.round((completedTopics.length / totalTopics) * 100) : 0;
            return {
              ...m,
              title: c.title || m.title,
              phaseTitle: c.phaseTitle || m.phaseTitle,
              goal: c.goal || m.desc,
              topics: c.topics || [],
              aiAgentConnection: c.aiAgentConnection || "",
              keyTakeaways: c.keyTakeaways || [],
              studentTask: c.studentTask || null,
              completedTopics,
              completionPercent: percent,
              status: getModuleStatus(db, sessionUser.id, m)
            };
          });
          return sendJson(res, 200, { modules });
        }

        // Toggle / save individual topic completion (persisted in DB)
        const topicMatch = pathname.match(/^\/api\/modules\/([^/]+)\/topics\/(\d+)\/complete$/);
        if (topicMatch && req.method === "POST") {
          const modId = topicMatch[1];
          const topicIdx = Number(topicMatch[2]);
          const mod = db.modules.find(m => m.id === modId);
          const c = CURRICULUM.find(x => x.id === modId);
          if (!mod || !c) return sendJson(res, 404, { error: "Module not found." });
          if (getModuleStatus(db, sessionUser.id, mod) === "LOCKED") {
            return sendJson(res, 403, { error: "Module is locked. Complete the previous module first." });
          }
          if (topicIdx < 0 || topicIdx >= c.topics.length) {
            return sendJson(res, 400, { error: "Invalid topic index." });
          }
          if (!db.progress[sessionUser.id]) db.progress[sessionUser.id] = {};
          const entry = db.progress[sessionUser.id][modId] || { status: "IN_PROGRESS", completedTopics: [], bestScore: 0 };
          if (!Array.isArray(entry.completedTopics)) entry.completedTopics = [];
          if (!entry.completedTopics.includes(topicIdx)) {
            entry.completedTopics.push(topicIdx);
            awardXp(db, sessionUser.id, "TOPIC_COMPLETE", `${modId}_t${topicIdx}`, db.settings.xpLesson);
          }
          const allDone = entry.completedTopics.length === c.topics.length;
          entry.status = allDone ? "COMPLETED" : "IN_PROGRESS";
          entry.updatedAt = new Date().toISOString();
          db.progress[sessionUser.id][modId] = entry;
          if (allDone) {
            const nextMod = db.modules.find(m => m.number === mod.number + 1);
            if (nextMod && !db.progress[sessionUser.id][nextMod.id]) {
              db.progress[sessionUser.id][nextMod.id] = { status: "AVAILABLE", completedTopics: [], bestScore: 0, updatedAt: new Date().toISOString() };
            }
          }
          saveDb(db);
          return sendJson(res, 200, {
            moduleId: modId,
            completedTopics: entry.completedTopics,
            completionPercent: Math.round((entry.completedTopics.length / c.topics.length) * 100),
            status: entry.status,
            totalXp: getStudentXp(db, sessionUser.id)
          });
        }

        // Complete module step/challenge (backend-validated, idempotent XP)
        const completeMatch = pathname.match(/^\/api\/modules\/([^/]+)\/complete$/);
        if (completeMatch && req.method === "POST") {
          const modId = completeMatch[1];
          const mod = db.modules.find(m => m.id === modId);
          if (!mod) return sendJson(res, 404, { error: "Module not found." });
          const currentStatus = getModuleStatus(db, sessionUser.id, mod);
          if (currentStatus === "LOCKED") {
            return sendJson(res, 403, { error: "Module is locked. Complete the previous module first." });
          }

          const body = await readBody(req);
          const score = Math.max(0, Math.min(100, Number(body.score || 0)));
          const passed = score >= db.settings.passingMarks;
          if (!db.progress[sessionUser.id]) db.progress[sessionUser.id] = {};

          db.progress[sessionUser.id][mod.id] = {
            status: passed ? "COMPLETED" : "IN_PROGRESS",
            stepCompleted: 6,
            bestScore: Math.max(db.progress[sessionUser.id][mod.id]?.bestScore || 0, score),
            updatedAt: new Date().toISOString()
          };

          let xpResult = { awarded: false };
          if (passed) {
            xpResult = awardXp(db, sessionUser.id, "MODULE_COMPLETE", mod.id, mod.xp);
            const nextMod = db.modules.find(m => m.number === mod.number + 1);
            if (nextMod) {
              if (!db.progress[sessionUser.id][nextMod.id]) {
                db.progress[sessionUser.id][nextMod.id] = {
                  status: "AVAILABLE",
                  stepCompleted: 0,
                  bestScore: 0,
                  updatedAt: new Date().toISOString()
                };
              }
            }
          }
          saveDb(db);
          return sendJson(res, 200, {
            moduleId: mod.id,
            passed,
            score,
            passingMarks: db.settings.passingMarks,
            xpAwarded: xpResult.awarded ? xpResult.amount : 0,
            totalXp: getStudentXp(db, sessionUser.id)
          });
        }

        // Simulation Lab Catalog (All 18 modules, answers stripped)
        if (pathname === "/api/simulations" && req.method === "GET") {
          const attempts = (db.simulationAttempts || []).filter(a => a.studentId === sessionUser.id);
          const simulations = getPublicSimulations().map(s => {
            const best = attempts.filter(a => a.simId === s.id).sort((a, b) => b.score - a.score)[0];
            return { ...s, completed: Boolean(best?.passed), bestScore: best ? best.score : null };
          });
          return sendJson(res, 200, {
            simulations,
            completedCount: simulations.filter(s => s.completed).length,
            totalCount: simulations.length
          });
        }

        // Submit catalog simulation (server-side validation + idempotent XP)
        const simSubMatch = pathname.match(/^\/api\/simulations\/(sim_m\d+)\/submit$/);
        if (simSubMatch && req.method === "POST") {
          const simId = simSubMatch[1];
          const { selectedIndex } = await readBody(req);
          const result = evaluateSimulation(simId, selectedIndex);
          if (!result) return sendJson(res, 404, { error: "Simulation not found." });
          if (!Array.isArray(db.simulationAttempts)) db.simulationAttempts = [];
          db.simulationAttempts.push({
            id: "sa_" + crypto.randomBytes(4).toString("hex"),
            studentId: sessionUser.id,
            simId,
            score: result.score,
            passed: result.passed,
            createdAt: new Date().toISOString()
          });
          let xpAwarded = 0;
          if (result.passed) {
            const resXp = awardXp(db, sessionUser.id, "CATALOG_SIM_PASS", simId, result.xp);
            if (resXp.awarded) xpAwarded = resXp.amount;
          }
          saveDb(db);
          return sendJson(res, 200, { ...result, xpAwarded, totalXp: getStudentXp(db, sessionUser.id) });
        }

        // SEO Detective Simulation (4 distinct categories; title + keywords grouped as 1 category; 50 XP once)
        if (pathname === "/api/simulations/seo" && req.method === "POST") {
          const { selected = [] } = await readBody(req);
          const hasTitleCat = selected.includes("title") || selected.includes("keywords");
          const hasMetaCat = selected.includes("meta");
          const hasH1Cat = selected.includes("h1");
          const hasAltCat = selected.includes("alt");
          const categoriesCorrect = [hasTitleCat, hasMetaCat, hasH1Cat, hasAltCat].filter(Boolean).length;
          const score = Math.round((categoriesCorrect / 4) * 100);
          const passed = categoriesCorrect === 4;
          let xpAwarded = 0;
          if (passed) {
            const resXp = awardXp(db, sessionUser.id, "SIMULATION_PASS", "seo_detective", 50);
            if (resXp.awarded) xpAwarded = resXp.amount;
          }
          saveDb(db);
          return sendJson(res, 200, {
            dataSource: "SIMULATED EDUCATIONAL DATA",
            categoriesCorrect,
            totalCategories: 4,
            score,
            passed,
            xpAwarded,
            totalXp: getStudentXp(db, sessionUser.id),
            explanation: "The 4 distinct SEO issue categories are: (1) Title & target keywords (weak <title>Home</title>), (2) Empty meta description, (3) Multiple H1 headings, and (4) Missing image alt attribute."
          });
        }

        // Workflows
        if (pathname === "/api/workflows" && req.method === "GET") {
          const workflows = db.workflows.filter(w => w.studentId === sessionUser.id || sessionUser.role === "ADMIN");
          return sendJson(res, 200, { workflows });
        }
        if (pathname === "/api/workflows" && req.method === "POST") {
          const { name, nodes } = await readBody(req);
          const validation = validateWorkflow(nodes);
          if (!validation.valid) return sendJson(res, 400, { error: "Invalid workflow", details: validation.errors });
          const wf = {
            id: "wf_" + crypto.randomBytes(5).toString("hex"),
            studentId: sessionUser.id,
            name: String(name || "Untitled Workflow").slice(0, 80),
            nodes,
            executions: [],
            updatedAt: new Date().toISOString()
          };
          db.workflows.push(wf);
          saveDb(db);
          return sendJson(res, 201, { workflow: wf });
        }
        const wfRunMatch = pathname.match(/^\/api\/workflows\/([^/]+)\/run$/);
        if (wfRunMatch && req.method === "POST") {
          const wf = db.workflows.find(w => w.id === wfRunMatch[1]);
          if (!wf) return sendJson(res, 404, { error: "Workflow not found." });
          if (wf.studentId !== sessionUser.id && sessionUser.role !== "ADMIN") {
            return sendJson(res, 403, { error: "Forbidden." });
          }
          const sim = simulateWorkflow(wf.nodes);
          const exec = { id: "ex_" + crypto.randomBytes(4).toString("hex"), ...sim, createdAt: new Date().toISOString() };
          wf.executions.unshift(exec);
          saveDb(db);
          return sendJson(res, 200, { execution: exec });
        }

        // Assignments / Submissions
        if (pathname === "/api/submissions" && req.method === "GET") {
          const items = sessionUser.role === "STUDENT"
            ? db.submissions.filter(s => s.studentId === sessionUser.id)
            : db.submissions;
          return sendJson(res, 200, { submissions: items });
        }
        if (pathname === "/api/submissions" && req.method === "POST") {
          const { moduleId, title, content } = await readBody(req);
          if (!title || !content) return sendJson(res, 400, { error: "Title and content are required." });
          const sub = {
            id: "sub_" + crypto.randomBytes(5).toString("hex"),
            studentId: sessionUser.id,
            studentName: sessionUser.fullName,
            moduleId: String(moduleId || "m01"),
            title: String(title).slice(0, 120),
            content: String(content).slice(0, 4000),
            status: "SUBMITTED",
            marks: null,
            feedback: "",
            submittedAt: new Date().toISOString()
          };
          db.submissions.unshift(sub);
          saveDb(db);
          return sendJson(res, 201, { submission: sub });
        }

        // Staff RBAC routes
        if (pathname === "/api/staff/queue" && req.method === "GET") {
          if (sessionUser.role !== "STAFF" && sessionUser.role !== "ADMIN") {
            return sendJson(res, 403, { error: "Staff or Admin role required." });
          }
          return sendJson(res, 200, { queue: db.submissions });
        }
        const reviewMatch = pathname.match(/^\/api\/staff\/review\/([^/]+)$/);
        if (reviewMatch && req.method === "POST") {
          if (sessionUser.role !== "STAFF" && sessionUser.role !== "ADMIN") {
            return sendJson(res, 403, { error: "Staff or Admin role required." });
          }
          const sub = db.submissions.find(s => s.id === reviewMatch[1]);
          if (!sub) return sendJson(res, 404, { error: "Submission not found." });
          const { status, marks, feedback } = await readBody(req);
          if (!["APPROVED", "REVISION_REQUESTED", "REJECTED"].includes(status)) {
            return sendJson(res, 400, { error: "Invalid review status." });
          }
          sub.status = status;
          sub.marks = typeof marks === "number" ? marks : sub.marks;
          sub.feedback = String(feedback || "").slice(0, 1000);
          db.notifications.push({
            id: "n_" + crypto.randomBytes(4).toString("hex"),
            userId: sub.studentId,
            title: `Assignment ${status.replace("_", " ")}`,
            message: `${sub.title}: ${sub.feedback || "Reviewed by mentor."}`,
            isRead: false,
            createdAt: new Date().toISOString()
          });
          db.auditLogs.push({
            id: "log_" + crypto.randomBytes(4).toString("hex"),
            actorId: sessionUser.id,
            action: `REVIEW_${status}`,
            entityId: sub.id,
            createdAt: new Date().toISOString()
          });
          saveDb(db);
          return sendJson(res, 200, { submission: sub });
        }

        // Stage 3: Quiz Engine (answers strictly stripped before submission)
        const quizGetMatch = pathname.match(/^\/api\/quizzes\/([^/]+)$/);
        if (quizGetMatch && req.method === "GET") {
          const difficulty = url.searchParams.get("difficulty") || "Beginner";
          const quiz = generateQuizForModule(quizGetMatch[1], difficulty);
          if (!quiz) return sendJson(res, 404, { error: "Quiz not found for module." });
          return sendJson(res, 200, { quiz: stripAnswers(quiz) });
        }

        const quizSubMatch = pathname.match(/^\/api\/quizzes\/([^/]+)\/submit$/);
        if (quizSubMatch && req.method === "POST") {
          const modId = quizSubMatch[1];
          const { answers = {}, difficulty = "Beginner" } = await readBody(req);
          const quiz = generateQuizForModule(modId, difficulty);
          if (!quiz) return sendJson(res, 404, { error: "Quiz not found for module." });
          const result = evaluateQuizSubmission(quiz, answers, db.settings.passingMarks);
          if (!Array.isArray(db.quizAttempts)) db.quizAttempts = [];
          db.quizAttempts.push({
            id: "qa_" + crypto.randomBytes(4).toString("hex"),
            studentId: sessionUser.id,
            moduleId: modId,
            difficulty,
            score: result.score,
            passed: result.passed,
            weakTopics: result.weakTopics,
            createdAt: new Date().toISOString()
          });
          let xpAwarded = 0;
          if (result.passed) {
            const xpRes = awardXp(db, sessionUser.id, "QUIZ_PASS", modId, 100);
            if (xpRes.awarded) xpAwarded = xpRes.amount;
          }
          saveDb(db);
          return sendJson(res, 200, { ...result, xpAwarded, totalXp: getStudentXp(db, sessionUser.id) });
        }

        // Stage 3: Badges (computed from real DB records)
        if (pathname === "/api/badges" && req.method === "GET") {
          const userProg = db.progress[sessionUser.id] || {};
          const completedTopicsCount = Object.values(userProg).reduce((sum, p) => sum + ((p.completedTopics || []).length), 0);
          const completedModulesCount = Object.values(userProg).filter(p => p.status === "COMPLETED").length;
          const quizAttempts = (db.quizAttempts || []).filter(a => a.studentId === sessionUser.id);
          const approvedAssignments = db.submissions.filter(s => s.studentId === sessionUser.id && s.status === "APPROVED").length;
          const streakDays = getStudentStreak(db, sessionUser.id);
          const badges = computeEarnedBadges({ completedTopicsCount, quizAttempts, completedModulesCount, streakDays, approvedAssignments });
          return sendJson(res, 200, { badges, earnedCount: badges.filter(b => b.unlocked).length });
        }

        // Stage 3: Privacy-conscious Leaderboard (weekly | monthly | overall)
        if (pathname === "/api/leaderboard" && req.method === "GET") {
          const period = url.searchParams.get("period") || "overall";
          const now = Date.now();
          const cutoff = period === "weekly" ? now - 7 * 86400000 : period === "monthly" ? now - 30 * 86400000 : 0;
          const rows = db.users
            .filter(u => u.role === "STUDENT")
            .map(u => {
              const xp = db.xpTransactions
                .filter(t => t.studentId === u.id && (!cutoff || new Date(t.createdAt).getTime() >= cutoff))
                .reduce((s, t) => s + t.amount, 0);
              const parts = u.fullName.split(" ");
              const displayName = parts.length > 1 ? `${parts[0]} ${parts[1][0]}.` : u.fullName;
              return { displayName, xp, isMe: u.id === sessionUser.id };
            })
            .sort((a, b) => b.xp - a.xp)
            .map((r, i) => ({ rank: i + 1, ...r }));
          return sendJson(res, 200, { period, leaderboard: rows });
        }

        // Admin RBAC routes
        if (pathname === "/api/admin/overview" && req.method === "GET") {
          if (sessionUser.role !== "ADMIN") {
            return sendJson(res, 403, { error: "Admin role required." });
          }
          return sendJson(res, 200, {
            users: db.users.map(u => ({ id: u.id, email: u.email, fullName: u.fullName, role: u.role, isActive: u.isActive })),
            modulesCount: db.modules.length,
            submissionsCount: db.submissions.length,
            certificatesCount: db.certificates.length,
            settings: db.settings
          });
        }
        if (pathname === "/api/admin/users" && req.method === "POST") {
          if (sessionUser.role !== "ADMIN") {
            return sendJson(res, 403, { error: "Admin role required." });
          }
          const { email, fullName, password, role } = await readBody(req);
          if (!email || !fullName || !password || !["STUDENT", "STAFF", "ADMIN"].includes(role)) {
            return sendJson(res, 400, { error: "Valid email, fullName, password, and role are required." });
          }
          if (db.users.some(u => u.email.toLowerCase() === String(email).toLowerCase())) {
            return sendJson(res, 409, { error: "Email already exists." });
          }
          const newUser = {
            id: "u_" + crypto.randomBytes(5).toString("hex"),
            email: String(email).toLowerCase(),
            passwordHash: hashPassword(String(password)),
            fullName: String(fullName),
            role,
            isActive: true,
            createdAt: new Date().toISOString()
          };
          db.users.push(newUser);
          saveDb(db);
          return sendJson(res, 201, {
            user: { id: newUser.id, email: newUser.email, fullName: newUser.fullName, role: newUser.role }
          });
        }

        return sendJson(res, 404, { error: "API endpoint not found." });
      }

      // --- STATIC FILES ---
      let filePath = path.join(APP_DIR, pathname === "/" ? "index.html" : pathname);
      if (!filePath.startsWith(APP_DIR)) return sendJson(res, 403, { error: "Forbidden" });
      if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
        filePath = path.join(APP_DIR, "index.html");
      }
      const ext = path.extname(filePath);
      res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
      fs.createReadStream(filePath).pipe(res);
    } catch (err) {
      sendJson(res, 500, { error: err.message || "Internal server error" });
    }
  });
}

if (require.main === module) {
  const server = createServer();
  server.listen(PORT, () => {
    console.log(`LASAK EDU server running at http://localhost:${PORT}`);
  });
}

module.exports = { createServer };
