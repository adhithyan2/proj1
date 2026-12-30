"""Increment 7 seed: deep original draft content for every topic.

Upserts by stable keys (module number + topic slug), updates draft
content in place, and never overwrites content a trainer has moved
out of draft (verified/published). All seeded content remains
content_status='draft' — trainer verification pending. Original
writing; module/topic alignment follows lasak_seed_data.PHASES.
"""
from lasak_activity_models import (
    LasakActivity, LasakActivityQuestion, LasakAssignment,
)
from lasak_content import load_content
from lasak_models import LasakBadge, LasakLesson, LasakModule
from models import db

BADGE_XP = {
    'first_steps': 50, 'seo_explorer': 100, 'content_creator': 100,
    'social_star': 100, 'ads_strategist': 150, 'agent_builder': 150,
    'capstone_champion': 300,
}
# ~17.9k XP available course-wide (docs/XP_ECONOMY.md); 1000 XP/level
# gives ~18 levels, roughly one level per module.
LEVEL_XP_DEFAULT = 1000
OLD_LEVEL_XP_DEFAULT = 500


def _is_draft(row):
    return getattr(row, 'content_status', 'draft') == 'draft'


def _lesson_body(topic, entry, kind):
    if kind == 'learn':
        defs = '\n'.join(f'- **{t}** — {d}'
                         for t, d in entry['definitions'])
        points = '\n'.join(f'- {p}' for p in entry['key_points'])
        mistakes = '\n'.join(f'- {m}' for m in entry['mistakes'])
        takeaways = '\n'.join(f'- {t}' for t in entry['takeaways'])
        return (f"## {topic.title}\n\n{entry['concept']}\n\n"
                f"### Key definitions\n{defs}\n\n"
                f"### Key points\n{points}\n\n"
                f"### Worked example\n{entry['example']}\n\n"
                f"### Common mistakes\n{mistakes}\n\n"
                f"### Key takeaways\n{takeaways}\n\n"
                f"_Draft content pending trainer verification; "
                f"examples are simulated._")
    if kind == 'explore':
        return (f"## Explore: {topic.title} in practice\n\n"
                f"{entry['case_study']}\n\n"
                f"### Discuss\n- Which decision mattered most, and "
                f"what evidence supports that?\n- What would you test "
                f"next, and how would you measure it?\n\n"
                f"_Fictional case study; simulated figures._")
    if kind == 'watch':
        return (f"## Watch: {topic.title}\n\n"
                f"No trainer video has been added for this topic yet. "
                f"Use the Learn step notes and key points, then note "
                f"one question to ask your trainer.\n\n"
                f"### While you study\n"
                + '\n'.join(f'- {p}' for p in entry['key_points'][:3]))
    if kind == 'practice':
        return (f"## Practice: {topic.title}\n\n"
                f"Work through the practice activity for this topic. "
                f"Attempts are unlimited and feedback explains each "
                f"answer; XP is awarded on your first pass.")
    if kind == 'challenge':
        return (f"## Challenge: {topic.title}\n\n"
                f"The challenge activity applies this topic under "
                f"harder, scenario-based questions. Passing score "
                f"70%, up to 3 attempts, XP on first pass.")
    return (f"## Results: {topic.title}\n\n"
            f"Review your scores, stars and weak skills for this "
            f"topic, then retry the challenge or continue to the "
            f"next topic.\n\n### Key takeaways\n"
            + '\n'.join(f'- {t}' for t in entry['takeaways']))


