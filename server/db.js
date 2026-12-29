/**
 * LASAK EDU – Persistent Local Database Store (JSON-backed with atomic writes)
 * Mirrors the relational schema in prisma/schema.prisma for zero-dependency execution.
 * Replace with Prisma/PostgreSQL adapter when DATABASE_URL is provisioned.
 */
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const DB_FILE = path.join(__dirname, "..", "data", "lasak_db.json");

function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString("hex");
  const derived = crypto.scryptSync(password, salt, 64).toString("hex");
  return `${salt}:${derived}`;
}

function verifyPassword(password, stored) {
  if (!stored || !stored.includes(":")) return false;
  const [salt, key] = stored.split(":");
  const derived = crypto.scryptSync(password, salt, 64);
  const keyBuf = Buffer.from(key, "hex");
  if (derived.length !== keyBuf.length) return false;
  return crypto.timingSafeEqual(derived, keyBuf);
}

const DEFAULT_MODULES = [
  { id: "m01", number: 1, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Digital Marketing Fundamentals", skill: "Digital Marketing Fundamentals", xp: 200, durationMins: 120, isBoss: false, desc: "Core marketing funnels, buyer personas, value propositions, and agency workflows." },
  { id: "m02", number: 2, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Website & Landing Page Marketing", skill: "Digital Marketing Fundamentals", xp: 250, durationMins: 150, isBoss: false, desc: "High-converting landing page anatomy, CTAs, trust signals, and UX fundamentals." },
  { id: "m03", number: 3, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Search Engine Optimization (SEO)", skill: "SEO", xp: 300, durationMins: 210, isBoss: false, desc: "On-page SEO, technical audits, heading structure, metadata, and keyword research." },
  { id: "m04", number: 4, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Content Marketing", skill: "Content Marketing", xp: 250, durationMins: 150, isBoss: false, desc: "Content strategy, blog outlines, audience briefs, and editorial calendars." },
  { id: "m05", number: 5, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Social Media Marketing", skill: "Social Media Marketing", xp: 250, durationMins: 180, isBoss: false, desc: "Platform strategy, reels planning, caption writing, and engagement analysis." },
  { id: "m06", number: 6, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Google Ads & Paid Search", skill: "Google Ads", xp: 350, durationMins: 210, isBoss: false, desc: "Search campaigns, ad groups, keyword match types, ad copy, and simulated budgets." },
  { id: "m07", number: 7, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Meta Ads & Social Media Advertising", skill: "Meta Ads", xp: 350, durationMins: 180, isBoss: false, desc: "Campaign objectives, audience targeting, creatives, and funnel planning." },
  { id: "m08", number: 8, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Email Marketing and Lead Nurturing", skill: "Email Marketing", xp: 250, durationMins: 150, isBoss: false, desc: "Segmentation, nurture sequences, subject lines, and open/click analysis." },
  { id: "m09", number: 9, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING", title: "Web Analytics and GA4", skill: "Marketing Analytics", xp: 500, durationMins: 240, isBoss: true, desc: "BOSS: Traffic trends, conversions, CTR, CPC, CPA, ROAS, and reporting." },
  { id: "m10", number: 10, phase: 2, phaseTitle: "PHASE 2 – UNDERSTAND & APPLY AI", title: "AI Tools Exploration and Fact-Check Challenge", skill: "Generative AI", xp: 300, durationMins: 150, isBoss: false, desc: "Compare AI tools, spot hallucinations, and fact-check marketing claims." },
  { id: "m11", number: 11, phase: 2, phaseTitle: "PHASE 2 – UNDERSTAND & APPLY AI", title: "Build a Marketing Prompt Library", skill: "Generative AI", xp: 300, durationMins: 150, isBoss: false, desc: "Design reusable prompts for SEO, ads, email, and social content." },
  { id: "m12", number: 12, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING", title: "Design Your First AI Agent on Paper", skill: "AI Agents", xp: 300, durationMins: 120, isBoss: false, desc: "Map triggers, inputs, tools, outputs, and human approval before automating." },
  { id: "m13", number: 13, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING", title: "AI Agents for Digital Marketing", skill: "AI Agents", xp: 350, durationMins: 180, isBoss: false, desc: "Agent architectures tailored to real digital marketing agency workflows." },
  { id: "m14", number: 14, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING", title: "Build Your First Automated Marketing Workflow", skill: "Marketing Automation", xp: 400, durationMins: 210, isBoss: false, desc: "Build, validate, and simulate your first end-to-end marketing automation." },
  { id: "m15", number: 15, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING", title: "Build a Weekly Marketing Report Agent", skill: "Marketing Analytics", xp: 400, durationMins: 180, isBoss: false, desc: "Automate KPI summaries and weekly insights from marketing data." },
  { id: "m16", number: 16, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING", title: "Design an AI-Assisted Lead Management System", skill: "AI Agents", xp: 450, durationMins: 210, isBoss: false, desc: "Lead capture, AI scoring, CRM routing, and human approval." },
  { id: "m17", number: 17, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING", title: "Create a Security & Risk Plan for Your AI Agent", skill: "AI Agents", xp: 350, durationMins: 150, isBoss: false, desc: "Guardrails, privacy, approvals, and risk mitigation." },
  { id: "m18", number: 18, phase: 4, phaseTitle: "PHASE 4 – BUILD YOUR CAPSTONE", title: "Final Capstone: AI-Powered Digital Marketing Agent", skill: "AI Agents", xp: 1000, durationMins: 600, isBoss: true, desc: "FINAL BOSS: Complete 16-deliverable AI-powered digital marketing agency capstone." }
];

function buildInitialState() {
  return {
    settings: {
      passingMarks: 70,
      xpLesson: 50,
      xpSimulation: 100,
      aiProviderConfigured: Boolean(process.env.OPENAI_API_KEY || process.env.GEMINI_API_KEY)
    },
    users: [
      {
        id: "u_admin",
        email: "admin@lasakedu.in",
        passwordHash: hashPassword("Admin@123"),
        fullName: "LASAK Admin",
        role: "ADMIN",
        isActive: true,
        createdAt: new Date().toISOString()
      },
      {
        id: "u_staff",
        email: "mentor@lasakedu.in",
        passwordHash: hashPassword("Mentor@123"),
        fullName: "Meera K. (Mentor)",
        role: "STAFF",
        isActive: true,
        createdAt: new Date().toISOString()
      },
      {
        id: "u_student",
        email: "student@lasakedu.in",
        passwordHash: hashPassword("Student@123"),
        fullName: "Agency Student",
        role: "STUDENT",
        isActive: true,
        createdAt: new Date().toISOString()
      }
    ],
    staffAssignments: [
      { staffId: "u_staff", studentId: "u_student" }
    ],
    modules: DEFAULT_MODULES,
    progress: {
      // userId -> { moduleId: { status, stepCompleted, bestScore, updatedAt } }
      u_student: {
        m01: { status: "AVAILABLE", stepCompleted: 0, bestScore: 0, updatedAt: new Date().toISOString() }
      }
    },
    xpTransactions: [],
    submissions: [
      {
        id: "sub_1",
        studentId: "u_student",
        studentName: "Agency Student",
        moduleId: "m01",
        title: "M01 – Buyer Persona & Funnel Plan",
        content: "Initial draft funnel mapping awareness, consideration, and conversion stages for a local clinic.",
        status: "SUBMITTED",
        marks: null,
        feedback: "",
        submittedAt: new Date().toISOString()
      }
    ],
    workflows: [
      {
        id: "wf_1",
        studentId: "u_student",
        name: "Lead Qualification Agent",
        nodes: [
          { type: "TRIGGER", label: "Lead Form Submitted" },
          { type: "INPUT", label: "Collect Lead Information" },
          { type: "AI_PROCESS", label: "AI Lead Classification" },
          { type: "APPROVAL", label: "Human Staff Approval" },
          { type: "OUTPUT", label: "Create Follow-up Draft" }
        ],
        executions: [],
        updatedAt: new Date().toISOString()
      }
    ],
    notifications: [
      {
        id: "n_1",
        userId: "u_student",
        title: "Welcome to LASAK EDU",
        message: "Start Module 01: Digital Marketing Fundamentals to earn your first XP.",
        isRead: false,
        createdAt: new Date().toISOString()
      }
    ],
    auditLogs: [],
    certificates: []
  };
}

function loadDb() {
  if (!fs.existsSync(DB_FILE)) {
    const dir = path.dirname(DB_FILE);
    fs.mkdirSync(dir, { recursive: true });
    const initial = buildInitialState();
    saveDb(initial);
    return initial;
  }
  return JSON.parse(fs.readFileSync(DB_FILE, "utf8"));
}

function saveDb(state) {
  const dir = path.dirname(DB_FILE);
  fs.mkdirSync(dir, { recursive: true });
  const tmp = DB_FILE + ".tmp";
  fs.writeFileSync(tmp, JSON.stringify(state, null, 2), "utf8");
  fs.renameSync(tmp, DB_FILE);
}

function getStudentXp(db, userId) {
  return db.xpTransactions
    .filter(t => t.studentId === userId)
    .reduce((sum, t) => sum + t.amount, 0);
}

function getStudentStreak(db, userId) {
  const dates = new Set(
    db.xpTransactions
      .filter(t => t.studentId === userId)
      .map(t => t.createdAt.slice(0, 10))
  );
  return dates.size;
}

module.exports = {
  DB_FILE,
  loadDb,
  saveDb,
  hashPassword,
  verifyPassword,
  getStudentXp,
  getStudentStreak
};
