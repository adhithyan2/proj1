// Increment 8 demo fixtures: trainer verification queue/progress/assignments
// and a sample lesson video. Only shown (labelled "Simulated demo data")
// when no auth token is present, matching the adminRead pattern in
// lasakApi.js. Trainer mutations are never faked against these fixtures —
// the Trainer page disables them with an explanation in demo mode.
export const demoTrainerProgress = {
  modules: [
    {
      id: 'demo-module-6', moduleId: 'demo-module-6', code: 'M06',
      title: 'Demo module: Google Ads & Paid Search',
      total: 42, verified: 18, published: 9, draft: 15, remaining: 15,
      percentVerified: 64,
    },
    {
      id: 'demo-module-4', moduleId: 'demo-module-4', code: 'M04',
      title: 'Demo module: Web Analytics and GA4',
      total: 31, verified: 6, published: 2, draft: 23, remaining: 23,
      percentVerified: 26,
    },
    {
      id: 'demo-module-3', moduleId: 'demo-module-3', code: 'M03',
      title: 'Demo module: Social Media Marketing',
      total: 28, verified: 20, published: 8, draft: 0, remaining: 0,
      percentVerified: 100,
    },
  ],
};

export const demoTrainerQueue = {
  total: 4,
  items: [
    {
      id: 'demo-lesson-601', type: 'lesson', status: 'draft',
      title: 'Demo lesson: Keywords and match types',
      moduleId: 'demo-module-6', moduleCode: 'M06',
      moduleTitle: 'Demo module: Google Ads & Paid Search',
      topicTitle: 'Keywords and match types',
      assignedTo: 'Demo Trainer', assignedToMe: true,
      updatedAt: '2026-12-20T10:00:00Z',
      draft: {
        title: 'Demo lesson: Keywords and match types',
        body: 'Draft (simulated): match types control how closely a search must match your keyword. Broad, phrase and exact match trade reach against control.',
        videoUrl: '',
      },
      published: {
        title: 'Keywords and match types (older published version)',
        body: 'Published (simulated): an earlier, shorter explanation of match types.',
        videoUrl: '',
      },
      versions: [
        { id: 'demo-v2', version: 2, action: 'edit', actor: 'Demo Trainer', note: 'Expanded the match-type trade-offs (simulated).', createdAt: '2026-12-20T10:00:00Z' },
        { id: 'demo-v1', version: 1, action: 'publish', actor: 'Demo Admin', note: 'First published version (simulated).', createdAt: '2026-12-10T10:00:00Z' },
      ],
    },
    {
      id: 'demo-question-602', type: 'question', status: 'draft',
      title: 'Demo question: which match type is tightest?',
      moduleId: 'demo-module-6', moduleCode: 'M06',
      moduleTitle: 'Demo module: Google Ads & Paid Search',
      topicTitle: 'Keywords and match types',
      assignedTo: 'Demo Trainer', assignedToMe: true,
      updatedAt: '2026-12-21T09:30:00Z',
      draft: {
        title: 'Demo question: which match type is tightest?',
        prompt: 'Which keyword match type gives the tightest control over which searches trigger your ad?',
        explanation: 'Exact match is the tightest; broad match reaches the widest set of related searches.',
      },
      published: null,
      versions: [
        { id: 'demo-v3', version: 1, action: 'create', actor: 'Seed content', note: 'Seeded draft awaiting trainer verification (simulated).', createdAt: '2026-12-01T10:00:00Z' },
      ],
    },
    {
      id: 'demo-lesson-401', type: 'lesson', status: 'draft',
      title: 'Demo lesson: GA4 events and parameters',
      moduleId: 'demo-module-4', moduleCode: 'M04',
      moduleTitle: 'Demo module: Web Analytics and GA4',
      topicTitle: 'Events and parameters',
      assignedTo: 'Another Demo Trainer', assignedToMe: false,
      updatedAt: '2026-12-22T14:15:00Z',
      draft: {
        title: 'Demo lesson: GA4 events and parameters',
        body: 'Draft (simulated): every GA4 interaction is an event; parameters add context such as value, currency and item details.',
        videoUrl: '',
      },
      published: null,
      versions: [
        { id: 'demo-v4', version: 1, action: 'create', actor: 'Seed content', note: 'Seeded draft awaiting trainer verification (simulated).', createdAt: '2026-12-01T10:00:00Z' },
      ],
    },
    {
      id: 'demo-assignment-301', type: 'assignment', status: 'verified',
      title: 'Demo assignment: Build a search campaign plan',
      moduleId: 'demo-module-3', moduleCode: 'M03',
      moduleTitle: 'Demo module: Social Media Marketing',
      topicTitle: 'Campaign planning',
      assignedTo: 'Demo Trainer', assignedToMe: true,
      updatedAt: '2026-12-18T11:00:00Z',
      draft: {
        title: 'Demo assignment: Build a search campaign plan',
        instructions: 'Draft (simulated): plan a small search campaign — objective, keywords, ad copy and a measurement plan.',
      },
      published: {
        title: 'Demo assignment: Build a search campaign plan',
        instructions: 'Published (simulated): plan a small search campaign with a measurement plan.',
      },
      versions: [
        { id: 'demo-v5', version: 2, action: 'verify', actor: 'Demo Trainer', note: 'Verified against trainer notes (simulated).', createdAt: '2026-12-18T11:00:00Z' },
      ],
    },
  ],
};

export const demoTrainerAssignments = {
  assignments: [
    {
      id: 'demo-assignment-row-1', trainerId: 'demo-trainer-1',
      trainerName: 'Demo Trainer', trainerEmail: 'trainer@example.com',
      moduleId: 'demo-module-6', moduleCode: 'M06',
      moduleTitle: 'Demo module: Google Ads & Paid Search',
    },
    {
      id: 'demo-assignment-row-2', trainerId: 'demo-trainer-2',
      trainerName: 'Another Demo Trainer', trainerEmail: 'trainer2@example.com',
      moduleId: 'demo-module-4', moduleCode: 'M04',
      moduleTitle: 'Demo module: Web Analytics and GA4',
    },
  ],
};
