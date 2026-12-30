"""LASAK seeding + progression engine (backend-authoritative).

Node states, XP and unlocking are computed here from progress tables;
the frontend only renders. XP awards go through the ledger with a
unique idempotency key, so a double submit awards XP exactly once.
"""
import re
from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from lasak_models import (
    TOPIC_STEPS, LasakBadge, LasakCourse, LasakEnrolment, LasakLesson,
    LasakModule, LasakModuleProgress, LasakPhase, LasakSkill,
    LasakStudentBadge, LasakTopic, LasakTopicProgress, LasakTopicSkill,
    LasakXpTransaction,
)
from lasak_seed_data import BADGES, COURSE, PHASES, SKILLS
from models import College, Notification, Student, db

STEP_XP_FRACTION = 1.0 / len(TOPIC_STEPS)


def _slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')[:110]


# ---------------------------------------------------------------- seed
def seed_lasak(demo_student_email=None):
    """Idempotent seed. Returns counts. Safe to run repeatedly."""
    course = LasakCourse.query.filter_by(slug=COURSE['slug']).first()
    if not course:
        course = LasakCourse(**COURSE)
        db.session.add(course)
        db.session.flush()

    skills = {}
    for i, (code, name, desc) in enumerate(SKILLS):
        skill = LasakSkill.query.filter_by(code=code).first()
        if not skill:
            skill = LasakSkill(code=code, name=name, description=desc,
                               order_index=i)
            db.session.add(skill)
            db.session.flush()
        skills[code] = skill

    for i, (code, name, desc, icon, criteria) in enumerate(BADGES):
        if not LasakBadge.query.filter_by(code=code).first():
            db.session.add(LasakBadge(code=code, name=name, description=desc,
                                      icon=icon, criteria_code=criteria,
                                      order_index=i))

    # Registration requires a college; seed one LASAK college so a fresh
    # database can register students end to end.
    if not College.query.filter_by(code='LASAK').first():
        db.session.add(College(name='LASAK EDU', code='LASAK',
                               departments=['Digital Marketing']))

    topic_count = 0
    for p_idx, (p_title, p_sub, modules) in enumerate(PHASES):
        phase = LasakPhase.query.filter_by(course_id=course.id,
                                           order_index=p_idx).first()
        if not phase:
            phase = LasakPhase(course_id=course.id, title=p_title,
                               subtitle=p_sub, order_index=p_idx)
            db.session.add(phase)
            db.session.flush()
        for number, title, subtitle, xp, is_boss, skill_codes, topics in modules:
            module = LasakModule.query.filter_by(phase_id=phase.id,
                                                 number=number).first()
            if not module:
                module = LasakModule(
                    phase_id=phase.id, number=number, code=f'{number:02d}',
                    title=title, subtitle=subtitle, order_index=number,
                    xp_reward=xp, is_boss=is_boss, passing_score=70,
                    description=(f'Practical, gamified learning for '
                                 f'{title.lower()} — draft content pending '
                                 f'trainer verification.'),
                    content_status='draft')
                db.session.add(module)
                db.session.flush()
            for t_idx, t_title in enumerate(topics):
                topic = LasakTopic.query.filter_by(
                    module_id=module.id, slug=_slug(t_title)).first()
                if not topic:
                    topic = LasakTopic(
                        module_id=module.id, slug=_slug(t_title),
                        title=t_title, order_index=t_idx,
                        estimated_minutes=25 + t_idx * 5,
                        xp_reward=60 + t_idx * 20,
                        description=(f'Learn and practise {t_title.lower()} '
                                     f'in a simulated marketing scenario.'),
                        objectives=[
                            f'Explain the core ideas behind {t_title.lower()} '
                            f'in plain language',
                            f'Apply {t_title.lower()} to a realistic '
                            f'marketing scenario',
                            'Check your understanding with a short '
                            'practice activity',
                        ],
                        content_status='draft')
                    db.session.add(topic)
                    db.session.flush()
                topic_count += 1
                for code in skill_codes:
                    if not LasakTopicSkill.query.filter_by(
                            topic_id=topic.id,
                            skill_id=skills[code].id).first():
                        db.session.add(LasakTopicSkill(
                            topic_id=topic.id, skill_id=skills[code].id))
                for s_idx, step in enumerate(TOPIC_STEPS):
                    if not LasakLesson.query.filter_by(
                            topic_id=topic.id, kind=step).first():
                        db.session.add(LasakLesson(
                            topic_id=topic.id, kind=step,
                            title=f'{t_title} — {step.title()}',
                            body_md=(f'Draft {step} content for '
                                     f'{t_title}. Trainer verification '
                                     f'pending; simulated examples only.'),
                            order_index=s_idx))
    db.session.commit()

    # Increment 3: structured lessons, activities, assignments, boss.
    from lasak_seed_activities import seed_activities
    activity_counts = seed_activities()

    # Increment 4: starter prompts, example workflows, settings.
    from lasak_seed_increment4 import seed_increment4
    activity_counts.update(seed_increment4())

    # Increment 7: deep original draft content for every topic,
    # assignment rubrics, XP economy tuning.
    from lasak_seed_increment7 import seed_increment7
    activity_counts.update(seed_increment7())

    result = {
        'course_id': course.id,
        'phases': LasakPhase.query.filter_by(course_id=course.id).count(),
        'modules': LasakModule.query.join(LasakPhase).filter(
            LasakPhase.course_id == course.id).count(),
        'topics': topic_count,
        'skills': LasakSkill.query.count(),
        'badges': LasakBadge.query.count(),
    }
    result.update(activity_counts)
    if demo_student_email:
        result['demo'] = _seed_demo_progress(demo_student_email, course)
    return result


