/**
 * LASAK EDU – Curriculum-Wide Simulation Catalog (All 18 Modules, 4 Phases)
 * Sourced directly from server/curriculum.js. All datasets are labeled SIMULATED EDUCATIONAL DATA.
 */
const { CURRICULUM } = require("./curriculum");

const SIMULATION_SCENARIOS = {
  m01: { difficulty: "Beginner", xp: 50, scenario: "A local bakery gets 40 cake orders/month from Instagram + WhatsApp without print ads. Choose the best SMART objective.", options: ["Get 100 WhatsApp cake orders in 30 days at <₹120 cost/order", "Get more customers soon", "Post every day without tracking", "Print 5,000 flyers"], correctIndex: 0, explanation: "SMART objectives are Specific, Measurable, Achievable, Relevant, and Time-bound." },
  m02: { difficulty: "Beginner", xp: 50, scenario: "A driving school ad sends traffic to a 11-field form on a cluttered homepage. What fix improves conversion rate fastest?", options: ["Use a focused landing page with 1 offer, 3 benefits, testimonial, and a 3-field form", "Add 4 pop-ups", "Hide the CTA button", "Add more navigation links"], correctIndex: 0, explanation: "Focused landing pages with short forms and clear CTAs remove friction and boost CRO." },
  m03: { difficulty: "Intermediate", xp: 75, scenario: "A shoe store tries to rank a product page for 'how to choose running shoes' (informational intent) and fails. Best fix?", options: ["Write a helpful buying guide blog targeting that keyword and link to the product page", "Stuff the keyword 30 times on the product page", "Delete the product page", "Ignore search intent"], correctIndex: 0, explanation: "Content must match search intent: informational queries need guides; transactional queries need product pages." },
  m04: { difficulty: "Beginner", xp: 50, scenario: "Which content asset is BEST for turning anonymous blog readers into email leads?", options: ["A free 1-page checklist/PDF lead magnet in exchange for email", "A generic 'About Us' page", "A random motivational quote", "A 10-second logo animation"], correctIndex: 0, explanation: "Lead magnets solve a specific problem for free in exchange for contact details." },
  m05: { difficulty: "Beginner", xp: 50, scenario: "Your Instagram Insights show followers are most active at 9 PM and save 'how-to' carousels. What should you do?", options: ["Schedule more how-to carousels around 8:30–9 PM", "Post only plain promo images at 6 AM", "Stop checking analytics", "Use 30 unrelated hashtags"], correctIndex: 0, explanation: "Data-driven scheduling and doubling down on high-save formats increases organic reach." },
  m06: { difficulty: "Intermediate", xp: 75, scenario: "A paid course targeting 'data analytics course' gets wasted clicks from 'free data analytics course pdf'. Best action?", options: ["Add 'free' and 'pdf' as negative keywords", "Double the daily budget", "Switch everything to broad match", "Remove conversion tracking"], correctIndex: 0, explanation: "Negative keywords prevent your ads from showing on irrelevant, low-intent searches." },
  m07: { difficulty: "Intermediate", xp: 75, scenario: "A Meta ad campaign's frequency hits 6.0 and CTR drops by half. What is the likely cause & fix?", options: ["Ad fatigue — refresh creatives with new angles/formats", "Increase budget 5x immediately", "Switch objective from Leads to Traffic", "Turn off retargeting forever"], correctIndex: 0, explanation: "High frequency + falling CTR signals ad fatigue; refreshing creatives restores performance." },
  m08: { difficulty: "Beginner", xp: 50, scenario: "A company wants to grow its email list quickly. Should it buy a list of 50,000 emails?", options: ["No — build an opt-in list ethically using lead magnets and signup forms", "Yes — bigger lists always sell more", "Yes — ignore spam complaints", "Send daily WhatsApp broadcasts without opt-in"], correctIndex: 0, explanation: "Purchased lists harm sender reputation, trigger spam filters, and violate privacy rules." },
  m09: { difficulty: "Intermediate", xp: 75, scenario: "Ad spend: ₹50,000. Revenue: ₹2,00,000. Total costs (ads + product + ops): ₹1,70,000. What is ROAS?", options: ["4.0x (₹2,00,000 ÷ ₹50,000)", "1.17x", "17.6%", "0.25x"], correctIndex: 0, explanation: "ROAS = Revenue from ads ÷ Ad spend = 4x. ROI = (2,00,000 − 1,70,000) ÷ 1,70,000 ≈ 17.6%." },
  m10: { difficulty: "Beginner", xp: 50, scenario: "An AI tool drafts a blog with a confident tax-limit statistic you have never seen before. Best action?", options: ["Fact-check it against the official government source before publishing", "Publish immediately because AI sounds confident", "Paste your entire customer list into a free tool", "Ignore editorial review"], correctIndex: 0, explanation: "LLMs can hallucinate confidently; always verify factual claims with trusted sources." },
  m11: { difficulty: "Intermediate", xp: 75, scenario: "Which prompt formula produces the most consistent marketing output?", options: ["Role + Task + Context + Format + Constraints", "Just write 'make an ad'", "Copy-paste a competitor's name only", "Ask with no word limits or audience"], correctIndex: 0, explanation: "Structured prompts with role, task, context, format, and constraints dramatically improve quality." },
  m12: { difficulty: "Intermediate", xp: 75, scenario: "What is the key difference between an AI Assistant (chatbot) and an AI Agent?", options: ["An agent can work through multi-step goals using tools and actions within human-set limits", "An assistant uses APIs autonomously", "An agent never needs instructions", "There is no difference"], correctIndex: 0, explanation: "An assistant answers questions; an agent plans steps, calls tools, and completes workflows toward a goal." },
  m13: { difficulty: "Intermediate", xp: 75, scenario: "In a Google Ads AI Agent workflow, which action should ALWAYS require human approval?", options: ["Increasing ad budget or launching a new campaign", "Reading weekly campaign data", "Flagging high-spend zero-conversion keywords", "Drafting a summary sheet"], correctIndex: 0, explanation: "High-risk actions involving money or public launches must stay human-approved." },
  m14: { difficulty: "Advanced", xp: 100, scenario: "A lead workflow stops for 2 days because a CRM login expired. What prevents losing leads?", options: ["Add error handling: alert the admin and save leads to a backup Google Sheet", "Remove all triggers", "Run the workflow every 1 second", "Disable logging"], correctIndex: 0, explanation: "Retries, alerts, and fallback backup paths ensure no lead is lost silently." },
  m15: { difficulty: "Intermediate", xp: 75, scenario: "Sales drop 30% on Sunday — the same pattern as the last 8 Sundays. What should an Analytics Agent report?", options: ["Normal weekend pattern, no urgent action needed", "Emergency! Stop all campaigns", "Delete Sunday data", "Double Meta budget"], correctIndex: 0, explanation: "Good agents compare against seasonal/weekday baselines and alert thresholds to avoid false alarms." },
  m16: { difficulty: "Advanced", xp: 100, scenario: "Which framework qualifies whether a lead has Budget, Authority, Need, and Timeline?", options: ["BANT", "SWOT", "ROAS", "SERP"], correctIndex: 0, explanation: "BANT stands for Budget, Authority, Need, and Timeline." },
  m17: { difficulty: "Advanced", xp: 100, scenario: "A reporting agent only needs to read GA4 metrics. What permission should it receive?", options: ["Read-only access (Principle of Least Privilege)", "Full Admin access to edit & delete", "Public unauthenticated access", "Shared personal password"], correctIndex: 0, explanation: "Least privilege limits damage if an agent makes an error or encounters prompt injection." },
  m18: { difficulty: "Advanced", xp: 150, scenario: "What makes a Final Capstone AI-Powered Digital Marketing project stand out to employers?", options: ["A real strategy + measurable KPIs + a working, secure AI workflow with human approval + case study", "Only listing tool names without results", "Skipping security & error handling", "Submitting an empty slide deck"], correctIndex: 0, explanation: "Employers value business impact, secure human-in-the-loop workflows, and clear case studies." }
};

