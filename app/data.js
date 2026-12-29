const SKILLS = [
  { name: "SEO Skill Score", value: 82 },
  { name: "Content Marketing Score", value: 76 },
  { name: "Social Media Marketing Score", value: 88 },
  { name: "Google Ads Practice Score", value: 45 },
  { name: "Meta Ads Practice Score", value: 20 },
  { name: "Analytics Skill Score (GA4)", value: 15 },
  { name: "AI Agent Building Progress", value: 10 }
];

const PHASES = [
  {
    name: "PHASE 1 – MASTER DIGITAL MARKETING",
    modules: [
      { id: "m01", num: "01", title: "Digital Marketing Fundamentals", status: "done", xp: 200, duration: "2h", desc: "Core marketing funnels, personas, and agency fundamentals." },
      { id: "m02", num: "02", title: "Website & Landing Page Marketing", status: "done", xp: 250, duration: "2.5h", desc: "High-converting landing pages, CTAs, and UX basics." },
      { id: "m03", num: "03", title: "Search Engine Optimization (SEO)", status: "done", xp: 300, duration: "3.5h", desc: "On-page SEO, technical audits, and keyword research." },
      { id: "m04", num: "04", title: "Content Marketing", status: "done", xp: 250, duration: "2.5h", desc: "Content strategy, blog outlines, and editorial calendars." },
      { id: "m05", num: "05", title: "Social Media Marketing", status: "done", xp: 250, duration: "3h", desc: "Platform strategy, reels planning, and engagement analysis." },
      { id: "m06", num: "06", title: "Google Ads & Paid Search", status: "current", xp: 350, duration: "3.5h", desc: "Search campaigns, ad groups, copywriting, and simulated bidding." },
      { id: "m07", num: "07", title: "Meta Ads & Social Media Advertising", status: "locked", xp: 350, duration: "3h", desc: "Audience targeting, creatives, and campaign objectives." },
      { id: "m08", num: "08", title: "Email Marketing and Lead Nurturing", status: "locked", xp: 250, duration: "2.5h", desc: "Segmentation, nurture sequences, and open/click analysis." },
      { id: "m09", num: "09", title: "Web Analytics and GA4", status: "boss", xp: 500, duration: "4h", desc: "BOSS: Traffic trends, conversions, CTR, CPC, CPA, and ROAS." }
    ]
  },
  {
    name: "PHASE 2 – UNDERSTAND & APPLY AI",
    modules: [
      { id: "m10", num: "10", title: "AI Tools Exploration & Fact-Check", status: "locked", xp: 300, duration: "2.5h", desc: "Compare AI tools, spot hallucinations, and verify marketing claims." },
      { id: "m11", num: "11", title: "Build a Marketing Prompt Library", status: "locked", xp: 300, duration: "2.5h", desc: "Design reusable prompts for SEO, ads, email, and social content." }
    ]
  },
  {
    name: "PHASE 3 – LEARN AI AGENTS FOR MARKETING",
    modules: [
      { id: "m12", num: "12", title: "Design Your First AI Agent on Paper", status: "locked", xp: 300, duration: "2h", desc: "Map triggers, inputs, tools, and outputs before automating." },
      { id: "m13", num: "13", title: "AI Agents for Digital Marketing", status: "locked", xp: 350, duration: "3h", desc: "Agent architectures tailored to real agency workflows." },
      { id: "m14", num: "14", title: "First Automated Marketing Workflow", status: "locked", xp: 400, duration: "3.5h", desc: "Build and validate your first end-to-end marketing automation." },
      { id: "m15", num: "15", title: "Weekly Marketing Report Agent", status: "locked", xp: 400, duration: "3h", desc: "Automate KPI summaries and weekly insights." },
      { id: "m16", num: "16", title: "AI-Assisted Lead Management System", status: "locked", xp: 450, duration: "3.5h", desc: "Lead capture, AI scoring, CRM routing, and human approval." },
      { id: "m17", num: "17", title: "Security & Risk Plan for AI Agent", status: "locked", xp: 350, duration: "2.5h", desc: "Guardrails, privacy, approvals, and risk mitigation." }
    ]
  },
  {
    name: "PHASE 4 – BUILD YOUR CAPSTONE",
    modules: [
      { id: "m18", num: "18", title: "Final Capstone – AI Marketing Agent", status: "boss", xp: 1000, duration: "10h", desc: "FINAL BOSS: Complete 15-deliverable AI-powered digital marketing agency capstone." }
    ]
  }
];
