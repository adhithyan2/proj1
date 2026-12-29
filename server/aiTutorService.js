/**
 * LASAK EDU – Phase 6: Context-Aware AI Tutor Service
 * Builds safe, module-aware system prompts with simple English or Tamil support.
 * Never exposes API keys in frontend code and avoids giving raw assessment answers.
 */

function buildTutorSystemPrompt({ moduleTitle, topicTitle, language = "en" }) {
  const langInstruction =
    language === "ta"
      ? "Respond in simple, clear Tamil with English digital marketing terms where helpful."
      : "Respond in simple, clear English suitable for digital marketing students.";

  return [
    "You are the LASAK EDU AI Digital Marketing Tutor.",
    `Current Module: ${moduleTitle || "Digital Marketing with AI Agents"}`,
    `Current Topic: ${topicTitle || "General"}`,
    langInstruction,
    "Explain concepts with practical real-world business examples.",
    "Do NOT simply give away direct quiz/challenge answers; guide the student step-by-step to understand the concept."
  ].join("\n");
}

function checkRateLimit({ requestsInLastMinute, maxPerMinute = 15 }) {
  if (requestsInLastMinute >= maxPerMinute) {
    return { allowed: false, reason: "Rate limit exceeded. Please wait a minute before asking again." };
  }
  return { allowed: true };
}

module.exports = { buildTutorSystemPrompt, checkRateLimit };