def _seed_demo_progress(email, course):
    """Explicit dev-only demo progress (simulated, labelled in docs)."""
    student = Student.query.filter_by(email=email.strip().lower()).first()
    if not student:
        return {'skipped': 'demo student not found'}
    student.leaderboard_opt_in = True
    ensure_enrolment(student, course)
    modules = ordered_modules(course)
    for module in modules[:2]:  # complete first two modules as demo
        for topic in module.topics:
            for step in TOPIC_STEPS:
                complete_step(student, topic, step, commit=False)
    db.session.commit()
    return {'student_id': student.id, 'simulated': True}


# ------------------------------------------------------------ structure
def get_course():
    return (LasakCourse.query.filter_by(slug=COURSE['slug']).first()
            or LasakCourse.query.order_by(LasakCourse.id).first())


def ordered_modules(course):
    return (LasakModule.query.join(LasakPhase)
            .filter(LasakPhase.course_id == course.id,
                    LasakModule.status == 'published')
            .order_by(LasakModule.number).all())


def ensure_enrolment(student, course):
    enrol = LasakEnrolment.query.filter_by(student_id=student.id,
                                           course_id=course.id).first()
    if not enrol:
        enrol = LasakEnrolment(student_id=student.id, course_id=course.id)
        db.session.add(enrol)
        db.session.flush()
    return enrol


def _progress_maps(student):
    topics = {p.topic_id: p for p in LasakTopicProgress.query.filter_by(
        student_id=student.id).all()}
    modules = {p.module_id: p for p in LasakModuleProgress.query.filter_by(
        student_id=student.id).all()}
    return topics, modules


def compute_states(student, course):
    """Return {module_id: state, topic_id: state} computed backend-side.

    Module: completed | boss (unlocked boss) | current | locked.
    Topic: completed | current | locked.
    Sequential unlocking: a module unlocks when the previous module is
    completed; a topic unlocks when its module is unlocked and the
    previous topic is completed.
    """
    topic_prog, _ = _progress_maps(student)
    module_states, topic_states = {}, {}
    previous_module_complete = True
    for module in ordered_modules(course):
        topics = [t for t in module.topics if t.status == 'published']
        completed = [t for t in topics
                     if topic_prog.get(t.id)
                     and topic_prog[t.id].state == 'completed']
        module_complete = bool(topics) and len(completed) == len(topics)
        unlocked = previous_module_complete
        if module_complete:
            module_states[module.id] = 'completed'
        elif not unlocked:
            module_states[module.id] = 'locked'
        elif module.is_boss:
            module_states[module.id] = 'boss'
        else:
            module_states[module.id] = 'current'
        previous_topic_complete = True
        for topic in topics:
            prog = topic_prog.get(topic.id)
            if prog and prog.state == 'completed':
                topic_states[topic.id] = 'completed'
            elif unlocked and previous_topic_complete:
                topic_states[topic.id] = 'current'
            else:
                topic_states[topic.id] = 'locked'
            previous_topic_complete = topic_states[topic.id] == 'completed'
        previous_module_complete = module_complete
    return module_states, topic_states


