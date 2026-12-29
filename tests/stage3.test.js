const assert = require("assert");
const { generateQuizForModule, stripAnswers, evaluateQuizSubmission } = require("../server/quizEngine");
const { computeEarnedBadges } = require("../server/badgeEngine");

// 1. Quiz generation & answer protection
const quiz = generateQuizForModule("m01", "Beginner");
assert.strictEqual(quiz.questions.length, 3);
const stripped = stripAnswers(quiz);
assert.strictEqual(stripped.questions[0].correctIndex, undefined, "Answers must be stripped before submission");
assert.strictEqual(stripped.questions[0].explanation, undefined, "Explanations must be stripped before submission");

// 2. Quiz scoring & weak topic detection
const resFail = evaluateQuizSubmission(quiz, { m01_q1: 0, m01_q2: 1, m01_q3: 2 }, 70);
assert.strictEqual(resFail.passed, false);
assert.ok(resFail.weakTopics.length > 0);
assert.strictEqual(resFail.recommendedDifficulty, "Beginner");

const resPerfect = evaluateQuizSubmission(quiz, { m01_q1: 0, m01_q2: 0, m01_q3: 0 }, 70);
assert.strictEqual(resPerfect.score, 100);
assert.strictEqual(resPerfect.passed, true);
assert.strictEqual(resPerfect.recommendedDifficulty, "Advanced");

// 3. Badge unlocking
const badges = computeEarnedBadges({
  completedTopicsCount: 1,
  quizAttempts: [{ passed: true, score: 100 }, { passed: true, score: 80 }, { passed: true, score: 90 }],
  completedModulesCount: 1,
  streakDays: 7,
  approvedAssignments: 1
});
const unlocked = badges.filter(b => b.unlocked).map(b => b.code);
for (const code of ["FIRST_LESSON", "FIRST_QUIZ", "QUIZ_MASTER", "PERFECT_SCORE", "FIRST_MODULE", "STREAK_7", "ASSIGNMENT_PRO"]) {
  assert.ok(unlocked.includes(code), `Expected badge ${code} to unlock`);
}
assert.ok(!unlocked.includes("STREAK_30"), "30-day streak should remain locked");

console.log("ALL STAGE 3 TESTS PASSED (Quiz Engine, Answer Protection, Adaptive Learning, Badges).");
