// Increment 5 demo fixtures (simulated demo data only).
// Components must never import this file directly — go through
// services/lasakApi.js so demo data is always labelled simulated and write
// actions (simulation submit, capstone save/submit, certificate issue,
// leaderboard opt-in, admin content edits) never fake success.

export const SIMULATION_SLUGS = ['ga4', 'seo', 'meta_ads', 'social_content', 'email'];

export const demoSimulations = [
  { slug: 'google-ads', title: 'Google Ads Campaign Simulator', moduleNumber: 6, skillCode: 'google_ads', locked: false, simulated: true, description: 'Build a simulated search campaign: keywords, budget, bidding and ad assets.' },
  { slug: 'ga4', title: 'GA4 Analytics Simulator', moduleNumber: 4, skillCode: 'analytics', locked: false, simulated: true, description: 'Read simulated GA4 reports, spot tracking problems and choose fixes.' },
  { slug: 'seo', title: 'SEO Audit Simulator', moduleNumber: 3, skillCode: 'seo', locked: false, simulated: true, description: 'Audit simulated pages and prioritise technical and content fixes.' },
  { slug: 'meta_ads', title: 'Meta Ads Simulator', moduleNumber: 7, skillCode: 'meta_ads', locked: true, simulated: true, description: 'Plan simulated Meta audiences, placements and creatives.' },
  { slug: 'social_content', title: 'Social Content Simulator', moduleNumber: 8, skillCode: 'social_media', locked: true, simulated: true, description: 'Build a simulated content calendar around pillars and formats.' },
  { slug: 'email', title: 'Email Campaign Simulator', moduleNumber: 9, skillCode: 'email_marketing', locked: true, simulated: true, description: 'Choose simulated segments, subject lines and send strategy.' },
];