def _upsert_activity(module, topic, kind, questions):
    seed_key = f'inc7:m{module.number:02d}:{topic.slug}:{kind}'
    activity = LasakActivity.query.filter_by(seed_key=seed_key).first()
    if activity is None:
        # Adopt the pre-Increment-7 activity for this topic/kind so
        # attempts/history stay attached.
        candidates = LasakActivity.query.filter_by(
            topic_id=topic.id, kind=kind).order_by(
                LasakActivity.id).all()
        activity = next(
            (a for a in candidates
             if not (a.seed_key or '').startswith('increment6:')),
            None)
    xp = 20 if kind == 'practice' else 40
    attempts = 0 if kind == 'practice' else 3
    title = f"{topic.title} — {kind.title()}"
    instructions = (
        f"{'Practice' if kind == 'practice' else 'Challenge'} "
        f"activity for {topic.title} ({module.title}). "
        f"{'Unlimited attempts' if kind == 'practice' else 'Up to 3 attempts'}; "
        f"passing score 70%; XP on first pass. Draft content pending "
        f"trainer verification.")
    if activity is None:
        activity = LasakActivity(
            seed_key=seed_key, module_id=module.id, topic_id=topic.id,
            kind=kind, title=title, instructions=instructions,
            passing_score=70, xp_reward=xp, max_attempts=attempts,
            status='published', content_status='draft')
        db.session.add(activity)
        db.session.flush()
    elif not _is_draft(activity):
        return activity, False  # trainer-verified: leave untouched
    else:
        activity.seed_key = seed_key
        activity.module_id = module.id
        activity.title = title
        activity.instructions = instructions
        activity.xp_reward = xp
        activity.max_attempts = attempts
        # Replace draft questions wholesale (stable order).
        for q in list(activity.questions):
            if _is_draft(q):
                db.session.delete(q)
        db.session.flush()
        db.session.expire(activity, ['questions'])
    existing_prompts = {q.prompt for q in activity.questions
                        if not _is_draft(q)}
    for i, q in enumerate(questions):
        if q['prompt'] in existing_prompts:
            continue
        db.session.add(LasakActivityQuestion(
            activity_id=activity.id, type=q['type'],
            prompt=q['prompt'], options=q['options'],
            correct=q['correct'], explanation=q['explanation'],
            skill_code=q.get('skill_code'),
            difficulty=q.get('difficulty', 'medium'),
            points=q.get('points', 10), order_index=i,
            content_status='draft'))
    return activity, True


def seed_increment7():
    topics_content, assignments_content = load_content()
    modules = {m.number: m for m in LasakModule.query.filter(
        LasakModule.number >= 1, LasakModule.number <= 18).all()}
    updated_topics = updated_activities = 0
    for (number, topic_title), entry in sorted(topics_content.items()):
        module = modules.get(number)
        if module is None:
            continue
        topic = next((t for t in module.topics
                      if t.title == topic_title), None)
        if topic is None:
            raise ValueError(
                f'content topic not in curriculum: {number} {topic_title}')
        if _is_draft(topic):
            topic.objectives = entry['objectives']
            topic.description = entry['concept'].split('\n')[0][:400]
            updated_topics += 1
        for lesson in topic.lessons:
            if not _is_draft(lesson):
                continue
            lesson.body_md = _lesson_body(topic, entry, lesson.kind)
            if lesson.kind == 'learn':
                lesson.concept = entry['concept']
                lesson.key_points = entry['key_points']
                lesson.example = entry['example']
            elif lesson.kind == 'explore':
                lesson.concept = entry['case_study']
                lesson.example = entry['case_study']
            lesson.resources = [{
                'label': 'Draft — trainer verification pending',
                'kind': 'note',
            }]
        for kind in ('practice', 'challenge'):
            _act, changed = _upsert_activity(
                module, topic, kind, entry[kind])
            updated_activities += int(changed)

    updated_assignments = 0
    for number, entry in sorted(assignments_content.items()):
        module = modules.get(number)
        if module is None:
            continue
        seed_key = f'module:{module.id}:assignment'
        assignment = LasakAssignment.query.filter_by(
            seed_key=seed_key).first() or LasakAssignment.query.filter_by(
                module_id=module.id).first()
        if assignment is None:
            assignment = LasakAssignment(
                seed_key=seed_key, module_id=module.id,
                xp_reward=50, requires_staff_approval=True,
                status='published', content_status='draft')
            db.session.add(assignment)
        if not _is_draft(assignment):
            continue
        assignment.seed_key = seed_key
        assignment.title = entry['title']
        assignment.instructions = entry['instructions']
        assignment.rubric = entry['rubric']
        updated_assignments += 1

    # XP economy tuning (docs/XP_ECONOMY.md): badge rewards were 0.
    for badge in LasakBadge.query.all():
        if badge.code in BADGE_XP and not badge.xp_reward:
            badge.xp_reward = BADGE_XP[badge.code]
    try:
        from lasak_increment4_models import LasakSetting
        row = LasakSetting.query.filter_by(key='level_xp').first()
        if row is not None and row.value == OLD_LEVEL_XP_DEFAULT:
            row.value = LEVEL_XP_DEFAULT
    except Exception:
        db.session.rollback()

    db.session.commit()
    return {
        'contentTopics': len(topics_content),
        'contentTopicsUpdated': updated_topics,
        'contentActivitiesUpdated': updated_activities,
        'contentAssignmentsUpdated': updated_assignments,
        'activities': LasakActivity.query.count(),
        'activityQuestions': LasakActivityQuestion.query.count(),
        'assignments': LasakAssignment.query.count(),
        'lessons': LasakLesson.query.count(),
    }
