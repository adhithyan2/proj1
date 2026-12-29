/**
 * LASAK EDU – Stage 3: Curriculum-Based Quiz & Adaptive Learning Engine
 * Generates quizzes directly from server/curriculum.js (never unrelated generic questions).
 * Correct answers are strictly withheld until after server-side submission.
 */
const { CURRICULUM } = require("./curriculum");

function generateQuizForModule(moduleId, difficulty = "Beginner") {
  const mod = CURRICULUM.find(m => m.id === moduleId);
  if (!mod) return null;

  const topics = mod.topics || [];
  const primaryTopic = topics[0] || mod.title;
  const secondaryTopic = topics[1] || mod.title;

  const questions = [
    {
      id: `${moduleId}_q1`,
      type: "MCQ",
      topic: primaryTopic,
      difficulty,
      prompt: `What is the primary goal of Module ${String(mod.number).padStart(2, "0")}: ${mod.title}?`,
      options: [
        mod.goal,
        "Replace all human strategy and customer research with unchecked automation.",
        "Run paid ads without measuring any conversions or KPIs.",
        "Publish random content daily without a target audience."
      ],
      correctIndex: 0,
      explanation: mod.goal
    },
    {
      id: `${moduleId}_q2`,
      type: "TRUE_FALSE",
      topic: secondaryTopic,
      difficulty,
      prompt: `True or False: In "${mod.title}", human review and approval remain important alongside AI Agents.`,
      options: ["True", "False"],
      correctIndex: 0,
      explanation: mod.aiAgentConnection || "Human judgement and approval keep AI Agent workflows safe and aligned with business goals."
    },
    {
      id: `${moduleId}_q3`,
      type: "SCENARIO",
      topic: primaryTopic,
      difficulty,
      prompt: `Scenario: A student is applying "${mod.title}" for their practice brand. Which takeaway should guide their decision?`,
      options: [
        (mod.keyTakeaways && mod.keyTakeaways[0]) || "Start with the customer and measurable goals.",
        "Ignore customer data and copy competitors blindly.",
        "Avoid documenting KPIs or tracking results.",
        "Skip testing and launch at maximum budget immediately."
      ],
      correctIndex: 0,
      explanation: (mod.keyTakeaways && mod.keyTakeaways[0]) || "Always ground marketing decisions in customer value and measurable KPIs."
    }
  ];

  return { moduleId, title: mod.title, difficulty, questions };
}

function stripAnswers(quiz) {
  return {
    moduleId: quiz.moduleId,
    title: quiz.title,
    difficulty: quiz.difficulty,
    questions: quiz.questions.map(q => ({
      id: q.id,
      type: q.type,
      topic: q.topic,
      difficulty: q.difficulty,
      prompt: q.prompt,
      options: q.options
    }))
  };
}

function evaluateQuizSubmission(quiz, answers = {}, passingScore = 70) {
  let correct = 0;
  const weakTopics = [];
  const breakdown = quiz.questions.map(q => {
    const selected = answers[q.id];
    const isCorrect = Number(selected) === q.correctIndex;
    if (isCorrect) correct++;
    else weakTopics.push(q.topic);
    return {
      id: q.id,
      topic: q.topic,
      isCorrect,
      correctIndex: q.correctIndex,
      explanation: q.explanation
    };
  });
  const score = quiz.questions.length > 0 ? Math.round((correct / quiz.questions.length) * 100) : 0;
  const passed = score >= passingScore;
  const recommendedDifficulty = score >= 90 ? "Advanced" : score >= 70 ? "Intermediate" : "Beginner";
  return { score, passed, correct, total: quiz.questions.length, weakTopics: [...new Set(weakTopics)], recommendedDifficulty, breakdown };
}

module.exports = { generateQuizForModule, stripAnswers, evaluateQuizSubmission };