// Generic demo scenarios: same adaptive shapes the generic simulator page
// renders for real API scenarios (brief, data tables, choice groups,
// numeric/text questions). Demo scenarios can be explored, but submitting
// requires the real API — no fake scores.
export const demoScenarios = {
  ga4: {
    slug: 'ga4', title: 'GA4 Analytics Simulator', simulated: true,
    label: 'Simulated demo scenario',
    brief: 'A simulated local bakery website shows traffic in GA4, but purchases are barely recorded. Inspect the simulated channel data and choose what to fix first.',
    instructions: 'Pick the most likely tracking problems and the reports you would check. This is a demo preview — sign in with live data to submit and get scored.',
    channels: [
      { channel: 'Organic Search', sessions: 4200, engagedSessions: 2600, purchases: 12 },
      { channel: 'Paid Search', sessions: 1800, engagedSessions: 1200, purchases: 9 },
      { channel: 'Social', sessions: 2600, engagedSessions: 700, purchases: 2 },
      { channel: 'Direct', sessions: 900, engagedSessions: 500, purchases: 4 },
    ],
    decisions: [
      { id: 'check-purchase-event', label: 'Verify the purchase event fires on the thank-you page' },
      { id: 'check-cross-domain', label: 'Check cross-domain measurement for the payment gateway' },
      { id: 'raise-ad-spend', label: 'Raise ad spend immediately' },
      { id: 'check-consent-mode', label: 'Check consent mode / cookie banner blocking tags' },
    ],
    questions: [
      { id: 'expected-purchases', type: 'number', prompt: 'Roughly how many purchases would you expect from 9,500 sessions at a 2% conversion rate?' },
      { id: 'first-report', type: 'single', prompt: 'Which report do you open first?', options: [
        { id: 'realtime', label: 'Realtime / DebugView' },
        { id: 'demographics', label: 'Demographics overview' },
        { id: 'retention', label: 'Retention report' },
      ] },
    ],
  },
  seo: {
    slug: 'seo', title: 'SEO Audit Simulator', simulated: true,
    label: 'Simulated demo scenario',
    brief: 'A simulated dental clinic site lost organic traffic after a redesign. Audit the simulated pages and prioritise fixes.',
    instructions: 'Select the pages and fixes you would prioritise. Demo preview only — submitting needs the real API.',
    pages: [
      { page: '/implants', title: 'Dental Implants', status: 200, loadSeconds: 4.8, indexed: 'yes' },
      { page: '/old-implants', title: '(redirect missing)', status: 404, loadSeconds: 0.4, indexed: 'was indexed' },
      { page: '/braces', title: 'Braces', status: 200, loadSeconds: 1.9, indexed: 'yes' },
      { page: '/blog/tips', title: 'Dental Tips', status: 200, loadSeconds: 2.6, indexed: 'no (noindex)' },
    ],
    decisions: [
      { id: 'redirect-old', label: '301-redirect /old-implants to /implants' },
      { id: 'speed-implants', label: 'Speed up /implants (images, caching)' },
      { id: 'remove-noindex', label: 'Remove accidental noindex from blog posts' },
      { id: 'buy-links', label: 'Buy bulk backlinks' },
    ],
    keywords: [
      { id: 'kw-implants-cost', label: 'dental implants cost', monthlySearches: 2400, difficulty: 'medium' },
      { id: 'kw-dentist-near', label: 'dentist near me', monthlySearches: 8100, difficulty: 'high' },
      { id: 'kw-braces-price', label: 'braces price', monthlySearches: 1300, difficulty: 'low' },
    ],
  },
  meta_ads: {
    slug: 'meta_ads', title: 'Meta Ads Simulator', simulated: true,
    label: 'Simulated demo scenario',
    brief: 'Plan a simulated Meta campaign for a local fitness studio with a small monthly budget.',
    instructions: 'Choose audiences and creatives. Demo preview only — submitting needs the real API.',
    audiences: [
      { id: 'aud-local-women', label: 'Women 25–44 within 8 km, fitness interests' },
      { id: 'aud-broad-india', label: 'Broad, all India, 18–65' },
      { id: 'aud-website-visitors', label: 'Website visitors, last 60 days (retargeting)' },
      { id: 'aud-lookalike', label: 'Lookalike of past trial sign-ups' },
    ],
    creatives: [
      { id: 'cr-video-tour', label: 'Short video tour of the studio with trainer intro' },
      { id: 'cr-stock-photo', label: 'Generic stock photo with price list' },
      { id: 'cr-testimonial', label: 'Member testimonial carousel' },
    ],
    questions: [
      { id: 'daily-budget', type: 'number', prompt: 'Daily budget in rupees for the test campaign?' },
    ],
  },
  social_content: {
    slug: 'social_content', title: 'Social Content Simulator', simulated: true,
    label: 'Simulated demo scenario',
    brief: 'Build a simulated two-week content plan for a neighbourhood cafe.',
    instructions: 'Pick content pillars and formats. Demo preview only — submitting needs the real API.',
    pillars: [
      { id: 'pillar-menu', label: 'Menu highlights & new items' },
      { id: 'pillar-people', label: 'People: baristas, regulars, behind the counter' },
      { id: 'pillar-offers', label: 'Offers only, every post' },
      { id: 'pillar-community', label: 'Community: local events, UGC reposts' },
    ],
    platforms: [
      { id: 'platform-instagram', label: 'Instagram (reels + stories)' },
      { id: 'platform-linkedin', label: 'LinkedIn company page' },
      { id: 'platform-youtube', label: 'YouTube Shorts' },
    ],
    questions: [
      { id: 'posts-per-week', type: 'number', prompt: 'How many feed posts per week can the cafe realistically sustain?' },
    ],
  },
  email: {
    slug: 'email', title: 'Email Campaign Simulator', simulated: true,
    label: 'Simulated demo scenario',
    brief: 'A simulated online store wants a re-engagement email for lapsed buyers without hurting deliverability.',
    instructions: 'Choose segments and subject lines. Demo preview only — submitting needs the real API.',
    segments: [
      { id: 'seg-lapsed-90', label: 'Bought 90–180 days ago, opened recently' },
      { id: 'seg-never-opened', label: 'Never opened any email in 2 years' },
      { id: 'seg-cart-abandon', label: 'Abandoned cart in last 7 days' },
      { id: 'seg-all', label: 'Entire list, including unsubscribed' },
    ],
    subjects: [
      { id: 'subj-personal', label: 'We saved your favourites, {first_name}' },
      { id: 'subj-spammy', label: 'FREE!!! WINNER WINNER CLICK NOW' },
      { id: 'subj-clear', label: '20% off ends Sunday — your picks inside' },
    ],
    questions: [
      { id: 'send-hour', type: 'number', prompt: 'At what hour (24h) would you schedule the send?' },
    ],
  },
};

