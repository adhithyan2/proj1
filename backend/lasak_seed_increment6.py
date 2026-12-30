"""Idempotent Increment 6 seed enrichment: Module 10 AI fact-check
activity + boss activities for modules that lacked one.

All content is original draft material: ``content_status='draft'``
(unverified, trainer verification pending) with the established seed
convention ``status='published'`` so students can attempt it while it
is honestly labelled draft — the same convention as every earlier
seeded activity. A platform admin verifies/publishes (or rejects,
which hides it) via the content review queue.

Coverage after this seed:
- Module 10 gets a dedicated fact-check challenge activity attached
  to its 'Fact-Check Challenge' topic (8 server-scored questions:
  invented statistics, fake citations, wrong arithmetic, fabricated
  quotes, correlation vs causation, privacy and platform-rule claims).
- Every module 01-18 has a boss: an activity boss, except Module 06
  whose boss is the Google Ads simulation (boss mode). Modules 09
  and 18 already had activity bosses; the other 15 are added here.

Idempotency: activities are keyed by the unique ``seed_key`` (boss
uses the existing ``module:<id>:boss`` convention) and a module that
already has any boss activity is skipped, so rerunning the seed
never duplicates activities or questions. Called from
``lasak_seed_activities.seed_activities`` (which ``seed_lasak``
already invokes), so no extra wiring is needed.
"""
from lasak_activity_models import LasakActivity
from lasak_models import LasakModule
from lasak_seed_activities import _ensure_activity, _primary_skill
from lasak_seed_activities import _questions as _template_questions
from models import db

FACT_CHECK_SEED_KEY = 'increment6:module10:fact-check'
# Modules whose boss is not an activity: 06 = Google Ads simulation.
SIM_BOSS_MODULES = (6,)

# One tailored boss scenario per module that gains a boss here:
# number -> (focus phrase for instructions, scenario, correct action)
_BOSS_SCENARIOS = {
    1: ('channel and funnel choices',
        'A new local bakery has a small budget and wants weekend '
        'footfall. Which first plan is strongest?',
        'Pick one channel its nearby customers actually use, set a '
        'measurable weekend goal, and track redemptions'),
    2: ('landing page conversion',
        'A landing page gets traffic but almost no form submissions, '
        'and the form asks for twelve fields. What is the best '
        'first fix?',
        'Cut the form to the essential fields and make the call to '
        'action specific, then measure submissions'),
    3: ('search intent and on-page SEO',
        'A page targeting "buy running shoes" is a long history of '
        'shoe design with no products. What is the core problem?',
        'The page does not match transactional search intent; '
        'rebuild it around products people can buy'),
    4: ('content planning',
        'A team publishes whenever someone has an idea and results '
        'are flat. Which change helps most first?',
        'Plan a calendar around audience questions and one goal per '
        'piece, then review performance monthly'),
    5: ('social content pillars',
        'A brand posts random memes, product shots and quotes with '
        'no pattern. What should it define first?',
        'A few content pillars tied to audience needs, with a '
        'posting rhythm it can sustain'),
    7: ('Meta ads audiences and creative',
        'A Meta campaign targets everyone aged 18-65 in a whole '
        'country with one blurry image. What is the strongest fix?',
        'Narrow to a defined audience, use clear creative with one '
        'message, and test against a measurable goal'),
    8: ('email list ethics and nurturing',
        'A marketer wants to buy an email list of 50,000 addresses '
        'to "grow faster". What is the right call?',
        'Do not buy it; grow an opted-in list with a useful lead '
        'magnet and a welcome sequence'),
    10: ('verifying AI output',
         'An AI tool gives a confident statistic with no source for '
         'a client deck. What do you do before using it?',
         'Trace it to a primary source or remove it; never publish '
         'an unverifiable number'),
    11: ('reusable prompt templates',
         'A good prompt works once but teammates get inconsistent '
         'results from copies of it. What makes it a library asset?',
         'Turn it into a template with named inputs, an example, '
         'and notes on when not to use it'),
    12: ('agent design on paper',
         'Before building, a team cannot say what inputs their '
         'agent needs or when a human approves its output. What is '
         'missing?',
         'A paper design mapping inputs, outputs, tools and '
         'human-in-the-loop approval points'),
    13: ('agent guardrails',
         'A marketing agent can send emails and spend budget with '
         'no limits. Which guardrail comes first?',
         'Require human approval above set spend/send thresholds '
         'and log every action'),
    14: ('workflow testing',
         'An automated workflow works on the happy path but '
         'duplicates posts when a step retries. What should the '
         'builder add?',
         'Idempotency checks and a test with failure cases before '
         'going live'),
    15: ('weekly report agents',
         'A report agent summarises channel data but sometimes '
         'invents a metric that was not in the source. What is the '
         'best control?',
         'Ground the report in the pulled data, show sources, and '
         'have a human review before sending'),
    16: ('lead routing and consent',
         'Leads from a form sit unassigned for days and some never '
         'consented to marketing emails. What two fixes matter '
         'most?',
         'Score and route leads promptly, and only market to people '
         'with recorded consent'),
    17: ('agent security and risk',
         'An agent workflow stores API keys in a shared document '
         'the whole team can edit. What is the priority fix?',
         'Move secrets to a managed store with least-privilege '
         'access and rotate the exposed keys'),
}

