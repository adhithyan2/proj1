/**
 * LASAK EDU – Phase 4: Centralized Progression & Gamification Engine
 * Runs server-side to enforce passing marks, idempotent XP, levels, and unlock rules.
 */

const LEVEL_THRESHOLDS = [0, 200, 500, 900, 1400, 2000, 2700, 3500, 4500, 6000];

function calculateLevel(totalXp) {
  let level = 1;
  for (let i = 0; i < LEVEL_THRESHOLDS.length; i++) {
    if (totalXp >= LEVEL_THRESHOLDS[i]) level = i + 1;
  }
  return level;
}

function evaluateAttempt({ answers, answerKey, passingScore = 70 }) {
  const total = Object.keys(answerKey).length;
  if (total === 0) return { score: 0, passed: false, correctCount: 0, total: 0 };
  let correctCount = 0;
  for (const [qId, expected] of Object.entries(answerKey)) {
    if (answers[qId] === expected) correctCount++;
  }
  const score = Math.round((correctCount / total) * 100);
  return { score, passed: score >= passingScore, correctCount, total };
}

function canUnlockNextNode({ quizPassed, assignmentRequired, assignmentStatus }) {
  if (!quizPassed) return { unlocked: false, reason: "Passing quiz/challenge score required." };
  if (assignmentRequired && assignmentStatus !== "APPROVED") {
    return { unlocked: false, reason: "Staff approval of practical assignment required." };
  }
  return { unlocked: true, reason: "Requirements satisfied." };
}

function updateStreak(lastActiveAt, currentStreak = 0, now = new Date()) {
  if (!lastActiveAt) return 1;
  const last = new Date(lastActiveAt);
  const diffDays = Math.floor((now - last) / (1000 * 60 * 60 * 24));
  if (diffDays === 0) return currentStreak;
  if (diffDays === 1) return currentStreak + 1;
  return 1;
}

/**
 * Transaction-safe idempotent XP award using Prisma.
 * Guarantees the same (studentId, eventType, referenceId) never double-awards XP.
 */
async function awardXpIdempotent(prisma, { studentId, eventType, referenceId, amount }) {
  return prisma.$transaction(async (tx) => {
    const existing = await tx.xpTransaction.findUnique({
      where: {
        studentId_eventType_referenceId: { studentId, eventType, referenceId }
      }
    });
    if (existing) {
      return { awarded: false, reason: "Already awarded for this event." };
    }

    await tx.xpTransaction.create({
      data: { studentId, eventType, referenceId, amount }
    });

    const student = await tx.studentProfile.findUnique({ where: { id: studentId } });
    const newXp = (student?.totalXp || 0) + amount;
    const newLevel = calculateLevel(newXp);
    const newStreak = updateStreak(student?.lastActiveAt, student?.streakDays || 0);

    const updated = await tx.studentProfile.update({
      where: { id: studentId },
      data: { totalXp: newXp, currentLevel: newLevel, streakDays: newStreak, lastActiveAt: new Date() }
    });

    return { awarded: true, totalXp: updated.totalXp, currentLevel: updated.currentLevel, streakDays: updated.streakDays };
  });
}

module.exports = {
  LEVEL_THRESHOLDS,
  calculateLevel,
  evaluateAttempt,
  canUnlockNextNode,
  updateStreak,
  awardXpIdempotent
};