def xp_total(student_id):
    total = (db.session.query(func.coalesce(func.sum(
        LasakXpTransaction.amount), 0))
        .filter(LasakXpTransaction.student_id == student_id).scalar())
    return int(total or 0)


def _setting_value_safe(key, default=None):
    """Read a LasakSetting JSON value, or ``default`` when the setting
    is absent/invalid/unreadable. Read fresh on every call (no cache)
    so an admin settings change takes effect immediately; settings
    are tiny and these call sites are not hot loops."""
    try:
        from flask import has_app_context
        if not has_app_context():
            return default
        from lasak_increment4_models import LasakSetting
        row = LasakSetting.query.filter_by(key=key).first()
        if row is None or row.value is None:
            return default
        return row.value
    except Exception:
        try:
            db.session.rollback()
        except Exception:
            pass
        return default


def level_xp_value():
    """XP per level: admin setting ``level_xp`` (Increment 4
    validator range 50..100000), default 1000 (Increment 7)."""
    value = _setting_value_safe('level_xp')
    if isinstance(value, int) and not isinstance(value, bool) \
            and 50 <= value <= 100000:
        return value
    return 1000


def badge_xp_multiplier_value():
    """Admin setting ``badge_xp_multiplier`` (0..10), default 1."""
    value = _setting_value_safe('badge_xp_multiplier')
    if isinstance(value, (int, float)) \
            and not isinstance(value, bool) and 0 <= value <= 10:
        return float(value)
    return 1.0


def notify_student(student_id, title, message, kind='general'):
    """Queue an in-app notification (caller commits)."""
    db.session.add(Notification(student_id=student_id, title=title,
                                message=message,
                                notification_type=kind))


def level_for_xp(xp):
    # ``level_xp`` XP per level (default 1000), level 1 at 0 XP.
    per_level = level_xp_value()
    return xp // per_level + 1, per_level - (xp % per_level)


def award_xp(student, amount, reason, source_type, source_id, key):
    """Insert ledger row once. Returns (awarded_amount, transaction)."""
    existing = LasakXpTransaction.query.filter_by(
        idempotency_key=key).first()
    if existing:
        return 0, existing
    txn = LasakXpTransaction(student_id=student.id, amount=int(amount),
                             reason_code=reason, source_type=source_type,
                             source_id=source_id, idempotency_key=key)
    db.session.add(txn)
    try:
        db.session.flush()
    except IntegrityError:  # concurrent duplicate
        db.session.rollback()
        return 0, LasakXpTransaction.query.filter_by(
            idempotency_key=key).first()
    return int(amount), txn


def _sync_student_counters(student):
    total = xp_total(student.id)
    level, _ = level_for_xp(total)
    student.xp_points = total
    student.level = level
    return total, level


def _maybe_award_badges(student, course):
    awarded = []
    module_states, topic_states = compute_states(student, course)
    completed_topics = sum(1 for s in topic_states.values()
                           if s == 'completed')
    modules_by_number = {m.number: m for m in ordered_modules(course)}
    checks = {
        'first_topic': completed_topics >= 1,
        'module_03': module_states.get(
            modules_by_number[3].id) == 'completed' if 3 in modules_by_number else False,
        'module_04': module_states.get(
            modules_by_number[4].id) == 'completed' if 4 in modules_by_number else False,
        'module_05': module_states.get(
            modules_by_number[5].id) == 'completed' if 5 in modules_by_number else False,
        'module_06': module_states.get(
            modules_by_number[6].id) == 'completed' if 6 in modules_by_number else False,
        'module_14': module_states.get(
            modules_by_number[14].id) == 'completed' if 14 in modules_by_number else False,
        'module_18': module_states.get(
            modules_by_number[18].id) == 'completed' if 18 in modules_by_number else False,
    }
    for badge in LasakBadge.query.all():
        if checks.get(badge.criteria_code):
            if not LasakStudentBadge.query.filter_by(
                    student_id=student.id, badge_id=badge.id).first():
                db.session.add(LasakStudentBadge(student_id=student.id,
                                                 badge_id=badge.id))
                # Badge XP: badge.xp_reward scaled by the admin
                # ``badge_xp_multiplier`` setting, awarded once via
                # the ledger (idempotency key per student/badge).
                # Seeded badges have xp_reward 0, so this is a no-op
                # until an admin sets a reward.
                amount = int(round((badge.xp_reward or 0)
                                   * badge_xp_multiplier_value()))
                xp_awarded = 0
                if amount > 0:
                    xp_awarded, _ = award_xp(
                        student, amount, 'badge_earned', 'badge',
                        badge.id,
                        f'xp:student:{student.id}:badge:{badge.id}')
                message = f'You earned the {badge.name} badge.'
                if xp_awarded:
                    message += f' +{xp_awarded} XP.'
                notify_student(student.id, 'Badge earned', message,
                               kind='badge')
                awarded.append(badge.code)
    return awarded