export const CAPSTONE_DELIVERABLE_KINDS = [
  ['business_audience', 'Business & audience definition'],
  ['marketing_strategy', 'Marketing strategy'],
  ['seo_audit_keyword_plan', 'SEO audit & keyword plan'],
  ['social_content_plan_30d', '30-day social content plan'],
  ['reel_scripts', 'Reel scripts'],
  ['google_ads_plan', 'Google Ads plan'],
  ['meta_ads_plan', 'Meta Ads plan'],
  ['ga4_report', 'GA4 report'],
  ['utm_plan', 'UTM plan'],
  ['ai_agent_workflow', 'AI agent workflow'],
  ['documentation', 'Documentation'],
  ['security_risk_plan', 'Security & risk plan'],
  ['human_approval_process', 'Human approval process'],
  ['final_presentation', 'Final presentation'],
  ['portfolio_case_study', 'Portfolio case study'],
];

export const demoCapstone = {
  project: {
    status: 'in_progress', progressPercent: 27,
    title: 'Demo capstone: local bakery growth plan (simulated)',
    feedback: null, marks: null,
    portfolioCaseStudy: '',
  },
  deliverables: CAPSTONE_DELIVERABLE_KINDS.map(([kind, title], i) => ({
    kind, title,
    status: i < 4 ? 'completed' : 'not_started',
    text: i < 4 ? `Simulated demo draft for “${title}”. Sign in with live data to write and save your real deliverable.` : '',
    url: '', fileName: null, feedback: null,
  })),
};

export const demoCapstoneQueue = [
  {
    studentId: 'demo-student-a', studentName: 'Demo Student A', status: 'submitted',
    progressPercent: 100, submittedAt: null,
    deliverables: CAPSTONE_DELIVERABLE_KINDS.map(([kind, title]) => ({
      kind, title, status: 'completed', text: `Simulated demo deliverable: ${title}.`, url: '', fileName: null,
    })),
  },
  {
    studentId: 'demo-student-c', studentName: 'Demo Student C', status: 'under_review',
    progressPercent: 100, submittedAt: null,
    deliverables: CAPSTONE_DELIVERABLE_KINDS.map(([kind, title]) => ({
      kind, title, status: 'completed', text: `Simulated demo deliverable: ${title}.`, url: '', fileName: null,
    })),
  },
];

export const demoCertificates = {
  eligibility: {
    eligible: false,
    reasons: ['Demo preview — sign in with live data to see your real eligibility.'],
    checks: [
      { key: 'modules', label: 'All 18 modules completed', passed: false, detail: 'Demo data' },
      { key: 'capstone', label: 'Capstone approved', passed: false, detail: 'Demo data' },
      { key: 'boss', label: 'Boss challenges passed', passed: true, detail: 'Demo data' },
      { key: 'assignments', label: 'Required assignments approved', passed: false, detail: 'Demo data' },
    ],
  },
  certificates: [],
};

export const demoLeaderboard = {
  entries: [
    { rank: 1, studentId: 'demo-1', name: 'Demo Student C', xp: 3400, level: 9, isCurrentUser: false },
    { rank: 2, studentId: 'demo-2', name: 'Demo Student A', xp: 2450, level: 7, isCurrentUser: false },
    { rank: 3, studentId: 'demo-3', name: 'Demo Student B', xp: 1600, level: 5, isCurrentUser: false },
  ],
  currentUser: null,
  optedIn: false,
};

export const demoAdminContent = {
  lessons: [
    { id: 'demo-lesson-1', title: 'Demo lesson: Keyword intent', topicId: 'm06-t2', kind: 'learn', status: 'published', contentStatus: 'published', bodyMd: 'Simulated demo lesson body.', videoUrl: '' },
    { id: 'demo-lesson-2', title: 'Demo lesson: GA4 events', topicId: 'm04-t1', kind: 'learn', status: 'draft', contentStatus: 'draft', bodyMd: 'Simulated demo draft.', videoUrl: '' },
  ],
  questions: [
    {
      id: 'demo-question-1', prompt: 'Demo question: which match type is tightest?', type: 'mcq',
      activityId: 'demo-activity-1', topicId: 'm06-t2', points: 1, status: 'published', contentStatus: 'published',
      options: [{ id: 'a', label: 'Broad' }, { id: 'b', label: 'Exact' }], correctAnswer: 'b',
    },
  ],
  rubrics: [
    { slug: 'google-ads', title: 'Google Ads', passingScore: 70 },
    { slug: 'ga4', title: 'GA4 Analytics', passingScore: 70 },
    { slug: 'seo', title: 'SEO Audit', passingScore: 70 },
    { slug: 'meta_ads', title: 'Meta Ads', passingScore: 70 },
    { slug: 'social_content', title: 'Social Content', passingScore: 70 },
    { slug: 'email', title: 'Email Campaign', passingScore: 70 },
  ],
};