_BOSS_DISTRACTORS = (
    'Spend more budget immediately and check results next quarter',
    'Copy a competitor exactly, including their mistakes',
    'Publish first and fix problems only if someone complains',
)


def _boss_questions(module, skill):
    questions = _template_questions(module.title, module.title,
                                    skill, 6)
    scenario = _BOSS_SCENARIOS.get(module.number)
    if scenario:
        _focus, prompt, correct = scenario
        # Rotate the correct option position by module number so the
        # answer key is not always the same letter.
        options = list(_BOSS_DISTRACTORS)
        position = module.number % 4
        options.insert(position, correct)
        questions.append({
            'type': 'scenario',
            'prompt': f'Boss scenario — {prompt}',
            'options': [{'id': chr(97 + i), 'label': label}
                        for i, label in enumerate(options)],
            'correct': chr(97 + position),
            'explanation': 'The strongest move is specific, '
                           'measurable and safe to test; the other '
                           'options skip goals, tracking or consent.',
            'skill_code': skill,
            'points': 10,
        })
    return questions


def _fact_check_questions(skill):
    """Original claims-to-check. Each prompt presents a fictional AI
    output; the student picks the correct verdict/next step. Correct
    answers are server-side only (never serialised pre-submit)."""
    raw = [
        ('scenario',
         'An AI assistant writes: "Studies show 87% of customers '
         'prefer brands that post daily." It gives no source. What '
         'is the best verdict before using this in a client deck?',
         [('a', 'Use it — a precise number must come from research'),
          ('b', 'Unverified: trace it to a primary source or remove '
                'the number'),
          ('c', 'Round it to "about 90%" so it looks less specific'),
          ('d', 'Use it if a second AI tool repeats the same number')],
         'b',
         'A precise statistic with no source is a classic invented '
         'claim. A second model repeating it is not evidence; find '
         'the original study or drop the figure.'),
        ('mcq',
         'An AI tool cites "Journal of Digital Marketing, 2023, '
         '"The Email Open-Rate Effect" by R. Sharma" but you cannot '
         'find the journal, article or author anywhere. What is '
         'this most likely to be?',
         [('a', 'A real paper that is simply paywalled'),
          ('b', 'A fabricated citation — plausible-looking but '
                'invented'),
          ('c', 'Proof the finding is too new to search for'),
          ('d', 'A citation you can safely shorten to "research '
                'shows"')],
         'b',
         'AI tools can invent citations that look real. If the '
         'source cannot be found through the publisher or a library '
         'search, treat the claim as unsupported.'),
        ('mcq',
         'An AI summary says: "Your ad got 2,000 impressions and '
         '50 clicks, so the click-through rate is 25%." What is '
         'the correct CTR?',
         [('a', '25% — the AI did the maths'),
          ('b', '2.5% (50 divided by 2,000)'),
          ('c', '0.25% (2,000 divided by 50)'),
          ('d', '40% (50 clicks is 40% of a good result)')],
         'b',
         'CTR = clicks / impressions = 50 / 2,000 = 2.5%. Always '
         'recompute numbers an AI gives you; arithmetic slips are '
         'common and easy to check.'),
        ('scenario',
         'An AI draft includes a glowing customer quote: "This '
         'product changed my life!" — attributed to a named '
         'customer who never said it. What must you do?',
         [('a', 'Publish it; it captures what customers probably '
                'feel'),
          ('b', 'Keep the quote but remove the customer name'),
          ('c', 'Remove it and use only real, consented testimonials'),
          ('d', 'Ask the AI to make the quote sound more realistic')],
         'c',
         'Invented testimonials are deceptive and can breach '
         'advertising rules. Only publish real quotes with the '
         'customer\'s permission.'),
        ('mcq',
         'An AI analysis concludes: "Ice-cream sales and sunscreen '
         'sales rise together, so promoting ice cream will boost '
         'sunscreen sales." What is the flaw?',
         [('a', 'No flaw — correlated products always cause each '
                'other'),
          ('b', 'Correlation is not causation; hot weather likely '
                'drives both'),
          ('c', 'The flaw is only that the sample is too small'),
          ('d', 'Sunscreen should be promoted first instead')],
         'b',
         'Two things rising together often share a common cause '
         '(here, summer). Check for confounders before acting on '
         'an AI-drawn causal claim.'),
        ('scenario',
         'An AI tool advises: "Scrape competitor customer emails '
         'from their website and add them to your mailing list — '
         'it is public data, so consent is not needed." Best '
         'response?',
         [('a', 'Follow it; public data needs no consent'),
          ('b', 'Reject it: marketing email needs consent and a '
                'lawful basis; scraping addresses risks spam-law '
                'and platform penalties'),
          ('c', 'Do it once, then delete the list'),
          ('d', 'Only scrape emails that look like business '
                'addresses')],
         'b',
         'AI advice can be confidently wrong about rules. Email '
         'marketing requires consent; harvested lists damage '
         'deliverability and can break the law.'),
        ('mcq',
         'An AI answer states a platform advertising rule with '
         'total confidence, but the rule changed last year. Which '
         'check settles it?',
         [('a', 'Ask the same AI to confirm its own answer'),
          ('b', 'Check the platform\'s current official policy/help '
                'pages'),
          ('c', 'Trust it — rules rarely change'),
          ('d', 'Average it with a blog post from three years ago')],
         'b',
         'Models have knowledge cut-offs and platform rules '
         'change. The platform\'s own current documentation is the '
         'source of truth.'),
        ('ordering',
         'Put this fact-check workflow for an AI-generated claim in '
         'the safest order.',
         [('spot', 'Spot the checkable claim (number, quote, rule '
                   'or cause)'),
          ('source', 'Find the primary source behind the claim'),
          ('compare', 'Compare the claim with what the source '
                      'actually says'),
          ('decide', 'Decide: use, fix, qualify or remove the claim'),
          ('record', 'Record the source and date checked')],
         ['spot', 'source', 'compare', 'decide', 'record'],
         'Isolate the claim, go to the primary source, compare '
         'wording and numbers, then decide and leave a record so '
         'the next person can re-check it.'),
    ]
    questions = []
    for qtype, prompt, options, correct, explanation in raw:
        questions.append({
            'type': qtype,
            'prompt': prompt,
            'options': [{'id': oid, 'label': label}
                        for oid, label in options],
            'correct': correct,
            'explanation': explanation,
            'skill_code': skill,
            'points': 10,
        })
    return questions


