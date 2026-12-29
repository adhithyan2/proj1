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

        // Modules list
        if (pathname === "/api/modules" && req.method === "GET") {
          const modules = db.modules.map(m => ({ ...m, status: getModuleStatus(db, sessionUser.id, m) }));
          return sendJson(res, 200, { modules });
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

        // SEO Detective Simulation (contextual evaluation — multiple H1s NOT blindly flagged)
        if (pathname === "/api/simulations/seo" && req.method === "POST") {
          const { selected = [] } = await readBody(req);
          const validIssues = ["title", "meta", "alt"];
          const found = validIssues.filter(id => selected.includes(id));
          const score = Math.round((found.length / validIssues.length) * 100);
          const passed = score >= 67;
          let xpAwarded = 0;
          if (passed) {
            const resXp = awardXp(db, sessionUser.id, "SIMULATION_PASS", "seo_detective", db.settings.xpSimulation);
            if (resXp.awarded) xpAwarded = resXp.amount;
            saveDb(db);
          }
          return sendJson(res, 200, {
            dataSource: "SIMULATED EDUCATIONAL DATA",
            score,
            passed,
            xpAwarded,
            explanation: "Missing <title> keywords, empty meta description, and missing image alt text are clear issues. Multiple <h1> elements are NOT automatically invalid SEO when used with clear section hierarchy."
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
