// API-shaped demo fixtures for LASAK EDU Phase 1. Components must never import
// this file directly — go through services/lasakApi.js so the Phase 3/4 swap to
// real endpoints is mechanical. Everything here is simulated demo data.

const topicsFor = (code, titles, state) =>
  titles.map((title, i) => ({
    id: `m${code}-t${i + 1}`,
    title,
    state: state === 'completed' ? 'completed' : state === 'current' && i === 0 ? 'current' : 'locked',
    objectives: [
      `Explain the core ideas behind ${title.toLowerCase()} in plain language`,
      `Apply ${title.toLowerCase()} to a realistic marketing scenario`,
      'Check your understanding with a short practice activity',
    ],
    estMinutes: 20 + i * 10,
    xpReward: 60 + i * 20,
  }));

// Boss modules carry isBoss: true. State 'boss' means the boss module is
// unlocked/current (selectable); a locked boss module is state 'locked'
// with isBoss: true — matching the backend map contract.
const mod = (code, title, subtitle, state, stars, xpReward, topicTitles, isBoss = false) => ({
  id: `module-${code}`, code, title, subtitle, state, stars, xpReward, isBoss,
  topics: topicsFor(code, topicTitles, state),
});

export const demoData = {
  simulated: true,
  student: { id: 'demo-student-1', name: 'Demo Student', email: null, avatarUrl: null, level: 7, xp: 2450, xpToNextLevel: 550, streakDays: 6, role: 'student' },
  courseProgress: { percent: 28, completedModules: 5, totalModules: 18, currentModuleId: 'module-06' },
  skills: [
    { key: 'seo', label: 'SEO', score: 72, evidenceCount: 4, source: 'demo' },
    { key: 'content', label: 'Content', score: 68, evidenceCount: 3, source: 'demo' },
    { key: 'social', label: 'Social Media', score: 81, evidenceCount: 5, source: 'demo' },
    { key: 'google_ads', label: 'Google Ads', score: 44, evidenceCount: 1, source: 'demo' },
    { key: 'meta_ads', label: 'Meta Ads', score: 30, evidenceCount: 0, source: 'demo' },
    { key: 'analytics', label: 'Analytics', score: 38, evidenceCount: 1, source: 'demo' },
    { key: 'ai_agents', label: 'AI Agents', score: 18, evidenceCount: 0, source: 'demo' },
  ],
  continueLearning: { moduleId: 'module-06', moduleCode: '06', topicId: 'm06-t1', title: 'Google Ads & Paid Search', subtitle: 'Search Intent Arena', state: 'current' },
  recentActivity: [
    { id: 'a1', label: 'Completed Social Media Marketing', xp: 180, when: 'Yesterday' },
    { id: 'a2', label: 'Earned the Content Creator badge', xp: 100, when: '2 days ago' },
    { id: 'a3', label: 'Finished Content Marketing topic 3', xp: 80, when: '3 days ago' },
    { id: 'a4', label: '6-day learning streak reached', xp: 50, when: 'Today' },
  ],
  deadlines: [
    { id: 'd1', label: 'Google Ads practice challenge', dueLabel: 'Due in 3 days' },
    { id: 'd2', label: 'Weekly marketing reflection', dueLabel: 'Due in 5 days' },
  ],
  weakSkills: [
    { key: 'analytics', label: 'Analytics', score: 38, tip: 'Revisit measurement basics before GA4.' },
    { key: 'google_ads', label: 'Google Ads', score: 44, tip: 'You are here — keywords and match types come first.' },
  ],
  badges: [
    { id: 'b1', label: 'First Steps', icon: 'bi-flag', earned: true },
    { id: 'b2', label: 'SEO Explorer', icon: 'bi-search', earned: true },
    { id: 'b3', label: 'Content Creator', icon: 'bi-pencil-square', earned: true },
    { id: 'b4', label: 'Social Star', icon: 'bi-megaphone', earned: true },
    { id: 'b5', label: 'Ads Strategist', icon: 'bi-bullseye', earned: false },
    { id: 'b6', label: 'Agent Builder', icon: 'bi-robot', earned: false },
  ],
  weeklyXp: [
    { day: 'Mon', xp: 120 }, { day: 'Tue', xp: 80 }, { day: 'Wed', xp: 160 },
    { day: 'Thu', xp: 0 }, { day: 'Fri', xp: 200 }, { day: 'Sat', xp: 140 }, { day: 'Sun', xp: 90 },
  ],
  phases: [
    {
      id: 'phase-1', order: 1, title: 'Master Digital Marketing',
      modules: [
        mod('01', 'Digital Marketing Fundamentals', 'Marketing Basecamp', 'completed', 3, 200, ['What Digital Marketing Is', 'Channels and Funnels', 'Setting Marketing Goals']),
        mod('02', 'Website & Landing Page Marketing', 'Conversion Workshop', 'completed', 3, 220, ['Landing Page Anatomy', 'Calls to Action', 'Trust and Social Proof']),
        mod('03', 'Search Engine Optimization (SEO)', 'Search Visibility Quest', 'completed', 2, 260, ['How Search Engines Work', 'Keywords and Intent', 'On-Page SEO Basics']),
        mod('04', 'Content Marketing', 'Story Forge', 'completed', 3, 240, ['Content Strategy', 'Planning a Content Calendar', 'Writing That Converts']),
        mod('05', 'Social Media Marketing', 'Social Signal Summit', 'completed', 2, 240, ['Choosing Platforms', 'Content Pillars', 'Engagement and Community']),
        mod('06', 'Google Ads & Paid Search', 'Search Intent Arena', 'current', 0, 300, ['How Google Ads Works', 'Keywords and Match Types', 'Writing Search Ads', 'Budgets and Bidding']),
        mod('07', 'Meta Ads & Social Media Advertising', 'Audience Targeting Lab', 'locked', 0, 300, ['Meta Ads Manager Tour', 'Audiences and Targeting', 'Creative That Stops the Scroll']),
        mod('08', 'Email Marketing and Lead Nurturing', 'Inbox Journey', 'locked', 0, 260, ['Building a List Ethically', 'Welcome Sequences', 'Nurture Campaigns']),
        mod('09', 'Web Analytics and GA4', 'Data Observatory — Boss Challenge', 'locked', 0, 400, ['Measurement Foundations', 'GA4 Reports Tour', 'Reading Funnels and Conversions'], true),
      ],
    },
    {
      id: 'phase-2', order: 2, title: 'Understand & Apply AI',
      modules: [
        mod('10', 'AI Tools Exploration and Fact-Check Challenge', 'Tool Scout Expedition', 'locked', 0, 280, ['Surveying AI Marketing Tools', 'Verifying AI Output', 'Fact-Check Challenge']),
        mod('11', 'Build a Marketing Prompt Library', 'Prompt Vault', 'locked', 0, 280, ['Prompt Patterns for Marketers', 'Reusable Templates', 'Testing and Refining Prompts']),
      ],
    },
    {
      id: 'phase-3', order: 3, title: 'Learn AI Agents for Marketing',
      modules: [
        mod('12', 'Design Your First AI Agent on Paper', 'Blueprint Studio', 'locked', 0, 300, ['What an Agent Is', 'Mapping Inputs and Outputs', 'Human-in-the-Loop Design']),
        mod('13', 'AI Agents for Digital Marketing', 'Agent Operations Deck', 'locked', 0, 320, ['Agent Use Cases in Marketing', 'Tools and Memory', 'Guardrails and Approvals']),
        mod('14', 'Build Your First Automated Marketing Workflow', 'Workflow Engine Room', 'locked', 0, 340, ['Trigger to Action Thinking', 'Connecting Steps Safely', 'Testing a Workflow']),
        mod('15', 'Build a Weekly Marketing Report Agent', 'Report Automation Lab', 'locked', 0, 340, ['Defining the Weekly Report', 'Gathering Channel Data', 'Reviewing Agent Drafts']),
        mod('16', 'Design an AI-Assisted Lead Management System', 'Lead Pipeline Control', 'locked', 0, 340, ['Lead Stages and Scoring', 'Routing and Follow-Up', 'Privacy and Consent']),
        mod('17', 'Create a Security & Risk Plan for Your AI Agent', 'Shield and Risk Review', 'locked', 0, 320, ['Threats and Failure Modes', 'Permissions and Secrets', 'Your Risk Plan']),
      ],
    },
    {
      id: 'phase-4', order: 4, title: 'Build Your Capstone',
      modules: [
        mod('18', 'Final Capstone – AI-Powered Digital Marketing Agent', 'Capstone Arena — Final Boss', 'locked', 0, 600, ['Capstone Brief and Plan', 'Build Your Marketing Agent', 'Demo and Reflection'], true),
      ],
    },
  ],
};
