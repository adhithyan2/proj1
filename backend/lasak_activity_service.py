"""LASAK Increment 3 activity scoring + serializers (server-authoritative).

Scoring rules:
- mcq/scenario: full points for the correct option id, else 0.
- matching: partial credit = correct pairs / total pairs.
- ordering: partial credit = items in the correct position / total.
- XP is awarded only on the FIRST pass of an activity (ledger
  idempotency key per student/activity), so retries cannot farm XP.
- max_attempts: 0 = unlimited (practice); challenge/boss use 3.
  Exceeding it returns 403 from the route.
- Stars: 0 if not passed, else 1 (pass), 2 (>=80), 3 (>=90).
"""
import hashlib
from datetime import datetime

from lasak_activity_models import (
    LasakActivityAttempt, LasakAssignmentSubmission,
)
from lasak_models import (
    LasakModuleProgress, LasakSkill, LasakTopicProgress,
)
from lasak_service import award_xp, _sync_student_counters
from models import db

SIM_LABEL = 'Simulated practice data — not live advertising performance.'


def stars_for(score_percent, passed):
    if not passed:
        return 0
    if score_percent >= 90:
        return 3
    if score_percent >= 80:
        return 2
    return 1


def _skill_labels():
    return {s.code: s.name for s in LasakSkill.query.all()}


def _deterministic_shuffle(items, seed):
    """Stable shuffle so every GET returns the same order for a
    question (no reshuffle between page loads), without revealing the
    stored correct order."""
    def key(item):
        raw = f"{seed}:{item.get('id')}".encode()
        return hashlib.md5(raw).hexdigest()
    shuffled = sorted(items, key=key)
    if len(shuffled) > 1 and [i.get('id') for i in shuffled] == \
            [i.get('id') for i in items]:
        shuffled = shuffled[1:] + shuffled[:1]
    return shuffled


def question_public_dict(question):
    """Pre-submit payload. NEVER includes correct/explanation."""
    options, left, right, items = [], [], [], []
    stored = question.options or []
    if question.type == 'matching' and isinstance(stored, dict):
        left = stored.get('left') or []
        right = _deterministic_shuffle(stored.get('right') or [],
                                       f'q{question.id}r')
    elif question.type == 'ordering':
        items = _deterministic_shuffle(list(stored), f'q{question.id}o')
    else:
        options = list(stored) if isinstance(stored, list) else []
    return {
        'id': question.id, 'type': question.type,
        'prompt': question.prompt, 'options': options,
        'left': left, 'right': right, 'items': items,
        'skillCode': question.skill_code, 'points': question.points,
        'difficulty': getattr(question, 'difficulty', 'medium'),
    }


def activity_public_dict(activity, student):
    attempts = LasakActivityAttempt.query.filter_by(
        student_id=student.id, activity_id=activity.id).all()
    best = max([a.score_percent for a in attempts], default=None)
    return {
        'id': activity.id, 'kind': activity.kind,
        'moduleId': activity.module_id, 'topicId': activity.topic_id,
        'title': activity.title, 'instructions': activity.instructions,
        'passingScore': activity.passing_score,
        'xpReward': activity.xp_reward,
        'attemptsUsed': len(attempts),
        'maxAttempts': activity.max_attempts,
        'bestScore': best,
        'passed': any(a.passed for a in attempts),
        'contentStatus': activity.content_status,
        'questions': [question_public_dict(q)
                      for q in activity.questions],
    }


def _score_question(question, answer):
    """Return (fraction 0..1, is_fully_correct)."""
    correct = question.correct
    if question.type in ('mcq', 'scenario'):
        ok = isinstance(answer, str) and answer == correct
        return (1.0 if ok else 0.0), ok
    if question.type == 'matching':
        if not isinstance(answer, dict) or not isinstance(correct, dict) \
                or not correct:
            return 0.0, False
        hits = sum(1 for k, v in correct.items()
                   if answer.get(k) == v or answer.get(str(k)) == v)
        frac = hits / len(correct)
        return frac, frac == 1.0
    if question.type == 'ordering':
        if not isinstance(answer, list) or not isinstance(correct, list) \
                or not correct:
            return 0.0, False
        hits = sum(1 for i, item_id in enumerate(correct)
                   if i < len(answer) and answer[i] == item_id)
        frac = hits / len(correct)
        return frac, frac == 1.0
    return 0.0, False