def seed_increment6():
    """Idempotent. Returns counts. Assumes curriculum already seeded
    (called at the end of seed_activities)."""
    modules = LasakModule.query.filter(
        LasakModule.number >= 1, LasakModule.number <= 18,
        LasakModule.status == 'published').order_by(
        LasakModule.number).all()
    created = 0
    fact_check = 0
    for module in modules:
        topics = [t for t in module.topics if t.status == 'published']
        if not topics:
            continue
        skill = _primary_skill(topics[0])

        if module.number == 10:
            topic = next((t for t in topics
                          if t.slug == 'fact-check-challenge'),
                         topics[-1])
            _activity, was_created = _ensure_activity(
                FACT_CHECK_SEED_KEY, module, topic, 'challenge',
                'AI Fact-Check Challenge — Verify Before You Publish',
                'Draft activity (trainer verification pending). Each '
                'question shows a claim an AI tool might produce. '
                'Decide whether it can be trusted, what the correct '
                'figure or verdict is, and what to check before '
                'publishing. Passing score 70%. Up to 3 attempts; '
                'XP is awarded on your first pass. All claims are '
                'fictional teaching examples.',
                xp_reward=60, max_attempts=3,
                questions=_fact_check_questions(skill))
            fact_check = 1
            created += 1 if was_created else 0

        if module.number in SIM_BOSS_MODULES:
            continue
        existing_boss = LasakActivity.query.filter_by(
            module_id=module.id, kind='boss').first()
        if existing_boss:
            continue
        focus = _BOSS_SCENARIOS.get(module.number, (None,))[0]
        instructions = (
            'Draft boss challenge for this module (trainer '
            'verification pending). '
            + (f'Focus: {focus}. ' if focus else '')
            + 'Passing score 70%. Up to 3 attempts; XP is awarded '
              'on your first pass.')
        _activity, was_created = _ensure_activity(
            f'module:{module.id}:boss', module, None, 'boss',
            f'{module.title} — Boss Challenge', instructions,
            xp_reward=100, max_attempts=3,
            questions=_boss_questions(module, skill))
        created += 1 if was_created else 0
    db.session.commit()
    return {
        'increment6Created': created,
        'factCheckActivities': LasakActivity.query.filter_by(
            seed_key=FACT_CHECK_SEED_KEY).count(),
        'bossActivities': LasakActivity.query.filter_by(
            kind='boss').count(),
    }
