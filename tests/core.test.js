const assert = require("assert");
const { calculateLevel, evaluateAttempt, canUnlockNextNode, updateStreak } = require("../server/progressionEngine");
const { evaluateSeoDetective, calculateMarketingMetrics } = require("../server/simulationEngine");
const { buildTutorSystemPrompt, checkRateLimit } = require("../server/aiTutorService");
const { validateWorkflow, simulateWorkflow } = require("../server/workflowSimulator");

// 1. Progression Engine
assert.strictEqual(calculateLevel(0), 1);
assert.strictEqual(calculateLevel(1450), 5);
const attempt = evaluateAttempt({ answers: { q1: "a", q2: "b" }, answerKey: { q1: "a", q2: "c" }, passingScore: 70 });
assert.strictEqual(attempt.score, 50);
assert.strictEqual(attempt.passed, false);
assert.strictEqual(canUnlockNextNode({ quizPassed: true, assignmentRequired: true, assignmentStatus: "SUBMITTED" }).unlocked, false);
assert.strictEqual(canUnlockNextNode({ quizPassed: true, assignmentRequired: true, assignmentStatus: "APPROVED" }).unlocked, true);
assert.strictEqual(updateStreak(null, 0), 1);

// 2. Simulation Engine
const seoRes = evaluateSeoDetective(["title", "meta", "h1", "alt"]);
assert.strictEqual(seoRes.score, 100);
assert.strictEqual(seoRes.passed, true);
const ga4 = calculateMarketingMetrics({ impressions: 10000, clicks: 500, adSpend: 250, conversions: 25, revenue: 1000 });
assert.strictEqual(ga4.ctrPercent, 5);
assert.strictEqual(ga4.cpc, 0.5);
assert.strictEqual(ga4.cpa, 10);
assert.strictEqual(ga4.roas, 4);

// 3. AI Tutor Service
const taPrompt = buildTutorSystemPrompt({ moduleTitle: "SEO", topicTitle: "Keywords", language: "ta" });
assert.ok(taPrompt.includes("Tamil"));
assert.strictEqual(checkRateLimit({ requestsInLastMinute: 15, maxPerMinute: 15 }).allowed, false);

// 4. Safe Workflow Simulator
assert.strictEqual(validateWorkflow([{ type: "INPUT" }]).valid, false);
const sim = simulateWorkflow([
  { type: "TRIGGER", label: "Lead Form" },
  { type: "AI_PROCESS", label: "Classify Lead" },
  { type: "APPROVAL", label: "Staff Review" },
  { type: "OUTPUT", label: "Email Draft" }
]);
assert.strictEqual(sim.status, "COMPLETED");
assert.strictEqual(sim.mode, "SIMULATED");
assert.strictEqual(sim.logs.length, 4);

console.log("ALL CORE TESTS PASSED (Progression, Simulation, AI Tutor, Workflow Simulator).");
