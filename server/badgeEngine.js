/**
 * LASAK EDU – Stage 3: Automatic Badge Unlocking Engine
 * Evaluates real DB records to unlock achievement badges without duplicates.
 */

const BADGE_CATALOG = [
  { code: "FIRST_LESSON", name: "First Lesson", description: "Complete your first topic lesson." },
  { code: "FIRST_QUIZ", name: "First Quiz", description: "Submit your first module quiz." },
  { code: "QUIZ_MASTER", name: "Quiz Master", description: "Pass 3 or more module quizzes." },
  { code: "FIRST_MODULE", name: "First Module Completed", description: "Complete all topics in any module." },
  { code: "PHASE_CHAMPION", name: "Phase Champion", description: "Complete 9 or more modules (Phase 1)." },
  { code: "STREAK_7", name: "7-Day Streak", description: "Learn across 7 distinct days." },
  { code: "STREAK_30", name: "30-Day Streak", description: "Learn across 30 distinct days." },
  { code: "ASSIGNMENT_PRO", name: "Assignment Pro", description: "Get an assignment approved by a mentor." },
  { code: "PERFECT_SCORE", name: "Perfect Score", description: "Score 100% on any module quiz." }
];

function computeEarnedBadges({ completedTopicsCount = 0, quizAttempts = [], completedModulesCount = 0, streakDays = 0, approvedAssignments = 0 }) {
  const earned = new Set();
  if (completedTopicsCount >= 1) earned.add("FIRST_LESSON");
  if (quizAttempts.length >= 1) earned.add("FIRST_QUIZ");
  if (quizAttempts.filter(a => a.passed).length >= 3) earned.add("QUIZ_MASTER");
  if (quizAttempts.some(a => a.score === 100)) earned.add("PERFECT_SCORE");
  if (completedModulesCount >= 1) earned.add("FIRST_MODULE");
  if (completedModulesCount >= 9) earned.add("PHASE_CHAMPION");
  if (streakDays >= 7) earned.add("STREAK_7");
  if (streakDays >= 30) earned.add("STREAK_30");
  if (approvedAssignments >= 1) earned.add("ASSIGNMENT_PRO");
  return BADGE_CATALOG.map(b => ({ ...b, unlocked: earned.has(b.code) }));
}

module.exports = { BADGE_CATALOG, computeEarnedBadges };
