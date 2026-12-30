"""Idempotent Increment 3 seed: structured lessons, activities,
assignments, boss activities. All content is original draft material
(content_status='draft', trainer verification pending), generated from
topic/module titles and objectives — simulated examples only.

Coverage:
- Modules 01, 02, 06: every topic gets practice (>=4 mixed questions)
  + challenge (>=5).
- Every other module: one practice + one challenge attached to its
  first topic (module-level discoverability via topic + boss endpoint).
- Boss activities for modules 09 and 18 (is_boss modules). Module 06
  boss is the Google Ads simulation, not an activity. Increment 6
  (lasak_seed_increment6, called below) adds bosses for the remaining
  modules and the Module 10 fact-check activity.
- One assignment per module (18); Module 06 = Google Ads campaign plan.
"""
from lasak_activity_models import (
    LasakActivity, LasakActivityQuestion, LasakAssignment,
)
from lasak_models import LasakLesson, LasakModule, LasakTopicSkill
from models import db

FULL_MODULES = (1, 2, 6)
BOSS_MODULES = (9, 18)


def _primary_skill(topic):
    row = LasakTopicSkill.query.filter_by(topic_id=topic.id).first()
    if row and row.skill_id:
        from lasak_models import LasakSkill
        skill = LasakSkill.query.get(row.skill_id)
        if skill:
            return skill.code
    return 'content'


def _questions(subject, module_title, skill_code, count):
    """Original template questions about `subject` (draft content)."""
    s = subject
    qs = [
        {
            'type': 'mcq',
            'prompt': f'Which approach best applies {s.lower()} in a '
                      f'real marketing plan?',
            'options': [
                {'id': 'a', 'label': 'Copy a competitor exactly and hope '
                                     'it works'},
                {'id': 'b', 'label': f'Define the audience and goal, apply '
                                     f'{s.lower()}, then measure the result'},
                {'id': 'c', 'label': 'Spend the whole budget on day one '
                                     'without tracking'},
                {'id': 'd', 'label': 'Skip research and publish whatever '
                                     'comes to mind'},
            ],
            'correct': 'b',
            'explanation': 'Good marketing starts from audience and goal, '
                           'applies the tactic, then measures and improves.',
        },
        {
            'type': 'matching',
            'prompt': f'Match each planning term used in {s.lower()} to '
                      f'its meaning.',
            'options': {
                'left': [
                    {'id': 'objective', 'label': 'Objective'},
                    {'id': 'audience', 'label': 'Audience'},
                    {'id': 'metric', 'label': 'Metric'},
                    {'id': 'iteration', 'label': 'Iteration'},
                ],
                'right': [
                    {'id': 'r_objective',
                     'label': 'The measurable outcome you want'},
                    {'id': 'r_audience',
                     'label': 'The people you are trying to reach'},
                    {'id': 'r_metric',
                     'label': 'A number that shows whether it worked'},
                    {'id': 'r_iteration',
                     'label': 'Improving based on measured results'},
                ],
            },
            'correct': {'objective': 'r_objective',
                        'audience': 'r_audience',
                        'metric': 'r_metric',
                        'iteration': 'r_iteration'},
            'explanation': 'Objective, audience, metric and iteration are '
                           'the planning loop behind every tactic.',
        },
        {
            'type': 'ordering',
            'prompt': f'Put the working steps for {s.lower()} in a '
                      f'sensible order.',
            'options': [
                {'id': 'research', 'label': 'Research the audience and '
                                            'current situation'},
                {'id': 'plan', 'label': 'Plan the goal, message and '
                                        'measurement'},
                {'id': 'launch', 'label': 'Create and launch the work'},
                {'id': 'measure', 'label': 'Measure results against the '
                                           'goal'},
                {'id': 'improve', 'label': 'Improve and repeat what '
                                           'worked'},
            ],
            'correct': ['research', 'plan', 'launch', 'measure', 'improve'],
            'explanation': 'Research and planning come before launch; '
                           'measurement drives the next improvement.',
        },
        {
            'type': 'scenario',
            'prompt': f'A small business tried {s.lower()} for two weeks '
                      f'with no tracking and no clear goal, then said '
                      f'"marketing does not work". What is the best '
                      f'first fix?',
            'options': [
                {'id': 'a', 'label': 'Double the budget immediately'},
                {'id': 'b', 'label': 'Set one measurable goal and track '
                                     'results before judging'},
                {'id': 'c', 'label': 'Change the logo and try again'},
                {'id': 'd', 'label': 'Copy a viral post from another '
                                     'industry'},
            ],
            'correct': 'b',
            'explanation': 'Without a goal and tracking you cannot tell '
                           'what worked; fix measurement first.',
        },
        {
            'type': 'mcq',
            'prompt': f'When reviewing results related to {s.lower()} '
                      f'({module_title}), which signal matters most?',
            'options': [
                {'id': 'a', 'label': 'Vanity numbers with no link to the '
                                     'goal'},
                {'id': 'b', 'label': 'How many people saw it, whatever '
                                     'they did next'},
                {'id': 'c', 'label': 'Progress toward the stated goal, '
                                     'such as leads, sales or sign-ups'},
                {'id': 'd', 'label': 'Whether the team personally liked '
                                     'the creative'},
            ],
            'correct': 'c',
            'explanation': 'Judge work by goal progress, not vanity '
                           'metrics or personal taste.',
        },
        {
            'type': 'scenario',
            'prompt': f'Your {s.lower()} results improved after a change, '
                      f'but a teammate wants to change three more things '
                      f'at once. What is the strongest response?',
            'options': [
                {'id': 'a', 'label': 'Change everything; faster is '
                                     'always better'},
                {'id': 'b', 'label': 'Test one change at a time so you '
                                     'know what caused the result'},
                {'id': 'c', 'label': 'Stop measuring and trust instinct'},
                {'id': 'd', 'label': 'Revert to the original version'},
            ],
            'correct': 'b',
            'explanation': 'One change at a time keeps cause and effect '
                           'readable.',
        },
    ]
    for q in qs:
        q['skill_code'] = skill_code
        q['points'] = 10
    return qs[:count]


