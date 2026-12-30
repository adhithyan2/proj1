// Increment 3 demo fixtures (simulated demo data only).
// Components must never import this file directly — go through
// services/lasakApi.js so demo data is always labelled simulated and
// write actions (submit/review/notes/simulator) never fake success.

export const demoActivity = {
  id: 'demo-activity-1',
  kind: 'practice',
  moduleId: 'module-06',
  topicId: 'm06-t2',
  title: 'Demo practice: Keywords and match types',
  instructions: 'Simulated demo activity. Answer locally to preview the format — no XP is awarded and nothing is saved.',
  passingScore: 60,
  xpReward: 0,
  attemptsUsed: 0,
  maxAttempts: 3,
  bestScore: null,
  passed: false,
  questions: [
    {
      id: 'dq1', type: 'mcq', skillCode: 'google_ads', points: 1,
      prompt: 'Which match type gives you the tightest control over which searches trigger your ad?',
      options: [
        { id: 'a', label: 'Broad match' },
        { id: 'b', label: 'Exact match' },
        { id: 'c', label: 'Phrase match' },
      ],
    },
    {
      id: 'dq2', type: 'scenario', skillCode: 'google_ads', points: 1,
      prompt: 'Your ad for "running shoes" keeps showing for "free running shoes download". What is the best first fix?',
      options: [
        { id: 'a', label: 'Add "free" and "download" as negative keywords' },
        { id: 'b', label: 'Raise the budget' },
        { id: 'c', label: 'Switch every keyword to broad match' },
      ],
    },
    {
      id: 'dq3', type: 'matching', skillCode: 'google_ads', points: 1,
      prompt: 'Match each match type to its behaviour.',
      left: [
        { id: 'exact', label: 'Exact match' },
        { id: 'phrase', label: 'Phrase match' },
        { id: 'broad', label: 'Broad match' },
      ],
      right: [
        { id: 'r1', label: 'Same meaning as the keyword' },
        { id: 'r2', label: 'Keyword meaning included in the search' },
        { id: 'r3', label: 'Related searches, widest reach' },
      ],
    },
    {
      id: 'dq4', type: 'ordering', skillCode: 'google_ads', points: 1,
      prompt: 'Put these campaign setup steps in a sensible order.',
      items: [
        { id: 'o2', label: 'Choose keywords and match types' },
        { id: 'o4', label: 'Set budget and bidding' },
        { id: 'o1', label: 'Define the campaign objective' },
        { id: 'o3', label: 'Write responsive search ad assets' },
      ],
    },
  ],
};

// Demo-only answer key, used for local demo scoring (XP 0, not saved).
// Real activities never carry answers to the client.
export const demoActivityAnswers = {
  dq1: { answer: 'b', explanation: 'Exact match only triggers for searches with the same meaning as your keyword.' },
  dq2: { answer: 'a', explanation: 'Negative keywords stop irrelevant searches from spending your budget.' },
  dq3: {
    answer: { exact: 'r1', phrase: 'r2', broad: 'r3' },
    explanation: 'Exact is tightest, phrase keeps the keyword meaning inside the search, broad is widest.',
  },
  dq4: {
    answer: ['o1', 'o2', 'o3', 'o4'],
    explanation: 'Objective first, then keywords, ad assets, and finally budget and bidding.',
  },
};

export const demoAssignments = [
  {
    id: 'demo-assignment-1',
    title: 'Demo: Keyword research brief',
    moduleId: 'module-06', moduleCode: '06', moduleTitle: 'Google Ads & Paid Search',
    instructions: 'Simulated demo assignment. In the live course you would research 20 keywords for a local business, group them by intent, and explain your match-type choices. Submitting requires signing in to the real API.',
    dueDate: null, dueLabel: 'Demo — no due date', status: 'not_submitted',
    maxMarks: 100, xpReward: 80, submission: null,
  },
  {
    id: 'demo-assignment-2',
    title: 'Demo: Landing page critique',
    moduleId: 'module-02', moduleCode: '02', moduleTitle: 'Website & Landing Page Marketing',
    instructions: 'Simulated demo assignment. Critique a landing page for message match, trust signals and call to action.',
    dueDate: null, dueLabel: 'Demo — no due date', status: 'submitted',
    maxMarks: 100, xpReward: 60,
    submission: {
      id: 'demo-submission-1', status: 'submitted', marks: null,
      feedback: null, text: 'Demo submission preview (not saved anywhere).',
      url: null, fileName: null, submittedAt: null,
    },
  },
];

