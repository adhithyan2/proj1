// Increment 4 demo fixtures. Everything here is simulated demo data and is
// only shown (labelled) when the live API is unreachable / unauthenticated.
// Components must go through services/lasakApi.js, never import this directly.

export const demoTutor = {
  status: {
    available: false,
    aiConfigured: false,
    message: 'Live AI tutor is not reachable, so demo-lesson replies are shown instead. They are not AI.',
    quota: { limit: 20, used: 0, remaining: 20 },
    suggestedPrompts: [
      'Explain this topic in simple words',
      'Give me a practice example for a small business',
      'What mistakes should I avoid here?',
      'Quiz me with one question on this topic',
    ],
  },
  conversations: [
    { id: 'demo-conversation-1', title: 'Demo conversation — Google Ads basics', moduleId: 'module-06', topicId: 'm06-t1', updatedAt: 'Demo' },
  ],
  messages: [
    {
      id: 'demo-msg-1', role: 'assistant', source: 'demo_lesson',
      content: 'Simulated demo lesson (not AI): search ads appear when someone searches with intent. Start from the searcher\'s goal, match your keyword and ad copy to that intent, and send the click to a page that continues the same promise.',
    },
  ],
};

const node = (id, type, label, x, y, config = {}) => ({ id, type, label, config, x, y });
const edge = (id, source, target) => ({ id, source, target });

export const demoWorkflowExamples = [
  {
    id: 'example-lead-management',
    name: 'Lead management (example)',
    title: 'Lead management (example)',
    description: 'Capture a lead, score it with AI, route hot leads for human approval, then send a follow-up. Simulated only — nothing is sent.',
    isExample: true,
    graph: {
      nodes: [
        node('n1', 'trigger', 'New lead submitted', 24, 24),
        node('n2', 'input', 'Collect lead details', 24, 150),
        node('n3', 'ai', 'Score lead with AI', 280, 86),
        node('n4', 'conditional', 'Score >= 70?', 520, 86),
        node('n5', 'approval', 'Human approval before outreach', 520, 230),
        node('n6', 'action', 'Send follow-up email (external)', 780, 230, { external: true }),
        node('n7', 'output', 'Log outcome to CRM sheet', 780, 86),
      ],
      edges: [
        edge('e1', 'n1', 'n2'), edge('e2', 'n2', 'n3'), edge('e3', 'n3', 'n4'),
        edge('e4', 'n4', 'n5'), edge('e5', 'n5', 'n6'), edge('e6', 'n4', 'n7'),
      ],
    },
  },
  {
    id: 'example-weekly-report',
    name: 'Weekly marketing report (example)',
    title: 'Weekly marketing report (example)',
    description: 'Every Monday gather channel numbers, draft a summary with AI, get approval, then share the report. Simulated only.',
    isExample: true,
    graph: {
      nodes: [
        node('n1', 'trigger', 'Every Monday 9am', 24, 24),
        node('n2', 'input', 'Gather channel metrics', 24, 150),
        node('n3', 'ai', 'Draft weekly summary with AI', 300, 86),
        node('n4', 'approval', 'Reviewer approval', 560, 86),
        node('n5', 'action', 'Post report to team channel (external)', 560, 230, { external: true }),
        node('n6', 'output', 'Save report copy', 820, 150),
      ],
      edges: [
        edge('e1', 'n1', 'n2'), edge('e2', 'n2', 'n3'), edge('e3', 'n3', 'n4'),
        edge('e4', 'n4', 'n5'), edge('e5', 'n5', 'n6'),
      ],
    },
  },
];

export const demoWorkflows = [
  {
    id: 'demo-workflow-1',
    name: 'My demo workflow',
    title: 'My demo workflow',
    description: 'Simulated demo workflow. Sign in with live data to save and run your own workflows.',
    status: 'draft',
    graph: {
      nodes: [
        node('n1', 'trigger', 'New enquiry arrives', 24, 24),
        node('n2', 'ai', 'Draft a reply with AI', 280, 24),
        node('n3', 'approval', 'Approve before sending', 520, 24),
        node('n4', 'output', 'Save draft', 760, 24),
      ],
      edges: [edge('e1', 'n1', 'n2'), edge('e2', 'n2', 'n3'), edge('e3', 'n3', 'n4')],
    },
  },
];