const SIMULATION_DATASETS = {
  m03: {
    headers: ["Keyword", "Monthly Volume (Sim)", "Difficulty (0–100)", "Intent"],
    rows: [
      ["Running shoes", "12,000", "78", "Mixed / Broad"],
      ["Best running shoes for beginners", "3,200", "35", "Commercial"],
      ["Affordable running shoes India", "2,400", "28", "Commercial"],
      ["Buy running shoes online", "5,100", "52", "Transactional"]
    ]
  },
  m09: {
    headers: ["Metric", "Value (Simulated)"],
    rows: [
      ["Ad Spend", "₹50,000"],
      ["Revenue from Ads", "₹2,00,000"],
      ["Product + Ops Cost", "₹1,20,000"],
      ["Total Cost", "₹1,70,000"]
    ]
  }
};

const SIMULATIONS = CURRICULUM.map(mod => {
  const s = SIMULATION_SCENARIOS[mod.id] || {
    difficulty: "Beginner", xp: 50, scenario: mod.goal, options: ["Apply best practice", "Ignore KPIs"], correctIndex: 0, explanation: mod.goal
  };
  return {
    id: `sim_${mod.id}`,
    moduleId: mod.id,
    moduleNumber: mod.number,
    phase: mod.phase,
    phaseTitle: mod.phaseTitle,
    title: `${mod.title} – Agency Simulation`,
    dataSource: "SIMULATED EDUCATIONAL DATA",
    learningObjective: mod.goal,
    conceptBrief: (mod.keyTakeaways && mod.keyTakeaways[0]) || mod.goal,
    hint: `Focus on: ${(mod.keyTakeaways && mod.keyTakeaways[1]) || mod.aiAgentConnection || mod.goal}`,
    dataset: SIMULATION_DATASETS[mod.id] || null,
    takeaway: mod.aiAgentConnection || "",
    difficulty: s.difficulty,
    xp: s.xp,
    scenario: s.scenario,
    options: s.options,
    correctIndex: s.correctIndex,
    explanation: s.explanation
  };
});

function getPublicSimulations() {
  return SIMULATIONS.map(({ correctIndex, explanation, ...pub }) => pub);
}

function evaluateSimulation(simId, selectedIndex) {
  const sim = SIMULATIONS.find(s => s.id === simId);
  if (!sim) return null;
  const correct = Number(selectedIndex) === sim.correctIndex;
  return {
    simId: sim.id,
    dataSource: sim.dataSource,
    passed: correct,
    score: correct ? 100 : 0,
    correctIndex: sim.correctIndex,
    explanation: sim.explanation,
    xp: correct ? sim.xp : 0
  };
}

module.exports = { SIMULATIONS, getPublicSimulations, evaluateSimulation };
