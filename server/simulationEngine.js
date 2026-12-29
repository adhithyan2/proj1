/**
 * LASAK EDU – Phase 5: Digital Marketing Simulation Engine
 * IMPORTANT: All datasets are strictly educational simulation data.
 * Never present these results as live Google Ads, Meta Ads, GA4, or Search Console metrics.
 */

const SIMULATED_DATASETS = {
  seoDetective: {
    label: "SIMULATED EDUCATIONAL DATA",
    sampleUrl: "https://demo-agency-client.example/home",
    issues: [
      { id: "title", label: "Weak/generic <title> tag missing target keywords" },
      { id: "meta", label: "Empty meta description" },
      { id: "h1", label: "Multiple <h1> tags on the same page" },
      { id: "alt", label: "Missing alt attribute on hero image" }
    ]
  },
  ga4Sample: {
    label: "SIMULATED EDUCATIONAL DATA",
    sessions: 12000,
    impressions: 80000,
    clicks: 2400,
    adSpend: 1200,
    conversions: 60,
    revenue: 4800
  }
};

function evaluateSeoDetective(selectedIds = []) {
  const expected = SIMULATED_DATASETS.seoDetective.issues.map(i => i.id);
  const found = expected.filter(id => selectedIds.includes(id));
  const score = Math.round((found.length / expected.length) * 100);
  return {
    dataSource: "SIMULATED EDUCATIONAL DATA",
    score,
    passed: score >= 75,
    foundCount: found.length,
    totalIssues: expected.length,
    missingIssues: expected.filter(id => !selectedIds.includes(id))
  };
}

function calculateMarketingMetrics({ impressions, clicks, adSpend, conversions, revenue }) {
  const ctr = impressions > 0 ? Number(((clicks / impressions) * 100).toFixed(2)) : 0;
  const cpc = clicks > 0 ? Number((adSpend / clicks).toFixed(2)) : 0;
  const cpa = conversions > 0 ? Number((adSpend / conversions).toFixed(2)) : 0;
  const roas = adSpend > 0 ? Number((revenue / adSpend).toFixed(2)) : 0;
  return {
    dataSource: "SIMULATED EDUCATIONAL DATA",
    ctrPercent: ctr,
    cpc,
    cpa,
    roas
  };
}

module.exports = {
  SIMULATED_DATASETS,
  evaluateSeoDetective,
  calculateMarketingMetrics
};