export const demoPrompts = [
  {
    id: 'demo-prompt-seed-1', title: 'Ad copy angles for a local business', category: 'Ads',
    body: 'Write 5 Google Ads headlines for {{business}} in {{city}}. Each headline must mention {{offer}} and stay under 30 characters.',
    tags: ['google-ads', 'copywriting'], variables: ['business', 'city', 'offer'],
    shared: true, is_seed: true, isOwn: false,
  },
  {
    id: 'demo-prompt-seed-2', title: 'Weekly report summary', category: 'Reporting',
    body: 'Summarise this week\'s marketing results for {{business}}: {{metrics}}. Highlight wins, problems, and one next action.',
    tags: ['reporting', 'weekly'], variables: ['business', 'metrics'],
    shared: true, is_seed: true, isOwn: false,
  },
  {
    id: 'demo-prompt-own-1', title: 'My caption starter (demo)', category: 'Social',
    body: 'Draft a friendly Instagram caption for {{product}} aimed at {{audience}}, with one clear call to action.',
    tags: ['social', 'captions'], variables: ['product', 'audience'],
    shared: false, is_seed: false, isOwn: true,
  },
];

export const demoAdmin = {
  overview: {
    kpis: [
      { key: 'students', label: 'Students', value: 128 },
      { key: 'staff', label: 'Staff', value: 9 },
      { key: 'modules', label: 'Modules', value: 18 },
      { key: 'pendingReviews', label: 'Pending reviews', value: 14 },
    ],
    note: 'Simulated demo overview — sign in as an admin for live numbers.',
  },
  students: [
    { id: 'demo-student-1', name: 'Demo Student', email: 'demo.student@example.com', level: 7, xp: 2450, progressPercent: 28, status: 'active' },
    { id: 'demo-student-2', name: 'Demo Learner Two', email: 'demo.two@example.com', level: 3, xp: 640, progressPercent: 12, status: 'active' },
  ],
  staff: [
    { id: 'demo-staff-1', name: 'Demo Staff', email: 'demo.staff@example.com', role: 'staff', assignedStudents: 24 },
  ],
  curriculum: [
    {
      id: 'module-06', code: '06', title: 'Google Ads & Paid Search', xp: 300, xpReward: 300,
      passingScore: 70, status: 'published',
      topics: [
        { id: 'm06-t1', title: 'How Google Ads Works', xp: 60, xpReward: 60, passingScore: 60, status: 'published' },
        { id: 'm06-t2', title: 'Keywords and Match Types', xp: 80, xpReward: 80, passingScore: 60, status: 'published' },
      ],
    },
  ],
  badges: [
    { id: 'b1', title: 'First Steps', label: 'First Steps', description: 'Complete your first topic.', icon: 'bi-flag', xp: 25, status: 'active', active: true },
    { id: 'b2', title: 'Ads Strategist', label: 'Ads Strategist', description: 'Pass the Google Ads boss.', icon: 'bi-bullseye', xp: 100, status: 'active', active: true },
  ],
  settings: {
    siteName: 'LASAK EDU',
    tutorDailyQuota: 20,
    tutorEnabled: true,
    allowSharedPrompts: true,
  },
  reports: {
    kpis: [
      { key: 'activeStudents', label: 'Active students (7d)', value: 86 },
      { key: 'completions', label: 'Topic completions (7d)', value: 412 },
      { key: 'avgScore', label: 'Average score', value: '71%' },
    ],
    note: 'Simulated demo report.',
  },
  auditLog: [
    { id: 'demo-audit-1', action: 'demo.preview', actor: 'Demo Admin', detail: 'Simulated audit entry', createdAt: 'Demo' },
  ],
};