export const demoStaff = {
  kpis: [
    { key: 'students', label: 'Assigned students', value: 24 },
    { key: 'pendingReviews', label: 'Pending reviews', value: 5 },
    { key: 'avgProgress', label: 'Average progress', value: '38%' },
    { key: 'atRisk', label: 'Students needing attention', value: 3 },
  ],
  students: [
    { id: 'demo-student-a', name: 'Demo Student A', email: null, level: 7, xp: 2450, progressPercent: 28, weakSkills: [{ key: 'analytics', label: 'Analytics', score: 38 }], pendingSubmissions: 1 },
    { id: 'demo-student-b', name: 'Demo Student B', email: null, level: 5, xp: 1600, progressPercent: 19, weakSkills: [{ key: 'google_ads', label: 'Google Ads', score: 41 }], pendingSubmissions: 2 },
    { id: 'demo-student-c', name: 'Demo Student C', email: null, level: 9, xp: 3400, progressPercent: 47, weakSkills: [{ key: 'meta_ads', label: 'Meta Ads', score: 52 }], pendingSubmissions: 0 },
  ],
  reviewQueue: [
    {
      id: 'demo-submission-9', assignmentId: 'demo-assignment-1',
      assignmentTitle: 'Demo: Keyword research brief', studentId: 'demo-student-a',
      studentName: 'Demo Student A', status: 'submitted', submittedAt: null,
      text: 'Demo submission preview. Review actions are disabled in demo mode — sign in with a staff account to review real work.',
      url: null, fileName: null, marks: null, feedback: null, maxMarks: 100,
    },
  ],
};

export const demoStaffStudent = {
  student: { id: 'demo-student-a', name: 'Demo Student A', email: null, level: 7, xp: 2450, streakDays: 6, role: 'student' },
  courseProgress: { percent: 28, completedModules: 5, totalModules: 18 },
  weakSkills: [
    { key: 'analytics', label: 'Analytics', score: 38 },
    { key: 'google_ads', label: 'Google Ads', score: 44 },
  ],
  skills: [
    { key: 'seo', label: 'SEO', score: 72 },
    { key: 'social', label: 'Social Media', score: 81 },
    { key: 'google_ads', label: 'Google Ads', score: 44 },
    { key: 'analytics', label: 'Analytics', score: 38 },
  ],
  submissions: [
    { id: 'demo-submission-9', assignmentTitle: 'Demo: Keyword research brief', status: 'submitted', marks: null, feedback: null, submittedAt: null },
  ],
};

const kw = (id, text, adGroup, monthlySearches, competition, estimatedCpc, intent) =>
  ({ id, text, adGroup, monthlySearches, competition, estimatedCpc, intent });