def _ensure_activity(seed_key, module, topic, kind, title, instructions,
                     xp_reward, max_attempts, questions):
    activity = LasakActivity.query.filter_by(seed_key=seed_key).first()
    if activity:
        return activity, False
    # Increment 7 re-keys topic activities to stable slug keys; adopt
    # the existing topic/kind activity instead of duplicating it.
    if topic is not None and seed_key.startswith('topic:'):
        existing = [a for a in LasakActivity.query.filter_by(
            topic_id=topic.id, kind=kind).all()
            if not (a.seed_key or '').startswith('increment6:')]
        if existing:
            return existing[0], False
    activity = LasakActivity(
        seed_key=seed_key, module_id=module.id,
        topic_id=topic.id if topic else None, kind=kind, title=title,
        instructions=instructions, passing_score=70,
        xp_reward=xp_reward, max_attempts=max_attempts,
        status='published', content_status='draft')
    db.session.add(activity)
    db.session.flush()
    for i, q in enumerate(questions):
        db.session.add(LasakActivityQuestion(
            activity_id=activity.id, type=q['type'], prompt=q['prompt'],
            options=q['options'], correct=q['correct'],
            explanation=q['explanation'], skill_code=q['skill_code'],
            points=q['points'], order_index=i))
    return activity, True


def _enrich_lessons(modules):
    """Fill structured fields + richer draft bodies for learn/watch/
    explore (and the other steps) where still placeholder/empty."""
    enriched = 0
    for module in modules:
        for topic in module.topics:
            objectives = topic.objectives or []
            for lesson in topic.lessons:
                changed = False
                if not lesson.concept:
                    lesson.concept = (
                        f'{topic.title}: what it is, why it matters for '
                        f'{module.title.lower()}, and how to apply it '
                        f'step by step. (Draft — trainer verification '
                        f'pending.)')
                    changed = True
                if not lesson.key_points:
                    points = list(objectives) or [
                        f'Explain {topic.title.lower()} in plain language',
                        'Apply it to a realistic simulated scenario',
                        'Measure the result and improve',
                    ]
                    lesson.key_points = points[:5]
                    changed = True
                if not lesson.example:
                    lesson.example = (
                        f'Simulated example: a small local business uses '
                        f'{topic.title.lower()} to reach a defined '
                        f'audience, tracks one clear metric, and improves '
                        f'one thing at a time. Simulated data only — not '
                        f'live performance.')
                    changed = True
                body = lesson.body_md or ''
                if body.startswith('Draft ') or not body:
                    lesson.body_md = (
                        f'## {topic.title} — {lesson.kind.title()}\n\n'
                        f'{lesson.concept}\n\n'
                        f'### Key points\n'
                        + '\n'.join(f'- {p}' for p in lesson.key_points)
                        + f'\n\n### Example\n{lesson.example}\n\n'
                        f'_Draft content pending trainer verification; '
                        f'simulated examples only._')
                    changed = True
                if changed:
                    enriched += 1
    return enriched