class ProgressionError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def complete_step(student, topic, step, commit=True):
    """Complete one ordered topic step, awarding XP once via ledger."""
    if step not in TOPIC_STEPS:
        raise ProgressionError(f'Unknown step: {step}', 400)
    course = topic.module.phase.course
    ensure_enrolment(student, course)
    module_states, topic_states = compute_states(student, course)
    if topic_states.get(topic.id) == 'locked':
        raise ProgressionError(
            'Topic is locked. Complete the previous topic/module first.',
            403)

    prog = LasakTopicProgress.query.filter_by(student_id=student.id,
                                              topic_id=topic.id).first()
    if not prog:
        prog = LasakTopicProgress(student_id=student.id, topic_id=topic.id,
                                  state='in_progress', steps_completed=[],
                                  started_at=datetime.utcnow())
        db.session.add(prog)
        db.session.flush()
    done = list(prog.steps_completed or [])
    already = step in done
    if not already:
        expected = TOPIC_STEPS[len(done)] if len(done) < len(TOPIC_STEPS) else None
        if step != expected:
            raise ProgressionError(
                f'Steps must be completed in order. Next step: {expected}.',
                400)
        done.append(step)
        prog.steps_completed = done
        prog.attempts = (prog.attempts or 0) + 1
        if prog.started_at is None:
            prog.started_at = datetime.utcnow()

    # XP: split topic reward across steps, remainder on final step so
    # the topic total is exact. Idempotency key per student/topic/step.
    base = topic.xp_reward // len(TOPIC_STEPS)
    amount = base if step != TOPIC_STEPS[-1] else topic.xp_reward - base * (
        len(TOPIC_STEPS) - 1)
    awarded, _ = award_xp(
        student, amount, f'topic_step_{step}', 'topic', topic.id,
        f'xp:student:{student.id}:topic:{topic.id}:step:{step}')

    topic_complete = len(done) == len(TOPIC_STEPS)
    if topic_complete and prog.state != 'completed':
        prog.state = 'completed'
        prog.completed_at = datetime.utcnow()
        if prog.best_score is None:
            prog.best_score = 100
    elif prog.state != 'completed':
        prog.state = 'in_progress'

    # Module progress roll-up.
    module = topic.module
    topics = [t for t in module.topics if t.status == 'published']
    done_topics = LasakTopicProgress.query.filter(
        LasakTopicProgress.student_id == student.id,
        LasakTopicProgress.topic_id.in_([t.id for t in topics]),
        LasakTopicProgress.state == 'completed').count()
    # Current topic may not be flushed as completed in query above on
    # some dialects; count it explicitly.
    if topic_complete:
        done_ids = {p.topic_id for p in LasakTopicProgress.query.filter(
            LasakTopicProgress.student_id == student.id,
            LasakTopicProgress.topic_id.in_([t.id for t in topics]),
            LasakTopicProgress.state == 'completed').all()}
        done_topics = len(done_ids | {topic.id})
    mprog = LasakModuleProgress.query.filter_by(
        student_id=student.id, module_id=module.id).first()
    if not mprog:
        mprog = LasakModuleProgress(student_id=student.id,
                                    module_id=module.id,
                                    started_at=datetime.utcnow())
        db.session.add(mprog)
    module_complete = done_topics == len(topics) and bool(topics)
    if module_complete:
        mprog.state = 'completed'
        mprog.stars = 3
        mprog.best_score = 100
        mprog.completed_at = mprog.completed_at or datetime.utcnow()
        # Module bonus XP once.
        bonus, _ = award_xp(
            student, module.xp_reward, 'module_complete', 'module',
            module.id,
            f'xp:student:{student.id}:module:{module.id}:complete')
        awarded += bonus
    else:
        mprog.state = 'in_progress'
        mprog.stars = 1 if done_topics else 0

    badges = _maybe_award_badges(student, course)
    total, level = _sync_student_counters(student)

    # What unlocked next?
    new_module_states, new_topic_states = compute_states(student, course)
    unlocked_topic = next(
        (tid for tid, s in new_topic_states.items()
         if s == 'current' and topic_states.get(tid) == 'locked'), None)
    unlocked_module = next(
        (mid for mid, s in new_module_states.items()
         if s in ('current', 'boss')
         and module_states.get(mid) == 'locked'), None)
    if unlocked_module is not None:
        unlocked = LasakModule.query.get(unlocked_module)
        if unlocked is not None and unlocked.is_boss:
            notify_student(
                student.id, 'Boss challenge available',
                f'Module {unlocked.code} ({unlocked.title}) is '
                f'unlocked — its boss challenge is ready.',
                kind='boss')

    if commit:
        db.session.commit()
    else:
        db.session.flush()
    return {
        'topicId': topic.id,
        'step': step,
        'stepsCompleted': done,
        'topicState': 'completed' if topic_complete else 'in_progress',
        'moduleId': module.id,
        'moduleState': new_module_states.get(module.id),
        'xpAwarded': awarded,
        'xpTotal': total,
        'level': level,
        'alreadyCompleted': already,
        'unlockedTopicId': unlocked_topic,
        'unlockedModuleId': unlocked_module,
        'badgesAwarded': badges,
    }


