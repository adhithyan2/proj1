"""Idempotent Increment 4 seed: starter prompt library, example
workflows, default admin settings.

All starter prompts are original draft content (trainer verification
pending, like the rest of the seeded curriculum). Students can read
and copy seed prompts but cannot edit them in place.

Note: a Module 10 fact-check *activity* seed was deliberately NOT
added here — Increment 3 seed counts are asserted exactly in tests
(56 activities / 255 questions), so adding one would break that
contract. Module 10 already seeds practice+challenge activities;
the fact-check workflow example + prompt below cover the skill
until the coordinator decides to change the count contract.
"""
import re

from lasak_increment4_models import LasakPrompt, LasakSetting
from models import db

_VARIABLE_RE = re.compile(r'\{\{\s*([A-Za-z][A-Za-z0-9_]*)\s*\}\}')


def extract_variables(body):
    """Ordered unique {{variable}} names in a prompt body."""
    seen, out = set(), []
    for name in _VARIABLE_RE.findall(body or ''):
        if name not in seen:
            seen.add(name)
            out.append(name)
    return out


STARTER_PROMPTS = [
    {
        'seed_key': 'prompt:ad-copy-variants',
        'title': 'Ad Copy Variants',
        'category': 'ads',
        'tags': ['google-ads', 'copywriting'],
        'body': 'Write 5 short search ad headlines (max 30 characters '
                'each) for {{product}} aimed at {{audience}}. '
                'Highlight {{main_benefit}} and end each headline '
                'with a clear call to action. Do not invent prices, '
                'discounts or claims I have not given you.',
    },
    {
        'seed_key': 'prompt:seo-content-brief',
        'title': 'SEO Content Brief',
        'category': 'seo',
        'tags': ['seo', 'content'],
        'body': 'Create a content brief for a blog post targeting '
                'the keyword "{{keyword}}" for {{business_type}}. '
                'Include: search intent, a title, 5 subheadings, '
                'questions the reader is likely to ask, and one '
                'internal link idea. Flag anything you are unsure '
                'about instead of guessing.',
    },
    {
        'seed_key': 'prompt:social-calendar-week',
        'title': 'One-Week Social Calendar',
        'category': 'social',
        'tags': ['social-media', 'planning'],
        'body': 'Plan 7 days of social media posts for {{brand}} '
                'selling {{product}} to {{audience}}. For each day '
                'give: the hook, the post idea, the format (reel, '
                'carousel or text), and one engagement question. '
                'Keep the tone {{tone}}.',
    },
    {
        'seed_key': 'prompt:fact-check-claim',
        'title': 'Fact-Check a Claim',
        'category': 'fact-check',
        'tags': ['fact-check', 'ai-tools'],
        'body': 'Check this claim: "{{claim}}". Break it into '
                'checkable parts. For each part say whether it is '
                'supported, unsupported or unclear, what evidence '
                'would settle it, and where a human should verify '
                'it. Do not present anything as fact without a '
                'source I can open.',
    },
    {
        'seed_key': 'prompt:weekly-report-summary',
        'title': 'Weekly Report Summary',
        'category': 'analytics',
        'tags': ['analytics', 'reporting'],
        'body': 'Here are this week\'s numbers: {{metrics}}. '
                'Summarise for a busy manager: what improved, what '
                'got worse, one likely reason for each change '
                '(labelled as a hypothesis), and the single most '
                'important next action. Use only the numbers I '
                'gave you.',
    },
    {
        'seed_key': 'prompt:email-welcome-sequence',
        'title': 'Welcome Email Sequence',
        'category': 'email',
        'tags': ['email', 'copywriting'],
        'body': 'Write a 3-email welcome sequence for new '
                'subscribers of {{brand}}. Email 1: deliver '
                '{{lead_magnet}} and set expectations. Email 2: '
                'teach one useful idea about {{topic}}. Email 3: '
                'invite them to {{next_step}}. Keep each email '
                'under 150 words and never promise results you '
                'cannot prove.',
    },
    {
        'seed_key': 'prompt:landing-page-review',
        'title': 'Landing Page Review',
        'category': 'content',
        'tags': ['cro', 'landing-page'],
        'body': 'Review this landing page copy for {{product}}: '
                '{{page_copy}}. Score headline clarity, audience '
                'fit, trust signals and call to action from 1-5 '
                'with one sentence each, then rewrite the weakest '
                'section. Explain every change you make.',
    },
    {
        'seed_key': 'prompt:agent-design-brief',
        'title': 'AI Agent Design Brief',
        'category': 'ai-agents',
        'tags': ['ai-agents', 'workflow'],
        'body': 'Help me design an AI agent that {{agent_goal}}. '
                'List: the trigger, the inputs it needs, the steps '
                'it takes, where a human must approve before '
                'anything external happens, what could go wrong, '
                'and how we would test it safely with simulated '
                'data first.',
    },
]

DEFAULT_SETTINGS = {
    'level_xp': 1000,  # Increment 7 XP economy: ~1 level/module
    'tutor_daily_limit': None,  # null = use LASAK_TUTOR_DAILY_LIMIT env
    'badge_xp_multiplier': 1,
}


def seed_prompts():
    """Idempotent starter prompts. Caller commits."""
    for starter in STARTER_PROMPTS:
        if not LasakPrompt.query.filter_by(
                seed_key=starter['seed_key']).first():
            db.session.add(LasakPrompt(
                owner_student_id=None, title=starter['title'],
                body=starter['body'], category=starter['category'],
                tags=starter['tags'],
                variables=extract_variables(starter['body']),
                shared=True, is_seed=True,
                seed_key=starter['seed_key']))
    db.session.flush()
    return LasakPrompt.query.filter_by(is_seed=True).count()


def seed_settings():
    """Idempotent default settings (never overwrites admin edits)."""
    for key, value in DEFAULT_SETTINGS.items():
        if not LasakSetting.query.filter_by(key=key).first():
            db.session.add(LasakSetting(key=key, value=value))
    db.session.flush()
    return LasakSetting.query.count()


def seed_increment4():
    """All Increment 4 seed content. Caller commits (seed_lasak
    does). Returns counts merged into the seed result."""
    from lasak_workflow import seed_example_workflows
    counts = {
        'starterPrompts': seed_prompts(),
        'exampleWorkflows': seed_example_workflows(),
        'settings': seed_settings(),
    }
    db.session.commit()
    return counts