def seed_activities():
    """Idempotent. Returns counts. Assumes curriculum already seeded."""
    modules = LasakModule.query.filter(
        LasakModule.number >= 1, LasakModule.number <= 18,
        LasakModule.status == 'published').order_by(
        LasakModule.number).all()
    enriched = _enrich_lessons(modules)

    for module in modules:
        topics = [t for t in module.topics if t.status == 'published']
        if not topics:
            continue
        if module.number in FULL_MODULES:
            targets = topics
        else:
            targets = topics[:1]
        for topic in targets:
            skill = _primary_skill(topic)
            _ensure_activity(
                f'topic:{topic.id}:practice', module, topic, 'practice',
                f'{topic.title} — Practice',
                'Draft practice activity. Answer every question; '
                'feedback appears after you submit. Unlimited attempts; '
                'XP is awarded on your first pass.',
                xp_reward=20, max_attempts=0,
                questions=_questions(topic.title, module.title, skill, 4))
            _ensure_activity(
                f'topic:{topic.id}:challenge', module, topic, 'challenge',
                f'{topic.title} — Challenge',
                'Draft challenge activity. Passing score 70%. Up to 3 '
                'attempts; XP is awarded on your first pass.',
                xp_reward=40, max_attempts=3,
                questions=_questions(topic.title, module.title, skill, 5))
        if module.number in BOSS_MODULES:
            skill = _primary_skill(topics[0])
            _ensure_activity(
                f'module:{module.id}:boss', module, None, 'boss',
                f'{module.title} — Boss Challenge',
                'Draft boss challenge for this module. Passing score '
                '70%. Up to 3 attempts; XP is awarded on your first '
                'pass.',
                xp_reward=100, max_attempts=3,
                questions=_questions(module.title, module.title, skill, 6))

        # One assignment per module.
        seed_key = f'module:{module.id}:assignment'
        if not LasakAssignment.query.filter_by(seed_key=seed_key).first():
            if module.number == 6:
                title = 'Google Ads Campaign Plan'
                instructions = (
                    'Draft assignment: plan a Google Ads search campaign '
                    'for a simulated local business. Include campaign '
                    'goal, keyword groups with match types, two ad '
                    'examples, budget and bidding choice, landing page, '
                    'and how you will measure conversions. Simulated '
                    'scenario only — do not use real client data.')
            else:
                title = f'{module.title} — Practical Assignment'
                instructions = (
                    f'Draft assignment: apply {module.title.lower()} to '
                    f'a simulated business scenario. Explain your goal, '
                    f'audience, plan, and how you will measure success. '
                    f'Submit text, a link, or a file for staff review.')
            db.session.add(LasakAssignment(
                seed_key=seed_key, module_id=module.id, title=title,
                instructions=instructions, xp_reward=50, due_at=None,
                requires_staff_approval=True, status='published',
                content_status='draft'))
    db.session.commit()
    # Increment 6: Module 10 fact-check activity + boss activities
    # for modules that lacked one (idempotent, draft content).
    from lasak_seed_increment6 import seed_increment6
    increment6_counts = seed_increment6()
    counts = {
        'activities': LasakActivity.query.count(),
        'activityQuestions': LasakActivityQuestion.query.count(),
        'assignments': LasakAssignment.query.count(),
        'bossActivities': LasakActivity.query.filter_by(
            kind='boss').count(),
        'lessonsEnriched': enriched,
        'lessons': LasakLesson.query.count(),
    }
    counts.update(increment6_counts)
    return counts