def score_attempt(student, activity, answers):
    """Score, persist attempt, award first-pass XP, update mastery.
    Caller checks lock/max-attempts first. Returns attempt dict."""
    answers = answers if isinstance(answers, dict) else {}
    # JSON object keys arrive as strings; normalise to int question ids.
    by_qid = {}
    for key, value in answers.items():
        try:
            by_qid[int(key)] = value
        except (TypeError, ValueError):
            continue
    labels = _skill_labels()
    feedback, weak = [], {}
    earned_total, points_total = 0.0, 0
    for question in activity.questions:
        points = question.points or 10
        points_total += points
        frac, ok = _score_question(question, by_qid.get(question.id))
        earned = round(points * frac, 2)
        if earned == int(earned):
            earned = int(earned)
        earned_total += earned
        feedback.append({
            'questionId': question.id, 'correct': ok,
            'explanation': question.explanation,
            'pointsEarned': earned, 'points': points,
        })
        if frac < 0.7 and question.skill_code:
            weak[question.skill_code] = {
                'code': question.skill_code,
                'label': labels.get(question.skill_code,
                                    question.skill_code)}
    score = round(100 * earned_total / points_total) if points_total else 0
    passed = score >= activity.passing_score
    stars = stars_for(score, passed)

    xp_awarded = 0
    if passed:
        xp_awarded, _ = award_xp(
            student, activity.xp_reward, f'activity_{activity.kind}_pass',
            'activity', activity.id,
            f'xp:student:{student.id}:activity:{activity.id}:pass')

    attempt = LasakActivityAttempt(
        student_id=student.id, activity_id=activity.id,
        answers={str(k): v for k, v in by_qid.items()},
        score_percent=score, passed=passed, stars=stars,
        xp_awarded=xp_awarded, weak_skills=list(weak.values()),
        feedback=feedback, started_at=datetime.utcnow(),
        submitted_at=datetime.utcnow())
    db.session.add(attempt)
    db.session.flush()

    # Mastery roll-up: challenge/boss record topic best score/stars.
    # Topic completion itself still happens via the ordered steps
    # (Increment 2 contract); this only enriches score/stars.
    if activity.topic_id and activity.kind in ('challenge', 'boss'):
        prog = LasakTopicProgress.query.filter_by(
            student_id=student.id, topic_id=activity.topic_id).first()
        if not prog:
            prog = LasakTopicProgress(
                student_id=student.id, topic_id=activity.topic_id,
                state='in_progress', steps_completed=[],
                started_at=datetime.utcnow())
            db.session.add(prog)
            db.session.flush()
        if prog.best_score is None or score > prog.best_score:
            prog.best_score = score
        prog.stars = max(prog.stars or 0, stars)
        prog.attempts = (prog.attempts or 0) + 1
    if activity.kind == 'boss' and passed:
        mprog = LasakModuleProgress.query.filter_by(
            student_id=student.id, module_id=activity.module_id).first()
        if not mprog:
            mprog = LasakModuleProgress(
                student_id=student.id, module_id=activity.module_id,
                state='in_progress', started_at=datetime.utcnow())
            db.session.add(mprog)
            db.session.flush()
        if mprog.best_score is None or score > mprog.best_score:
            mprog.best_score = score
        mprog.stars = max(mprog.stars or 0, stars)
    _sync_student_counters(student)
    db.session.commit()

    attempts_used = LasakActivityAttempt.query.filter_by(
        student_id=student.id, activity_id=activity.id).count()
    best = max([a.score_percent for a in LasakActivityAttempt.query
                .filter_by(student_id=student.id,
                           activity_id=activity.id).all()],
               default=score)
    return attempt_dict(attempt, attempts_used=attempts_used, best=best)


def attempt_dict(attempt, attempts_used=None, best=None):
    data = {
        'id': attempt.id, 'activityId': attempt.activity_id,
        'studentId': attempt.student_id,
        'scorePercent': attempt.score_percent,
        'passed': bool(attempt.passed), 'stars': attempt.stars,
        'xpAwarded': attempt.xp_awarded,
        'weakSkills': attempt.weak_skills or [],
        'feedback': attempt.feedback or [],
        'submittedAt': attempt.submitted_at.isoformat()
        if attempt.submitted_at else None,
    }
    if attempts_used is not None:
        data['attemptsUsed'] = attempts_used
    if best is not None:
        data['bestScore'] = best
    return data


def weak_skills_for_student(student_id, limit=5):
    """Aggregate weak skills from recent attempts (evidence-based)."""
    counts = {}
    attempts = (LasakActivityAttempt.query
                .filter_by(student_id=student_id)
                .order_by(LasakActivityAttempt.submitted_at.desc())
                .limit(50).all())
    for attempt in attempts:
        for skill in attempt.weak_skills or []:
            code = skill.get('code')
            if code:
                entry = counts.setdefault(
                    code, {'code': code, 'label': skill.get('label', code),
                           'count': 0})
                entry['count'] += 1
    return sorted(counts.values(), key=lambda s: -s['count'])[:limit]


def latest_submission(assignment_id, student_id):
    return (LasakAssignmentSubmission.query
            .filter_by(assignment_id=assignment_id, student_id=student_id)
            .order_by(LasakAssignmentSubmission.submitted_at.desc(),
                      LasakAssignmentSubmission.id.desc()).first())


def submission_dict(submission):
    if submission is None:
        return None
    return {
        'id': submission.id, 'assignmentId': submission.assignment_id,
        'studentId': submission.student_id,
        'text': submission.text, 'url': submission.url,
        'fileName': submission.file_name,
        'fileSize': submission.file_size,
        'hasFile': bool(submission.file_path),
        'status': submission.status, 'marks': submission.marks,
        'feedback': submission.feedback,
        'reviewedBy': submission.reviewed_by,
        'submittedAt': submission.submitted_at.isoformat()
        if submission.submitted_at else None,
        'reviewedAt': submission.reviewed_at.isoformat()
        if submission.reviewed_at else None,
    }
