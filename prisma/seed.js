// LASAK EDU – Phase 3 Seed Script
// Seeds roles, course, 4 phases, and all 18 Digital Marketing & AI Agent modules.

const { PrismaClient } = require("@prisma/client");
const prisma = new PrismaClient();

const PHASE_DATA = [
  {
    order: 1,
    title: "PHASE 1 – MASTER DIGITAL MARKETING",
    modules: [
      { number: 1, title: "Digital Marketing Fundamentals", skill: "CONTENT", xp: 200, mins: 120, boss: false },
      { number: 2, title: "Website & Landing Page Marketing", skill: "CONTENT", xp: 250, mins: 150, boss: false },
      { number: 3, title: "Search Engine Optimization (SEO)", skill: "SEO", xp: 300, mins: 210, boss: false },
      { number: 4, title: "Content Marketing", skill: "CONTENT", xp: 250, mins: 150, boss: false },
      { number: 5, title: "Social Media Marketing", skill: "SOCIAL", xp: 250, mins: 180, boss: false },
      { number: 6, title: "Google Ads & Paid Search", skill: "GOOGLE_ADS", xp: 350, mins: 210, boss: false },
      { number: 7, title: "Meta Ads & Social Media Advertising", skill: "META_ADS", xp: 350, mins: 180, boss: false },
      { number: 8, title: "Email Marketing and Lead Nurturing", skill: "CONTENT", xp: 250, mins: 150, boss: false },
      { number: 9, title: "Web Analytics and GA4", skill: "ANALYTICS", xp: 500, mins: 240, boss: true }
    ]
  },
  {
    order: 2,
    title: "PHASE 2 – UNDERSTAND & APPLY AI",
    modules: [
      { number: 10, title: "AI Tools Exploration and Fact-Check Challenge", skill: "AI_AGENTS", xp: 300, mins: 150, boss: false },
      { number: 11, title: "Build a Marketing Prompt Library", skill: "AI_AGENTS", xp: 300, mins: 150, boss: false }
    ]
  },
  {
    order: 3,
    title: "PHASE 3 – LEARN AI AGENTS FOR MARKETING",
    modules: [
      { number: 12, title: "Design Your First AI Agent on Paper", skill: "AI_AGENTS", xp: 300, mins: 120, boss: false },
      { number: 13, title: "AI Agents for Digital Marketing", skill: "AI_AGENTS", xp: 350, mins: 180, boss: false },
      { number: 14, title: "Build Your First Automated Marketing Workflow", skill: "AI_AGENTS", xp: 400, mins: 210, boss: false },
      { number: 15, title: "Build a Weekly Marketing Report Agent", skill: "ANALYTICS", xp: 400, mins: 180, boss: false },
      { number: 16, title: "Design an AI-Assisted Lead Management System", skill: "AI_AGENTS", xp: 450, mins: 210, boss: false },
      { number: 17, title: "Create a Security & Risk Plan for Your AI Agent", skill: "AI_AGENTS", xp: 350, mins: 150, boss: false }
    ]
  },
  {
    order: 4,
    title: "PHASE 4 – BUILD YOUR CAPSTONE",
    modules: [
      { number: 18, title: "Final Capstone – AI-Powered Digital Marketing Agent", skill: "AI_AGENTS", xp: 1000, mins: 600, boss: true }
    ]
  }
];

async function main() {
  for (const name of ["STUDENT", "STAFF", "ADMIN"]) {
    await prisma.role.upsert({ where: { name }, update: {}, create: { name } });
  }

  const course = await prisma.course.upsert({
    where: { slug: "digital-marketing-with-ai-agents" },
    update: {},
    create: {
      slug: "digital-marketing-with-ai-agents",
      title: "LASAK EDU – Digital Marketing with AI Agents",
      description: "Complete gamified agency-style program covering digital marketing, AI tools, and marketing automation agents.",
      isPublished: true
    }
  });

  for (const p of PHASE_DATA) {
    const phase = await prisma.phase.create({
      data: { courseId: course.id, order: p.order, title: p.title }
    });
    for (const m of p.modules) {
      await prisma.module.create({
        data: {
          phaseId: phase.id,
          number: m.number,
          title: m.title,
          description: `Practical agency training for ${m.title}.`,
          skillCategory: m.skill,
          isBossModule: m.boss,
          xpReward: m.xp,
          durationMins: m.mins
        }
      });
    }
  }

  console.log("Seeded LASAK EDU course, 4 phases, and 18 modules.");
}

main()
  .catch((e) => { console.error(e); process.exit(1); })
  .finally(() => prisma.$disconnect());
