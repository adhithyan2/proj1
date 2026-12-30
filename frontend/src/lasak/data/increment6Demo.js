// Increment 6 demo fixtures: admin content completeness + review queue.
// Only shown (labelled "Simulated demo data") when no auth token is present,
// matching the adminRead pattern in lasakApi.js. Verification mutations are
// never faked against these fixtures.
export const demoContentCompleteness = {
  modules: [
    {
      id: 'demo-module-6', code: 'M06', title: 'Demo module: Google Ads',
      topics: { total: 4, draft: 1, verified: 2, published: 1 },
      lessons: { total: 16, draft: 6, verified: 6, published: 4 },
      questions: { total: 20, draft: 8, verified: 8, published: 4 },
      assignments: { total: 1, draft: 0, verified: 1, published: 0 },
      simulations: { total: 1, draft: 0, verified: 0, published: 1 },
      boss: { total: 1, draft: 1, verified: 0, published: 0 },
    },
    {
      id: 'demo-module-4', code: 'M04', title: 'Demo module: Analytics & GA4',
      topics: { total: 3, draft: 2, verified: 1, published: 0 },
      lessons: { total: 12, draft: 9, verified: 3, published: 0 },
      questions: { total: 15, draft: 12, verified: 3, published: 0 },
      assignments: { total: 1, draft: 1, verified: 0, published: 0 },
      simulations: { total: 1, draft: 0, verified: 1, published: 0 },
      boss: { total: 1, draft: 1, verified: 0, published: 0 },
    },
  ],
};

export const demoReviewQueue = {
  items: [
    {
      id: 'demo-lesson-2', kind: 'lesson', title: 'Demo lesson: GA4 events',
      moduleCode: 'M04', moduleTitle: 'Demo module: Analytics & GA4',
      status: 'draft', contentStatus: 'draft',
    },
    {
      id: 'demo-question-2', kind: 'question',
      title: 'Demo question: which match type is tightest?',
      moduleCode: 'M06', moduleTitle: 'Demo module: Google Ads',
      status: 'draft', contentStatus: 'draft',
    },
    {
      id: 'demo-assignment-1', kind: 'assignment',
      title: 'Demo assignment: Build a search campaign plan',
      moduleCode: 'M06', moduleTitle: 'Demo module: Google Ads',
      status: 'verified', contentStatus: 'verified',
    },
  ],
};