// Simulated Google Ads scenario fixture: enough to render the full builder
// offline. Labelled simulated; submitting in demo mode is blocked (no fake
// scoring) — see Simulator page / lasakApi.submitGoogleAdsSimulation.
export const demoScenario = {
  simulated: true,
  locked: false,
  business: {
    name: 'Demo business: FitTrack Studio',
    description: 'A neighbourhood fitness studio selling monthly memberships and personal-training trials. This is a simulated scenario for practice — no real ads run and no real money is spent.',
    location: 'Demo city',
  },
  budget: { monthlyBudget: 30000, min: 5000, max: 100000, recommended: 30000 },
  economics: { avgOrderValue: 2500, conversionValue: 2500, targetCpa: 800, marginPercent: 60 },
  objectives: [
    { id: 'leads', label: 'Generate trial bookings (leads)' },
    { id: 'sales', label: 'Sell memberships online' },
    { id: 'traffic', label: 'Drive website traffic' },
  ],
  biddingStrategies: [
    { id: 'maximize_conversions', label: 'Maximise conversions' },
    { id: 'maximize_clicks', label: 'Maximise clicks' },
    { id: 'target_cpa', label: 'Target CPA' },
    { id: 'manual_cpc', label: 'Manual CPC' },
  ],
  keywordBank: [
    kw('k1', 'gym near me', 'Local gym', 12100, 'high', 42, 'transactional'),
    kw('k2', 'best gym membership', 'Membership', 5400, 'high', 55, 'commercial'),
    kw('k3', 'gym membership price', 'Membership', 8100, 'medium', 38, 'commercial'),
    kw('k4', 'personal trainer near me', 'Personal training', 6600, 'high', 64, 'transactional'),
    kw('k5', 'personal training cost', 'Personal training', 3600, 'medium', 47, 'commercial'),
    kw('k6', 'free gym trial', 'Trial offer', 2900, 'medium', 25, 'transactional'),
    kw('k7', 'fitness studio classes', 'Classes', 2400, 'low', 22, 'commercial'),
    kw('k8', 'yoga classes near me', 'Classes', 9900, 'medium', 31, 'transactional'),
    kw('k9', 'weight loss program', 'Programs', 14800, 'high', 58, 'commercial'),
    kw('k10', 'how to lose weight fast', 'Programs', 74000, 'low', 9, 'informational'),
    kw('k11', 'gym equipment for home', 'Equipment', 18100, 'medium', 18, 'commercial'),
    kw('k12', 'cheap gym', 'Membership', 4400, 'medium', 20, 'commercial'),
    kw('k13', 'women only gym near me', 'Local gym', 3300, 'low', 27, 'transactional'),
    kw('k14', '24 hour gym', 'Local gym', 60500, 'high', 35, 'transactional'),
    kw('k15', 'student gym discount', 'Trial offer', 1900, 'low', 15, 'commercial'),
    kw('k16', 'corporate fitness program', 'Programs', 880, 'low', 72, 'commercial'),
  ],
  negativeSuggestions: ['free download', 'jobs', 'salary', 'equipment repair', 'franchise', 'login'],
  rsaHeadlines: [
    { id: 'h1', text: 'Join FitTrack Studio Today' },
    { id: 'h2', text: 'First Trial Session Free' },
    { id: 'h3', text: 'Certified Personal Trainers' },
    { id: 'h4', text: 'Flexible Monthly Memberships' },
    { id: 'h5', text: 'Lose Weight, Feel Stronger' },
    { id: 'h6', text: 'Open 5 AM to 11 PM Daily' },
    { id: 'h7', text: 'Student Discounts Available' },
    { id: 'h8', text: 'Book Your Free Tour' },
    { id: 'h9', text: 'Cheapest Gym In Town!!!' },
    { id: 'h10', text: 'Guaranteed Results In 7 Days' },
  ],
  rsaDescriptions: [
    { id: 'd1', text: 'Train with certified coaches, modern equipment and plans built around your goals. Book a free trial.' },
    { id: 'd2', text: 'Flexible monthly memberships with no long lock-in. Tour the studio and meet the team today.' },
    { id: 'd3', text: 'Personal training, group classes and nutrition guidance under one roof.' },
    { id: 'd4', text: 'Join this month and save on your first month. Terms apply.' },
  ],
  sitelinks: [
    { id: 's1', text: 'Membership Plans' },
    { id: 's2', text: 'Class Timetable' },
    { id: 's3', text: 'Meet The Trainers' },
    { id: 's4', text: 'Book A Free Trial' },
  ],
  callouts: [
    { id: 'c1', text: 'No Lock-In Contracts' },
    { id: 'c2', text: 'Free Trial Session' },
    { id: 'c3', text: 'Certified Trainers' },
    { id: 'c4', text: 'Open 7 Days' },
  ],
  landingPages: [
    { id: 'lp1', name: 'Free trial booking page', description: 'Focused page with trial form, trainer photos, pricing summary and reviews.', quality: 90, relevance: 92, speed: 85, trust: 88 },
    { id: 'lp2', name: 'Homepage', description: 'General studio homepage with many links and no single call to action.', quality: 62, relevance: 55, speed: 70, trust: 75 },
    { id: 'lp3', name: 'Blog: 10 weight-loss tips', description: 'Informational article with a newsletter signup at the bottom.', quality: 58, relevance: 40, speed: 80, trust: 65 },
  ],
  explanationQuestions: [
    {
      id: 'eq1', prompt: 'Why did you choose your match types?',
      options: [
        { id: 'a', label: 'Exact/phrase for high-intent terms to control spend, broad only where I can monitor it' },
        { id: 'b', label: 'Broad for everything to get the most clicks' },
        { id: 'c', label: 'Match type does not affect which searches trigger ads' },
      ],
    },
    {
      id: 'eq2', prompt: 'What will you check first after launch?',
      options: [
        { id: 'a', label: 'Search terms report, to add negatives and spot wasted spend' },
        { id: 'b', label: 'Nothing for the first month' },
        { id: 'c', label: 'Only the total impressions' },
      ],
    },
  ],
  rubric: [
    { key: 'structure', label: 'Campaign structure', weight: 20 },
    { key: 'keywords', label: 'Keyword relevance & match types', weight: 25 },
    { key: 'adCopy', label: 'Ad copy quality', weight: 20 },
    { key: 'budgetBidding', label: 'Budget & bidding fit', weight: 15 },
    { key: 'landingPage', label: 'Landing page & tracking', weight: 20 },
  ],
  guidedHints: [
    'Group keywords by intent: someone searching "gym near me" wants something different from "personal training cost".',
    'High-intent transactional keywords usually deserve exact or phrase match first.',
    'Add negative keywords for searches that will never buy (jobs, free downloads, equipment repair).',
    'Aim for at least 8–10 varied headlines so Google can combine them.',
    'Send trial-focused ads to the trial booking page, and turn conversion tracking on before spending.',
  ],
};