def compute_skill_scores(student):
    """Evidence-weighted skill scores (Increment 4).

    Documented formula — each component is a 0-100 average over the
    student's own evidence for that skill; the final score is the
    weighted mean of the components that HAVE evidence (weights
    renormalise), so a skill with no evidence at all scores 0:

    - activities (weight 0.45): best attempt score per activity whose
      questions are tagged with the skill (question.skill_code);
      untagged questions fall back to the activity topic's skills.
      Best-per-activity, so retries help and cannot farm by volume.
    - simulation (weight 0.20, google_ads skill only): best scored
      Google Ads simulation attempt.
    - assignments (weight 0.20): latest reviewed submission marks
      per assignment, mapped to the skills tagged on the
      assignment's module topics.
    - completion (weight 0.15): % of skill-tagged topics completed
      (the Increment 2 signal, now only one component).

    Returns [{key, label, score, evidenceCount, components, weak,
    source}]; ``weak`` = has evidence and score < 60.
    """
    from lasak_activity_models import (
        LasakActivity, LasakActivityAttempt, LasakAssignment,
        LasakAssignmentSubmission, LasakSimulationAttempt,
    )

    skills = LasakSkill.query.order_by(LasakSkill.order_index).all()
    skill_codes = {s.id: s.code for s in skills}
    topic_skill_codes = {}
    for row in LasakTopicSkill.query.all():
        code = skill_codes.get(row.skill_id)
        if code:
            topic_skill_codes.setdefault(row.topic_id, []).append(code)
    module_skill_codes = {}
    for topic in LasakTopic.query.all():
        for code in topic_skill_codes.get(topic.id, []):
            module_skill_codes.setdefault(topic.module_id,
                                          set()).add(code)

    # Component evidence buckets: code -> {component: [values]}
    buckets = {s.code: {'activities': [], 'simulation': [],
                        'assignments': [], 'completion': []}
               for s in skills}
    evidence_counts = {s.code: 0 for s in skills}

    # Activities: best attempt per activity, per tagged skill.
    attempts = LasakActivityAttempt.query.filter_by(
        student_id=student.id).all()
    if attempts:
        activity_ids = {a.activity_id for a in attempts}
        activities = {a.id: a for a in LasakActivity.query.filter(
            LasakActivity.id.in_(activity_ids)).all()}
        best = {}  # (activity_id, skill_code) -> best score
        for attempt in attempts:
            activity = activities.get(attempt.activity_id)
            if activity is None:
                continue
            codes = {q.skill_code for q in activity.questions
                     if q.skill_code}
            if not codes and activity.topic_id:
                codes = set(topic_skill_codes.get(activity.topic_id,
                                                  []))
            for code in codes:
                if code not in buckets:
                    continue
                key = (activity.id, code)
                if attempt.score_percent > best.get(key, -1):
                    best[key] = attempt.score_percent
        for (_activity_id, code), score in best.items():
            buckets[code]['activities'].append(score)
            evidence_counts[code] += 1

    # Simulation: best scored Google Ads attempt -> google_ads skill.
    sim_scores = [row.score for row in
                  LasakSimulationAttempt.query.filter_by(
                      student_id=student.id,
                      simulation='google_ads').all()
                  if row.score is not None]
    if sim_scores and 'google_ads' in buckets:
        buckets['google_ads']['simulation'].append(max(sim_scores))
        evidence_counts['google_ads'] += len(sim_scores)

    # Assignments: latest submission per assignment, only when a
    # staff review recorded marks.
    submissions = (LasakAssignmentSubmission.query
                   .filter_by(student_id=student.id)
                   .order_by(LasakAssignmentSubmission.id).all())
    latest_by_assignment = {}
    for submission in submissions:
        latest_by_assignment[submission.assignment_id] = submission
    for assignment_id, submission in latest_by_assignment.items():
        if submission.marks is None:
            continue
        assignment = LasakAssignment.query.get(assignment_id)
        if assignment is None:
            continue
        for code in module_skill_codes.get(assignment.module_id, []):
            if code in buckets:
                buckets[code]['assignments'].append(submission.marks)
                evidence_counts[code] += 1

    # Completion: % of tagged topics completed.
    completed_ids = {p.topic_id for p in LasakTopicProgress.query.filter_by(
        student_id=student.id, state='completed').all()}
    for skill in skills:
        tagged = [ts.topic_id for ts in LasakTopicSkill.query.filter_by(
            skill_id=skill.id).all()]
        if tagged and completed_ids.intersection(tagged):
            percent = 100 * len([t for t in tagged
                                 if t in completed_ids]) / len(tagged)
            buckets[skill.code]['completion'].append(percent)
            evidence_counts[skill.code] += len(
                [t for t in tagged if t in completed_ids])

    weights = {'activities': 0.45, 'simulation': 0.20,
               'assignments': 0.20, 'completion': 0.15}
    out = []
    for skill in skills:
        components = {}
        weighted_total, weight_sum = 0.0, 0.0
        for name, values in buckets[skill.code].items():
            if not values:
                continue
            average = round(sum(values) / len(values), 1)
            components[name] = {'score': average,
                                'evidence': len(values),
                                'weight': weights[name]}
            weighted_total += average * weights[name]
            weight_sum += weights[name]
        score = round(weighted_total / weight_sum) if weight_sum else 0
        evidence = evidence_counts[skill.code]
        out.append({
            'key': skill.code, 'label': skill.name, 'score': score,
            'evidenceCount': evidence, 'components': components,
            'weak': bool(evidence and score < 60),
            'source': 'evidence_weighted' if evidence else 'no_evidence',
        })
    return out


def skill_scores(student):
    """Backwards-compatible alias (dashboard/profile payloads)."""
    return compute_skill_scores(student)


def streak_days(student_id):
    dates = {row[0].date() for row in db.session.query(
        LasakXpTransaction.created_at).filter(
        LasakXpTransaction.student_id == student_id).all() if row[0]}
    if not dates:
        return 0
    today = datetime.utcnow().date()
    cursor = today if today in dates else today - timedelta(days=1)
    streak = 0
    while cursor in dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def weekly_xp(student_id):
    today = datetime.utcnow().date()
    monday = today - timedelta(days=today.weekday())
    rows = LasakXpTransaction.query.filter(
        LasakXpTransaction.student_id == student_id,
        LasakXpTransaction.created_at >= datetime(
            monday.year, monday.month, monday.day)).all()
    by_day = [0] * 7
    for row in rows:
        if row.created_at:
            idx = (row.created_at.date() - monday).days
            if 0 <= idx < 7:
                by_day[idx] += row.amount
    return [{'day': d, 'xp': by_day[i]} for i, d in
            enumerate(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'])]
