"""LASAK seed curriculum (original summaries, trainer verification pending).

Module titles are the exact 18 titles from the master prompt; subtitles
are the gamified Stitch names. Topic titles/objectives are original
short drafts derived from the curriculum mapping themes — every seeded
module/topic is marked content_status='draft' until a trainer verifies.
"""

SKILLS = [
    ('seo', 'SEO', 'Search visibility and organic growth.'),
    ('content', 'Content', 'Content strategy and writing that converts.'),
    ('social', 'Social Media', 'Organic social planning and engagement.'),
    ('google_ads', 'Google Ads', 'Paid search campaign practice.'),
    ('meta_ads', 'Meta Ads', 'Paid social campaign practice.'),
    ('analytics', 'Analytics', 'Measurement, GA4 and reporting.'),
    ('ai_agents', 'AI Agents', 'Prompting, agents and marketing automation.'),
]

BADGES = [
    ('first_steps', 'First Steps', 'Complete your first topic.', 'bi-flag', 'first_topic'),
    ('seo_explorer', 'SEO Explorer', 'Complete the SEO module.', 'bi-search', 'module_03'),
    ('content_creator', 'Content Creator', 'Complete the Content Marketing module.', 'bi-pencil-square', 'module_04'),
    ('social_star', 'Social Star', 'Complete the Social Media Marketing module.', 'bi-megaphone', 'module_05'),
    ('ads_strategist', 'Ads Strategist', 'Complete the Google Ads module.', 'bi-bullseye', 'module_06'),
    ('agent_builder', 'Agent Builder', 'Complete an AI agent workflow module.', 'bi-robot', 'module_14'),
    ('capstone_champion', 'Capstone Champion', 'Complete the final capstone.', 'bi-trophy', 'module_18'),
]

# (phase title, subtitle, [(number, exact title, subtitle, xp, is_boss,
#   skill codes, [topic titles])])
PHASES = [
    ('Master Digital Marketing', 'Digital marketing foundations', [
        (1, 'Digital Marketing Fundamentals', 'Marketing Basecamp', 200, False,
         ['content', 'analytics'],
         ['What Digital Marketing Is', 'Channels and Funnels', 'Audiences and Personas',
          'Setting Marketing Goals and KPIs']),
        (2, 'Website & Landing Page Marketing', 'Conversion Workshop', 220, False,
         ['content', 'analytics'],
         ['Landing Page Anatomy', 'Calls to Action', 'Lead Forms and CRO Basics',
          'Trust, Mobile and Page Performance']),
        (3, 'Search Engine Optimization (SEO)', 'Search Visibility Quest', 260, False,
         ['seo'],
         ['How Search Engines Work', 'Keywords and Search Intent',
          'On-Page SEO Basics', 'Technical SEO and Site Audits']),
        (4, 'Content Marketing', 'Story Forge', 240, False,
         ['content'],
         ['Content Strategy', 'Planning a Content Calendar',
          'Writing That Converts', 'Repurposing and Distribution']),
        (5, 'Social Media Marketing', 'Social Signal Summit', 240, False,
         ['social'],
         ['Choosing Platforms', 'Content Pillars', 'Reels and Short Video',
          'Engagement and Community']),
        (6, 'Google Ads & Paid Search', 'Search Intent Arena', 300, False,
         ['google_ads'],
         ['How Google Ads Works', 'Keywords and Match Types',
          'Writing Search Ads', 'Budgets, Bidding and Conversions']),
        (7, 'Meta Ads & Social Media Advertising', 'Audience Targeting Lab', 300, False,
         ['meta_ads', 'social'],
         ['Meta Ads Manager Tour', 'Audiences and Targeting',
          'Creative That Stops the Scroll', 'Budgets and Optimisation']),
        (8, 'Email Marketing and Lead Nurturing', 'Inbox Journey', 260, False,
         ['content'],
         ['Building a List Ethically', 'Welcome Sequences',
          'Nurture Campaigns', 'Opens, Clicks and Deliverability']),
        (9, 'Web Analytics and GA4', 'Data Observatory — Boss Challenge', 400, True,
         ['analytics'],
         ['Measurement Foundations', 'GA4 Reports Tour',
          'Reading Funnels and Conversions', 'UTM Tracking and Attribution']),
    ]),
    ('Understand & Apply AI', 'AI tools with human judgement', [
        (10, 'AI Tools Exploration and Fact-Check Challenge', 'Tool Scout Expedition', 280, False,
         ['ai_agents'],
         ['Surveying AI Marketing Tools', 'Verifying AI Output',
          'Fact-Check Challenge']),
        (11, 'Build a Marketing Prompt Library', 'Prompt Vault', 280, False,
         ['ai_agents', 'content'],
         ['Prompt Patterns for Marketers', 'Reusable Templates',
          'Testing and Refining Prompts']),
    ]),
    ('Learn AI Agents for Marketing', 'Design safe marketing agents', [
        (12, 'Design Your First AI Agent on Paper', 'Blueprint Studio', 300, False,
         ['ai_agents'],
         ['What an Agent Is', 'Mapping Inputs and Outputs',
          'Human-in-the-Loop Design']),
        (13, 'AI Agents for Digital Marketing', 'Agent Operations Deck', 320, False,
         ['ai_agents'],
         ['Agent Use Cases in Marketing', 'Tools and Memory',
          'Guardrails and Approvals']),
        (14, 'Build Your First Automated Marketing Workflow', 'Workflow Engine Room', 340, False,
         ['ai_agents'],
         ['Trigger to Action Thinking', 'Connecting Steps Safely',
          'Testing a Workflow']),
        (15, 'Build a Weekly Marketing Report Agent', 'Report Automation Lab', 340, False,
         ['ai_agents', 'analytics'],
         ['Defining the Weekly Report', 'Gathering Channel Data',
          'Reviewing Agent Drafts']),
        (16, 'Design an AI-Assisted Lead Management System', 'Lead Pipeline Control', 340, False,
         ['ai_agents'],
         ['Lead Stages and Scoring', 'Routing and Follow-Up',
          'Privacy and Consent']),
        (17, 'Create a Security & Risk Plan for Your AI Agent', 'Shield and Risk Review', 320, False,
         ['ai_agents'],
         ['Threats and Failure Modes', 'Permissions and Secrets',
          'Your Risk Plan']),
    ]),
    ('Build Your Capstone', 'Prove it end to end', [
        (18, 'Final Capstone – AI-Powered Digital Marketing Agent',
         'Capstone Arena — Final Boss', 600, True,
         ['ai_agents', 'analytics', 'content'],
         ['Capstone Brief and Plan', 'Build Your Marketing Agent',
          'Demo and Reflection']),
    ]),
]

COURSE = {
    'slug': 'lasak-digital-marketing-ai-agents',
    'title': 'Digital Marketing with AI Agents',
    'description': ('Gamified practical learning: marketing simulations, '
                    'AI workflows and a capstone. Simulated data is '
                    'labelled and never presented as live performance.'),
}
