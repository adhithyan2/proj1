/**
 * LASAK EDU – Complete 18-Module Curriculum (Source of Truth)
 * Extracted directly from "DIGITAL MARKETING WITH AGENT AI GUIDE (1).pdf" (Pages 1–100).
 */

const CURRICULUM = [
  {
    id: "m01", number: 1, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "Digital Marketing Fundamentals",
    goal: "Build your foundation: understand what marketing is, who your customers are, how they make buying decisions, and how to measure success.",
    topics: [
      "1.1 Introduction to Digital Marketing", "1.2 Traditional vs Digital Marketing", "1.3 Digital Marketing Ecosystem",
      "1.4 Marketing Funnel & Customer Journey", "1.5 Target Audience & Buyer Persona", "1.6 Market Research",
      "1.7 Competitor Analysis", "1.8 Brand Positioning", "1.9 Digital Marketing Strategy",
      "1.10 Objectives & KPIs", "1.11 B2B & B2C Marketing", "1.12 Digital Marketing Channels"
    ],
    aiAgentConnection: "Before any AI Agent can help, a human must define the audience, funnel, strategy, and KPIs that serve as inputs to the agent.",
    keyTakeaways: [
      "Digital marketing is measurable, targeted and usually more affordable than traditional marketing.",
      "Always start with the customer: persona, funnel stage and journey.",
      "A strategy connects goal, audience, positioning, channels, budget and KPIs.",
      "Choose channels based on where your specific audience spends time."
    ],
    studentTask: {
      title: "Build a Mini Marketing Strategy for Your Practice Brand",
      deliverable: "A 2-page document or 6-slide presentation titled 'Mini Digital Marketing Strategy – [Brand Name]'."
    }
  },
  {
    id: "m02", number: 2, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "Website & Landing Page Marketing",
    goal: "Learn how websites and landing pages turn visitors into leads and customers with clear structure, UX, CTAs, and speed.",
    topics: [
      "2.1 Website Fundamentals", "2.2 Domain & Hosting", "2.3 Website Structure",
      "2.4 Landing Page Fundamentals", "2.5 Conversion-Focused Design", "2.6 UX Basics",
      "2.7 Call-to-Action (CTA)", "2.8 Lead Generation Forms", "2.9 Conversion Rate Optimization (CRO)",
      "2.10 Mobile Optimization", "2.11 Website Performance"
    ],
    aiAgentConnection: "A website analysis workflow can inspect a URL, check speed, headline, CTA, and form, and prepare improvement recommendations for human approval.",
    keyTakeaways: [
      "A website is owned media; a landing page is focused on one goal.",
      "Clear headline, strong CTA, short form and trust signals increase conversions.",
      "Mobile-friendliness and speed are not optional.",
      "CRO gets more results from the same traffic."
    ],
    studentTask: {
      title: "Audit and Redesign a Landing Page",
      deliverable: "Audit sheet of the real page + wireframe and copy for your own landing page."
    }
  },
  {
    id: "m03", number: 3, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "Search Engine Optimization (SEO)",
    goal: "Make your website appear in Google search results organically, including new AI-powered search (AEO & GEO).",
    topics: [
      "3.1 Search Engine Fundamentals", "3.2 Crawling, Indexing & Ranking", "3.3 SERPs",
      "3.4 Search Intent", "3.5 Keyword Research", "3.6 Short-Tail & Long-Tail Keywords",
      "3.7 Search Volume & Keyword Difficulty", "3.8 Competitor Keyword Research", "3.9 On-Page SEO",
      "3.10 Technical SEO", "3.11 Off-Page SEO", "3.12 Google Search Console",
      "3.13 AI-Powered Search", "3.14 AEO (Answer Engine Optimization)", "3.15 GEO (Generative Engine Optimization)"
    ],
    aiAgentConnection: "SEO Agent workflow: Website/SEO data → analysis → keyword & competitor review → identify issues → recommendations → report for approval.",
    keyTakeaways: [
      "Google must crawl and index a page before it can rank.",
      "Match content to search intent; target long-tail keywords as a beginner.",
      "On-page, technical and off-page SEO all work together.",
      "AEO and GEO prepare your content for answer boxes and AI search tools."
    ],
    studentTask: {
      title: "Keyword Research and On-Page SEO Plan",
      deliverable: "A keyword research sheet (Google Sheets) + a one-page on-page SEO plan."
    }
  },
  {
    id: "m04", number: 4, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "Content Marketing",
    goal: "Attract and help people with useful content that builds trust, improves SEO, and generates leads.",
    topics: [
      "4.1 Content Strategy", "4.2 Content Funnel", "4.3 Content Planning", "4.4 Blog Marketing",
      "4.5 Video Marketing", "4.6 Infographics", "4.7 E-books & Lead Magnets", "4.8 Case Studies",
      "4.9 Storytelling", "4.10 Content Distribution", "4.11 Content Repurposing", "4.12 Content Performance Analysis"
    ],
    aiAgentConnection: "Content Agent workflow: topic → research → content ideas → planning → draft assistance → repurposing → quality review by a human editor.",
    keyTakeaways: [
      "Plan content around customer questions and funnel stages.",
      "Lead magnets turn readers into leads; case studies turn leads into customers.",
      "Distribute and repurpose every important piece of content.",
      "Measure performance and do more of what works."
    ],
    studentTask: {
      title: "Create a 1-Month Content Plan and One Lead Magnet",
      deliverable: "Content calendar sheet + blog post + lead magnet PDF + repurposing plan."
    }
  },
  {
    id: "m05", number: 5, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "Social Media Marketing",
    goal: "Plan a strategy, create content for each major platform, and measure what works.",
    topics: [
      "5.1 Social Media Strategy", "5.2 Audience Research", "5.3 Content Pillars", "5.4 Social Media Calendar",
      "5.5 Facebook", "5.6 Instagram", "5.7 LinkedIn", "5.8 YouTube", "5.9 X (formerly Twitter)",
      "5.10 Hashtag Strategy", "5.11 Reels & Short-Form Content", "5.12 Influencer Marketing",
      "5.13 Community Management", "5.14 Social Media Analytics"
    ],
    aiAgentConnection: "Social Media Agent workflow: audience/brand info → research → ideas → calendar → content assistance → performance analysis (human approval before posting).",
    keyTakeaways: [
      "Pick platforms where your audience is active; do not try to be everywhere.",
      "Use content pillars and a calendar for consistency.",
      "Short-form video and community replies drive growth and trust.",
      "Review analytics monthly and double down on what performs."
    ],
    studentTask: {
      title: "Social Media Launch Plan for Your Practice Brand",
      deliverable: "Social media plan document + 2-week calendar + reel script."
    }
  },
  {
    id: "m06", number: 6, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "Google Ads & Paid Search",
    goal: "Organise Google Ads accounts, build search campaigns, set budgets and bids, track conversions, and optimize results.",
    topics: [
      "6.1 Google Ads Fundamentals", "6.2 Account Structure", "6.3 Search Campaigns",
      "6.4 Keyword Research for Ads", "6.5 Ad Groups", "6.6 Responsive Search Ads (RSA)",
      "6.7 Assets (Ad Extensions)", "6.8 Bidding Strategies", "6.9 Budget Planning",
      "6.10 Conversion Tracking", "6.11 Remarketing", "6.12 Campaign Optimization",
      "6.13 Search, Display, Video, Shopping & App Campaigns"
    ],
    aiAgentConnection: "Ads analysis workflow: campaign data → KPI analysis → identify issues → suggest negative keywords & budget shifts for manager approval.",
    keyTakeaways: [
      "Google Ads captures people with active buying intent.",
      "Tightly themed ad groups, good ads and relevant landing pages lower costs.",
      "Negative keywords and conversion tracking prevent wasted money.",
      "Optimise weekly using search terms and conversion data."
    ],
    studentTask: {
      title: "Plan a Google Search Campaign",
      deliverable: "Google Ads campaign plan in Google Sheets with a budget and results estimate."
    }
  },
  {
    id: "m07", number: 7, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "Meta Ads & Social Media Advertising",
    goal: "Master campaign structure, audience targeting, creatives, A/B testing, and optimization in Meta Ads Manager.",
    topics: [
      "7.1 Meta Ads Manager", "7.2 Campaign Structure", "7.3 Campaign Objectives",
      "7.4 Facebook Advertising", "7.5 Instagram Advertising", "7.6 Audience Targeting",
      "7.7 Custom Audiences", "7.8 Lookalike Audiences", "7.9 Retargeting",
      "7.10 Creative Strategy", "7.11 Budget Management", "7.12 A/B Testing",
      "7.13 Campaign Optimization", "7.14 Performance Analysis"
    ],
    aiAgentConnection: "AI flags rising frequency and falling CTR, suggests new creative angles, and drafts optimization summaries for human approval.",
    keyTakeaways: [
      "Structure: Campaign (objective) → Ad Set (audience, budget) → Ad (creative).",
      "Choose the objective that matches your real business goal.",
      "Warm audiences (custom, retargeting) usually convert better than cold ones.",
      "Creative quality and one-variable A/B testing drive success."
    ],
    studentTask: {
      title: "Design a Meta Ads Lead Campaign",
      deliverable: "Meta Ads campaign plan document with ad creatives and testing plan."
    }
  },
  {
    id: "m08", number: 8, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "Email, WhatsApp & Lead Marketing",
    goal: "Collect leads ethically, organise them, communicate personally, and nurture them through email and WhatsApp.",
    topics: [
      "8.1 Email Marketing Fundamentals", "8.2 Lead Magnets", "8.3 Email Lists", "8.4 Segmentation",
      "8.5 Personalization", "8.6 Campaign Creation", "8.7 Drip Campaigns", "8.8 Email Automation",
      "8.9 WhatsApp Business", "8.10 Customer Communication", "8.11 Lead Nurturing",
      "8.12 Broadcast Marketing", "8.13 Automated Responses"
    ],
    aiAgentConnection: "Lead Agent workflow: new lead → classification → scoring → personalization → follow-up draft → CRM update.",
    keyTakeaways: [
      "Build lists with permission; never buy data.",
      "Segmentation and personalisation make messages relevant.",
      "Drip campaigns and automation nurture leads 24/7.",
      "Use WhatsApp respectfully with opt-in and limited broadcasts."
    ],
    studentTask: {
      title: "Build a Lead Nurturing Journey",
      deliverable: "Lead nurturing journey document with the drip plan, 2 full emails and WhatsApp message templates."
    }
  },
  {
    id: "m09", number: 9, phase: 1, phaseTitle: "PHASE 1 – MASTER DIGITAL MARKETING",
    title: "GA4 & Marketing Analytics",
    goal: "Understand how GA4 is organised, read key metrics and reports, use UTMs, and calculate ROI & ROAS.",
    topics: [
      "9.1 GA4 Overview", "9.2 Accounts & Properties", "9.3 Data Streams", "9.4 Events",
      "9.5 Conversions (Key Events)", "9.6 Users & Sessions", "9.7 Engagement", "9.8 Acquisition",
      "9.9 Traffic Sources & UTM Parameters", "9.10 Acquisition & Engagement Reports",
      "9.11 Conversion Analysis", "9.12 Landing Page Analysis", "9.13 Campaign Analysis",
      "9.14 ROI & ROAS", "9.15 Google Search Console (with GA4)"
    ],
    aiAgentConnection: "Analytics Agent workflow: GA4 data → retrieve/analyze → KPI review → detect changes → insights → weekly report.",
    keyTakeaways: [
      "GA4 is event-based; mark your important events as key events.",
      "Use UTM links so every campaign is measurable.",
      "Funnel and landing page analysis show exactly where users drop off.",
      "ROAS measures ad efficiency; ROI measures real profit."
    ],
    studentTask: {
      title: "Analyse Real Data in the GA4 Demo Account",
      deliverable: "A one-page analytics report with 5 insights, 3 recommendations, your UTM links and ROI/ROAS calculations."
    }
  },
  {
    id: "m10", number: 10, phase: 2, phaseTitle: "PHASE 2 – UNDERSTAND & APPLY AI",
    title: "AI Fundamentals for Marketers",
    goal: "Understand AI, Machine Learning, Generative AI, and LLMs in plain marketing language—including strengths and limits.",
    topics: [
      "10.1 Artificial Intelligence (AI)", "10.2 Machine Learning Basics", "10.3 Generative AI",
      "10.4 Large Language Models (LLMs)", "10.5 AI Models", "10.6 Multimodal AI",
      "10.7 AI in Digital Marketing", "10.8 Benefits & Limitations", "10.9 Responsible AI"
    ],
    aiAgentConnection: "AI Agents are built on top of LLMs; knowing what LLMs do well and where they fail (hallucination, missing context) helps you design safe agents.",
    keyTakeaways: [
      "AI → Machine Learning → Generative AI → LLMs: each is a more specific layer.",
      "Generative AI speeds up drafting, research and analysis.",
      "AI can be confidently wrong, so always review and fact-check.",
      "Protect customer data and use AI responsibly."
    ],
    studentTask: {
      title: "AI Tools Exploration and Fact-Check Challenge",
      deliverable: "AI tools comparison sheet + fact-check results + 5 responsible AI rules."
    }
  },
  {
    id: "m11", number: 11, phase: 2, phaseTitle: "PHASE 2 – UNDERSTAND & APPLY AI",
    title: "Prompt Engineering for Marketing",
    goal: "Write clear, structured, reusable prompts for SEO, content, social media, ads, email, and analytics.",
    topics: [
      "11.1 Prompt Structure", "11.2 Role-Based Prompting", "11.3 Context & Instructions",
      "11.4 Constraints", "11.5 Few-Shot Prompting", "11.6 Prompt Templates",
      "11.7 Structured Outputs", "11.8 Prompt Optimization",
      "11.9 Marketing Prompts: SEO, Content, Social, Ads, Email & Analytics"
    ],
    aiAgentConnection: "The system instructions of an AI Agent are a detailed prompt template: role, task, rules, format, and examples.",
    keyTakeaways: [
      "Use the formula: Role + Task + Context + Format + Constraints.",
      "Examples (few-shot) help AI match your brand style.",
      "Ask for structured outputs to use in sheets and automations.",
      "Iterate, test and save your best prompts as templates."
    ],
    studentTask: {
      title: "Build a Marketing Prompt Library",
      deliverable: "A 'Prompt Library' document with 6 tested templates, before/after examples and sample outputs."
    }
  },
  {
    id: "m12", number: 12, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING",
    title: "AI Agent Fundamentals",
    goal: "Move beyond chatbots and understand the building blocks of goal-driven AI Agents.",
    topics: [
      "12.1 What is an AI Agent?", "12.2 AI Assistant vs AI Agent", "12.3 Agent Components",
      "12.4 LLM (The Brain)", "12.5 Instructions", "12.6 Memory", "12.7 Knowledge",
      "12.8 Tools", "12.9 APIs", "12.10 Tool Calling", "12.11 Actions", "12.12 Triggers",
      "12.13 Workflows", "12.14 Human Approval (Human-in-the-Loop)", "12.15 Monitoring"
    ],
    aiAgentConnection: "Typical flow: Goal → Agent (LLM + instructions) → data/tools → action → result checking/approval.",
    keyTakeaways: [
      "An assistant answers; an agent works through steps using tools toward a goal.",
      "Components: LLM, instructions, memory, knowledge, tools, triggers, actions, approval, monitoring.",
      "APIs and tool calling let agents connect to real business systems.",
      "High-risk actions always need human approval and monitoring."
    ],
    studentTask: {
      title: "Design Your First AI Agent on Paper",
      deliverable: "An 'AI Agent Design Card' (1–2 pages) with a workflow flowchart."
    }
  },
  {
    id: "m13", number: 13, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING",
    title: "AI Agents for Digital Marketing",
    goal: "Apply AI Agent concepts to SEO, content, social media, advertising, analytics, and lead generation.",
    topics: [
      "13.1 SEO Agents", "13.2 Content Agents", "13.3 Social Media Agents",
      "13.4 Advertising Agents", "13.5 Analytics Agents", "13.6 Lead Generation Agents",
      "13.7 Research and Analysis Workflows", "13.8 Recommendations and Reporting"
    ],
    aiAgentConnection: "The same core building blocks are applied to specialised marketing jobs ending in clear, prioritised recommendations.",
    keyTakeaways: [
      "Each marketing function can have a focused agent with a clear job.",
      "Agents are best at repetitive research, analysis, drafting and reporting.",
      "Humans keep control of strategy, budget, publishing and customer promises.",
      "A useful agent ends with clear, prioritised recommendations."
    ],
    studentTask: {
      title: "Run a Manual 'Agent Simulation' for Two Marketing Jobs",
      deliverable: "Two agent workflow documents, prompts used and final recommendation reports."
    }
  },
  {
    id: "m14", number: 14, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING",
    title: "AI Agent Workflow Automation",
    goal: "Connect triggers, conditions, actions, webhooks, APIs, Sheets, Gmail, GA4, and CRM using no-code/low-code tools.",
    topics: [
      "14.1 Triggers", "14.2 Conditions", "14.3 Actions", "14.4 APIs in Automation",
      "14.5 Webhooks", "14.6 Scheduled Workflows", "14.7 Email Integration",
      "14.8 Google Sheets Integration", "14.9 GA4 Integration", "14.10 CRM Integration",
      "14.11 Approval Workflows", "14.12 Error Handling"
    ],
    aiAgentConnection: "Turns an AI Agent task into a defined workflow with approvals and error handling.",
    keyTakeaways: [
      "Every workflow = Trigger → Conditions → Actions.",
      "APIs, webhooks and connectors link your marketing tools together.",
      "Google Sheets is a simple database and approval board for beginners.",
      "Always build approval steps and error handling into important workflows."
    ],
    studentTask: {
      title: "Build Your First Automated Marketing Workflow",
      deliverable: "Screenshots or a screen recording of the working workflow, plus a flowchart and test results."
    }
  },
  {
    id: "m15", number: 15, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING",
    title: "AI Agent for Marketing Analytics & Reporting",
    goal: "Build a workflow where an AI Agent retrieves data, analyses KPIs, flags changes, and drafts weekly reports.",
    topics: [
      "15.1 Data Retrieval", "15.2 KPI Analysis", "15.3 Traffic Analysis",
      "15.4 Conversion Analysis", "15.5 Performance Changes", "15.6 Insight Generation",
      "15.7 Report Generation", "15.8 Automated Reporting"
    ],
    aiAgentConnection: "GA4/marketing data → AI Agent → analysis → important findings → recommendations → report.",
    keyTakeaways: [
      "Accurate data retrieval is the foundation of good reporting.",
      "Focus on business KPIs and meaningful changes, using thresholds.",
      "Insight = observation + reason + impact + action.",
      "Automate the routine; keep a quick human review before sending."
    ],
    studentTask: {
      title: "Build a Weekly Marketing Report Agent",
      deliverable: "Data sheet, agent instructions, AI-generated report with your corrections, and a workflow diagram."
    }
  },
  {
    id: "m16", number: 16, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING",
    title: "AI Agent for CRM & Lead Management",
    goal: "Use AI Agents to collect, qualify (BANT), score, segment, follow up, and hand off leads to sales.",
    topics: [
      "16.1 Lead Collection", "16.2 Lead Qualification", "16.3 Lead Scoring",
      "16.4 Customer Segmentation", "16.5 AI Lead Analysis", "16.6 Personalized Follow-Ups",
      "16.7 CRM Updates", "16.8 Sales Handoff", "16.9 Customer Journey Automation"
    ],
    aiAgentConnection: "Lead → AI-assisted qualification/scoring → segmentation → follow-up → CRM update → sales handoff.",
    keyTakeaways: [
      "Collect all leads in one place with their source.",
      "Qualify with BANT and prioritise with lead scoring.",
      "Fast, personalised follow-up greatly improves conversions.",
      "Hand off to sales with full context; automate the whole customer journey."
    ],
    studentTask: {
      title: "Design an AI-Assisted Lead Management System",
      deliverable: "Lead management sheet or CRM screenshots, scoring model, follow-up messages and customer journey map."
    }
  },
  {
    id: "m17", number: 17, phase: 3, phaseTitle: "PHASE 3 – LEARN AI AGENTS FOR MARKETING",
    title: "AI Agent Security & Responsible Automation",
    goal: "Apply privacy, API security, least-privilege permissions, hallucination/prompt-injection defenses, logging, and cost controls.",
    topics: [
      "17.1 Data Privacy", "17.2 API Security", "17.3 Authentication", "17.4 Permissions",
      "17.5 Hallucinations", "17.6 Prompt Injection", "17.7 Tool Misuse", "17.8 Human Approval",
      "17.9 Monitoring", "17.10 Logging", "17.11 Cost Control", "17.12 Action Controls"
    ],
    aiAgentConnection: "Responsible automation uses approvals, permissions, monitoring, and emergency stops rather than unrestricted autonomy.",
    keyTakeaways: [
      "Protect personal data and follow privacy laws.",
      "Secure API keys, use 2FA and give least-privilege permissions.",
      "Guard against hallucinations, prompt injection and tool misuse.",
      "Use risk-based approvals, monitoring, logs, cost limits and a stop switch."
    ],
    studentTask: {
      title: "Create a Security & Risk Plan for Your AI Agent",
      deliverable: "An 'AI Agent Security & Responsible Automation Plan' (2–3 pages) with a risk and permissions table."
    }
  },
  {
    id: "m18", number: 18, phase: 4, phaseTitle: "PHASE 4 – BUILD YOUR CAPSTONE",
    title: "Final Capstone: AI-Powered Digital Marketing Agent",
    goal: "Combine your Digital Marketing knowledge and AI Agent skills into one portfolio-ready project for your practice brand.",
    topics: [
      "18.1 Digital Marketing Strategy", "18.2 SEO Audit", "18.3 Social Media Strategy",
      "18.4 Paid Advertising Campaign", "18.5 GA4 Analytics Report", "18.6 AI Agent Workflow",
      "18.7 Marketing Automation", "18.8 Final Presentation", "18.9 Professional Portfolio"
    ],
    aiAgentConnection: "End-to-end: marketing data/research → analysis → recommendations → report → human approval → selected action/automation.",
    keyTakeaways: [
      "The capstone connects strategy, channels, analytics and AI Agents into one project.",
      "Every deliverable should link back to business goals and KPIs.",
      "A working, secure AI workflow with human approval is your key differentiator.",
      "Present business value and package your work as a professional case study."
    ],
    studentTask: {
      title: "Final Capstone Project Submission",
      deliverable: "Complete capstone folder (documents, sheets, workflow screenshots, demo video), final presentation deck and published portfolio case study."
    }
  }
];

module.exports = { CURRICULUM };
