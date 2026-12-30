"""LASAK Increment 7 APIs: curriculum search, topic bookmarks,
student dashboard insights.

Identity comes from the JWT only. Search is available to students,
staff (staff/faculty/college_admin) and platform admins and only
ever returns published curriculum content (module/topic/lesson
titles and lesson concept/body/key points) -- never activity
questions, answers, or explanations. Bookmarks and insights are
student-only and always scoped to the authenticated student; a
client-supplied student id is never honoured. Errors use the
existing shape: ``{'error': message}`` + status.

Contracts:
- ``GET /search?q=`` -> ``{results: [{type, moduleNumber,
  moduleTitle, topicId, topicTitle, lessonKind, title, snippet,
  path}]}`` (limit 30). ``q`` shorter than 2 characters is a 400
  with ``results: []`` so the frontend can render an empty state.
- ``GET /bookmarks`` / ``POST /bookmarks {topicId}`` /
  ``DELETE /bookmarks/<topicId>`` -> ``{bookmarks: [{id, topicId,
  topicTitle, moduleNumber, moduleTitle, createdAt, path}]}``.
  POST is idempotent (201 first time, 200 when already bookmarked)
  and also returns the single ``bookmark``; DELETE is 200, or 404
  when the student has no such bookmark.
- ``GET /student/insights`` -> ``{continueLearning, 
  weakSkillRecommendations, streakCalendar, achievementHistory}``
  (see handler docstring).
"""
import re
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from authz import (
    STAFF_ROLES, current_identity, current_role, current_user_id,
    is_admin_role,
)
from lasak_activity_models import (
    LasakActivity, LasakActivityAttempt, LasakActivityQuestion,
)
from lasak_activity_service import weak_skills_for_student
from lasak_increment7_models import LasakBookmark
from lasak_models import (
    TOPIC_STEPS, LasakBadge, LasakLesson, LasakModule,
    LasakModuleProgress, LasakPhase, LasakSkill, LasakStudentBadge,
    LasakTopic, LasakTopicProgress, LasakTopicSkill, LasakXpTransaction,
)
from lasak_service import (
    compute_states, ensure_enrolment, get_course, ordered_modules,
    skill_scores,
)
from models import Admin, Student, db

lasak_increment7_bp = Blueprint('lasak_increment7', __name__)

SEARCH_LIMIT = 30
SEARCH_MIN_LENGTH = 2
SEARCH_MAX_LENGTH = 100
STREAK_DAYS = 28
ACHIEVEMENT_LIMIT = 30
RECOMMENDATION_LIMIT = 5


def _error(message, status=400, **extra):
    payload = {'error': message}
    payload.update(extra)
    return jsonify(payload), status


def _iso(value):
    return value.isoformat() if value else None


def _student_or_error():
    """Authenticated, active student (JWT identity only)."""
    if current_identity() is None:
        return None, _error('Authentication required', 401)
    if current_role() != 'student':
        return None, _error('Student account required', 403)
    student = Student.query.get(current_user_id())
    if not student or (student.role or 'student') != 'student':
        return None, _error('Student not found', 404)
    if (student.status or 'active') != 'active':
        return None, _error('Account is inactive', 403)
    return student, None


def _searcher_or_error():
    """Student, staff, or platform admin may search the curriculum."""
    if current_identity() is None:
        return _error('Authentication required', 401)
    role = current_role()
    if role == 'student':
        _student, err = _student_or_error()
        return err
    if role in STAFF_ROLES:
        admin = Admin.query.get(current_user_id())
        if not admin:
            return _error('Staff account not found', 403)
        if admin.is_active is False:
            return _error('Account is inactive', 403)
        return None
    if is_admin_role(role):
        admin = Admin.query.get(current_user_id())
        if admin is not None and admin.is_active is False:
            return _error('Account is inactive', 403)
        return None
    return _error('You do not have permission for this action', 403)


def _topic_path(module_id, topic_id=None, step=None):
    path = f'/learn/{module_id}'
    params = []
    if topic_id is not None:
        params.append(f'topicId={topic_id}')
    if step:
        params.append(f'step={step}')
    if params:
        path += '?' + '&'.join(params)
    return path


# ------------------------------------------------------------------ search
def _like_pattern(term):
    escaped = (term.replace('\\', '\\\\').replace('%', '\\%')
               .replace('_', '\\_'))
    return f'%{escaped}%'


def _clean_text(text):
    if not text:
        return ''
    # Strip light markdown so snippets read as plain text.
    text = re.sub(r'[*_`#>]+', '', str(text))
    return re.sub(r'\s+', ' ', text).strip()


def _snippet(term, *texts):
    """Short plain-text excerpt around the first match of ``term``,
    falling back to the start of the first non-empty text."""
    lowered = term.lower()
    fallback = ''
    for text in texts:
        cleaned = _clean_text(text)
        if not cleaned:
            continue
        if not fallback:
            fallback = cleaned
        idx = cleaned.lower().find(lowered)
        if idx >= 0:
            start = max(0, idx - 60)
            end = min(len(cleaned), idx + len(term) + 100)
            excerpt = cleaned[start:end].strip()
            if start > 0:
                excerpt = '…' + excerpt
            if end < len(cleaned):
                excerpt = excerpt + '…'
            return excerpt
    return fallback[:160] + ('…' if len(fallback) > 160 else '')


def _match_score(term, title, *texts):
    """Ranking: exact title > title prefix > title contains > body."""
    lowered = term.lower()
    title_l = (title or '').lower()
    if title_l == lowered:
        return 100
    if title_l.startswith(lowered):
        return 80
    if lowered in title_l:
        return 60
    for text in texts:
        if text and lowered in str(text).lower():
            return 30
    return 0


@lasak_increment7_bp.route('/search', methods=['GET'])
def search_curriculum():
    err = _searcher_or_error()
    if err:
        return err
    term = (request.args.get('q') or '').strip()[:SEARCH_MAX_LENGTH]
    if len(term) < SEARCH_MIN_LENGTH:
        return _error(
            f'q must be at least {SEARCH_MIN_LENGTH} characters', 400,
            results=[])
    pattern = _like_pattern(term)
    scored = []  # (score, module_number, type_order, order, payload)

    modules = (LasakModule.query.join(LasakPhase)
               .filter(LasakModule.status == 'published',
                       LasakPhase.status == 'published',
                       or_(LasakModule.title.ilike(pattern, escape='\\'),
                           LasakModule.subtitle.ilike(pattern,
                                                      escape='\\'),
                           LasakModule.description.ilike(pattern,
                                                         escape='\\')))
               .all())
    for module in modules:
        score = _match_score(term, module.title, module.subtitle,
                             module.description)
        scored.append((score, module.number, 0, module.order_index, {
            'type': 'module',
            'moduleNumber': module.number,
            'moduleTitle': module.title,
            'topicId': None,
            'topicTitle': None,
            'lessonKind': None,
            'title': module.title,
            'snippet': _snippet(term, module.description,
                                module.subtitle, module.title),
            'path': _topic_path(module.id),
        }))

    topics = (LasakTopic.query.join(LasakModule)
              .join(LasakPhase, LasakModule.phase_id == LasakPhase.id)
              .filter(LasakTopic.status == 'published',
                      LasakModule.status == 'published',
                      LasakPhase.status == 'published',
                      or_(LasakTopic.title.ilike(pattern, escape='\\'),
                          LasakTopic.description.ilike(pattern,
                                                       escape='\\')))
              .all())
    for topic in topics:
        module = topic.module
        score = _match_score(term, topic.title, topic.description)
        scored.append((score, module.number, 1, topic.order_index, {
            'type': 'topic',
            'moduleNumber': module.number,
            'moduleTitle': module.title,
            'topicId': topic.id,
            'topicTitle': topic.title,
            'lessonKind': None,
            'title': topic.title,
            'snippet': _snippet(term, topic.description, topic.title),
            'path': _topic_path(module.id, topic.id),
        }))

    # Lesson concept/body/key_points are student-visible lesson text.
    # Activity questions/answers are never searched or returned.
    lessons = (LasakLesson.query.join(LasakTopic)
               .join(LasakModule,
                     LasakTopic.module_id == LasakModule.id)
               .join(LasakPhase,
                     LasakModule.phase_id == LasakPhase.id)
               .filter(LasakLesson.status == 'published',
                       LasakTopic.status == 'published',
                       LasakModule.status == 'published',
                       LasakPhase.status == 'published',
                       or_(LasakLesson.title.ilike(pattern, escape='\\'),
                           LasakLesson.concept.ilike(pattern,
                                                     escape='\\'),
                           LasakLesson.body_md.ilike(pattern,
                                                     escape='\\'),
                           LasakLesson.example.ilike(pattern,
                                                     escape='\\')))
               .all())
    seen_lesson_ids = set()
    for lesson in lessons:
        seen_lesson_ids.add(lesson.id)
        topic = lesson.topic
        module = topic.module
        key_points_text = ' '.join(
            str(point) for point in (lesson.key_points or []))
        score = _match_score(term, lesson.title, lesson.concept,
                             lesson.body_md, key_points_text,
                             lesson.example)
        scored.append((score, module.number, 2, lesson.order_index, {
            'type': 'lesson',
            'moduleNumber': module.number,
            'moduleTitle': module.title,
            'topicId': topic.id,
            'topicTitle': topic.title,
            'lessonKind': lesson.kind,
            'title': lesson.title,
            'snippet': _snippet(term, lesson.concept, lesson.body_md,
                                key_points_text, lesson.example,
                                lesson.title),
            'path': _topic_path(module.id, topic.id, lesson.kind),
        }))

    # key_points is JSON, so it cannot be ilike-matched portably;
    # scan published lessons' key points in Python for matches the
    # SQL pass above could not see.
    lowered = term.lower()
    extra = (LasakLesson.query.join(LasakTopic)
             .join(LasakModule, LasakTopic.module_id == LasakModule.id)
             .join(LasakPhase, LasakModule.phase_id == LasakPhase.id)
             .filter(LasakLesson.status == 'published',
                     LasakTopic.status == 'published',
                     LasakModule.status == 'published',
                     LasakPhase.status == 'published')
             .all())
    for lesson in extra:
        if lesson.id in seen_lesson_ids:
            continue
        key_points_text = ' '.join(
            str(point) for point in (lesson.key_points or []))
        if lowered not in key_points_text.lower():
            continue
        topic = lesson.topic
        module = topic.module
        scored.append((30, module.number, 2, lesson.order_index, {
            'type': 'lesson',
            'moduleNumber': module.number,
            'moduleTitle': module.title,
            'topicId': topic.id,
            'topicTitle': topic.title,
            'lessonKind': lesson.kind,
            'title': lesson.title,
            'snippet': _snippet(term, key_points_text, lesson.concept),
            'path': _topic_path(module.id, topic.id, lesson.kind),
        }))

    scored.sort(key=lambda item: (-item[0], item[1], item[2], item[3]))
    return jsonify({
        'results': [item[4] for item in scored[:SEARCH_LIMIT]],
    })


# --------------------------------------------------------------- bookmarks
def _bookmark_dict(bookmark):
    topic = bookmark.topic
    module = topic.module if topic else None
    return {
        'id': bookmark.id,
        'topicId': bookmark.topic_id,
        'topicTitle': topic.title if topic else None,
        'moduleNumber': module.number if module else None,
        'moduleTitle': module.title if module else None,
        'createdAt': _iso(bookmark.created_at),
        'path': _topic_path(module.id, topic.id)
        if module and topic else None,
    }


def _bookmarks_payload(student):
    rows = (LasakBookmark.query.join(LasakTopic)
            .join(LasakModule, LasakTopic.module_id == LasakModule.id)
            .filter(LasakBookmark.student_id == student.id,
                    LasakTopic.status == 'published',
                    LasakModule.status == 'published')
            .order_by(LasakBookmark.created_at.desc(),
                      LasakBookmark.id.desc())
            .all())
    return [_bookmark_dict(row) for row in rows]


@lasak_increment7_bp.route('/bookmarks', methods=['GET'])
def list_bookmarks():
    student, err = _student_or_error()
    if err:
        return err
    return jsonify({'bookmarks': _bookmarks_payload(student)})


@lasak_increment7_bp.route('/bookmarks', methods=['POST'])
def create_bookmark():
    student, err = _student_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    topic_id = data.get('topicId', data.get('topic_id'))
    if isinstance(topic_id, bool):
        topic_id = None
    try:
        topic_id = int(topic_id) if topic_id is not None else None
    except (TypeError, ValueError):
        topic_id = None
    if topic_id is None:
        return _error('topicId is required', 400)
    topic = LasakTopic.query.get(topic_id)
    if (not topic or topic.status != 'published'
            or topic.module.status != 'published'):
        return _error('Topic not found', 404)
    existing = LasakBookmark.query.filter_by(
        student_id=student.id, topic_id=topic.id).first()
    if existing:
        return jsonify({'bookmark': _bookmark_dict(existing),
                        'bookmarks': _bookmarks_payload(student)}), 200
    bookmark = LasakBookmark(student_id=student.id, topic_id=topic.id)
    db.session.add(bookmark)
    try:
        db.session.commit()
    except IntegrityError:  # concurrent duplicate: idempotent
        db.session.rollback()
        bookmark = LasakBookmark.query.filter_by(
            student_id=student.id, topic_id=topic.id).first()
        return jsonify({'bookmark': _bookmark_dict(bookmark),
                        'bookmarks': _bookmarks_payload(student)}), 200
    return jsonify({'bookmark': _bookmark_dict(bookmark),
                    'bookmarks': _bookmarks_payload(student)}), 201


@lasak_increment7_bp.route('/bookmarks/<int:topic_id>',
                           methods=['DELETE'])
def delete_bookmark(topic_id):
    student, err = _student_or_error()
    if err:
        return err
    bookmark = LasakBookmark.query.filter_by(
        student_id=student.id, topic_id=topic_id).first()
    if not bookmark:
        return _error('Bookmark not found', 404)
    db.session.delete(bookmark)
    db.session.commit()
    return jsonify({'deleted': True, 'topicId': topic_id,
                    'bookmarks': _bookmarks_payload(student)})


# ---------------------------------------------------------------- insights
def _continue_learning(student, course):
    """First current topic + its next incomplete step, or None when
    every published module is completed (or no course is seeded)."""
    if not course:
        return None
    _module_states, topic_states = compute_states(student, course)
    progress = {p.topic_id: p for p in LasakTopicProgress.query.filter_by(
        student_id=student.id).all()}
    for module in ordered_modules(course):
        for topic in module.topics:
            if topic.status != 'published':
                continue
            if topic_states.get(topic.id) != 'current':
                continue
            done = list(progress[topic.id].steps_completed or []) \
                if topic.id in progress else []
            step = next((s for s in TOPIC_STEPS if s not in done),
                        TOPIC_STEPS[-1])
            return {
                'moduleId': module.id,
                'moduleNumber': module.number,
                'moduleTitle': module.title,
                'topicId': topic.id,
                'topicTitle': topic.title,
                'step': step,
                'path': _topic_path(module.id, topic.id, step),
            }
    return None


def _activity_path(activity):
    if activity.kind == 'boss':
        return f'/boss/{activity.module_id}?activityId={activity.id}'
    path = f'/{activity.kind}/{activity.id}'
    params = []
    if activity.topic_id:
        params.append(f'topicId={activity.topic_id}')
    params.append(f'moduleId={activity.module_id}')
    return path + '?' + '&'.join(params)


def _weak_skill_recommendations(student, course):
    """Recommend a published practice activity per weak skill.

    Weak skills come from scored activity attempts
    (``weak_skills_for_student``) merged with evidence-weighted skill
    scores flagged weak. The recommended activity is the earliest
    published practice (then challenge/boss) activity in an unlocked
    module whose questions are tagged with the skill, falling back
    to activities on topics tagged with the skill. Skills with no
    recommendable activity are omitted.
    """
    weak = {}  # code -> label, insertion ordered by evidence strength
    for entry in weak_skills_for_student(student.id,
                                         limit=RECOMMENDATION_LIMIT):
        if entry.get('code'):
            weak[entry['code']] = entry.get('label') or entry['code']
    try:
        scores = skill_scores(student)
    except Exception:
        db.session.rollback()
        scores = []
    for entry in sorted((s for s in scores if s.get('weak')),
                        key=lambda s: s.get('score', 0)):
        weak.setdefault(entry['key'], entry.get('label') or entry['key'])
    if not weak:
        return []

    module_states = {}
    if course:
        module_states, _topics = compute_states(student, course)
    modules = {m.id: m for m in LasakModule.query.filter_by(
        status='published').all()}
    activities = [a for a in LasakActivity.query.filter_by(
        status='published').all() if a.module_id in modules]
    # Earliest unlocked module first; practice before challenge/boss.
    kind_order = {'practice': 0, 'challenge': 1, 'boss': 2}
    activities.sort(key=lambda a: (
        module_states.get(a.module_id) == 'locked',
        modules[a.module_id].number,
        kind_order.get(a.kind, 3), a.id))

    question_skills = {}
    for question in LasakActivityQuestion.query.filter(
            LasakActivityQuestion.skill_code.isnot(None)).all():
        question_skills.setdefault(question.activity_id, set()).add(
            question.skill_code)
    skill_ids = {s.code: s.id for s in LasakSkill.query.all()}
    topic_skills = {}
    for row in LasakTopicSkill.query.all():
        topic_skills.setdefault(row.topic_id, set()).add(row.skill_id)

    recommendations = []
    used_activity_ids = set()
    for code, label in weak.items():
        if len(recommendations) >= RECOMMENDATION_LIMIT:
            break
        skill_id = skill_ids.get(code)
        candidates = [
            a for a in activities
            if a.id not in used_activity_ids
            and (code in question_skills.get(a.id, set())
                 or (skill_id is not None and a.topic_id
                     and skill_id in topic_skills.get(a.topic_id,
                                                      set())))]
        if not candidates:
            continue
        # Prefer a question-tagged activity over a topic-tagged one
        # at the same unlock/module position.
        candidates.sort(key=lambda a: (
            module_states.get(a.module_id) == 'locked',
            code not in question_skills.get(a.id, set()),
            modules[a.module_id].number,
            kind_order.get(a.kind, 3), a.id))
        activity = candidates[0]
        used_activity_ids.add(activity.id)
        recommendations.append({
            'skillCode': code,
            'label': label,
            'activityId': activity.id,
            'activityTitle': activity.title,
            'moduleNumber': modules[activity.module_id].number,
            'path': _activity_path(activity),
            'reason': (f'Recent attempts show {label} needs practice; '
                       f'try this {activity.kind} activity.'),
        })
    return recommendations


def _streak_calendar(student):
    """Last 28 days (UTC, oldest first): XP earned per day and
    whether the student was active (XP transaction or submitted
    activity attempt) that day."""
    today = datetime.utcnow().date()
    start = today - timedelta(days=STREAK_DAYS - 1)
    start_dt = datetime(start.year, start.month, start.day)
    xp_by_day = {}
    for txn in LasakXpTransaction.query.filter(
            LasakXpTransaction.student_id == student.id,
            LasakXpTransaction.created_at >= start_dt).all():
        if txn.created_at:
            day = txn.created_at.date()
            xp_by_day[day] = xp_by_day.get(day, 0) + (txn.amount or 0)
    active_days = set(xp_by_day)
    for attempt in LasakActivityAttempt.query.filter(
            LasakActivityAttempt.student_id == student.id,
            LasakActivityAttempt.submitted_at >= start_dt).all():
        if attempt.submitted_at:
            active_days.add(attempt.submitted_at.date())
    calendar = []
    for offset in range(STREAK_DAYS):
        day = start + timedelta(days=offset)
        calendar.append({
            'date': day.isoformat(),
            'active': day in active_days,
            'xp': xp_by_day.get(day, 0),
        })
    return calendar


def _achievement_history(student):
    """Badges + XP ledger entries + module completions, newest
    first, capped at 30. ``xp`` is the ledger amount where one
    exists (badge/module awards are also ledger rows, so those
    events appear both as their own entry and as an XP entry)."""
    entries = []
    badge_xp = {}
    module_xp = {}
    txns = (LasakXpTransaction.query.filter_by(student_id=student.id)
            .order_by(LasakXpTransaction.created_at.desc(),
                      LasakXpTransaction.id.desc()).all())
    for txn in txns:
        if txn.reason_code == 'badge_earned' and txn.source_id:
            badge_xp.setdefault(txn.source_id, txn.amount or 0)
        if txn.reason_code == 'module_complete' and txn.source_id:
            module_xp.setdefault(txn.source_id, txn.amount or 0)
        entries.append({
            'type': 'xp',
            'title': (txn.reason_code or 'XP earned')
                     .replace('_', ' ').strip().title(),
            'detail': f'+{txn.amount} XP' if (txn.amount or 0) >= 0
                      else f'{txn.amount} XP',
            'at': _iso(txn.created_at),
            'xp': txn.amount or 0,
            '_sort': txn.created_at or datetime.min,
        })
    badges = {b.id: b for b in LasakBadge.query.all()}
    for row in LasakStudentBadge.query.filter_by(
            student_id=student.id).all():
        badge = badges.get(row.badge_id)
        if not badge:
            continue
        entries.append({
            'type': 'badge',
            'title': badge.name,
            'detail': badge.description or 'Badge earned',
            'at': _iso(row.awarded_at),
            'xp': badge_xp.get(badge.id, 0),
            '_sort': row.awarded_at or datetime.min,
        })
    modules = {m.id: m for m in LasakModule.query.all()}
    for row in LasakModuleProgress.query.filter_by(
            student_id=student.id, state='completed').all():
        module = modules.get(row.module_id)
        if not module:
            continue
        at = row.completed_at or row.updated_at
        entries.append({
            'type': 'module_complete',
            'title': f'Module {module.code} completed',
            'detail': module.title,
            'at': _iso(at),
            'xp': module_xp.get(module.id, 0),
            '_sort': at or datetime.min,
        })
    entries.sort(key=lambda entry: entry['_sort'], reverse=True)
    history = entries[:ACHIEVEMENT_LIMIT]
    for entry in history:
        entry.pop('_sort', None)
    return history


@lasak_increment7_bp.route('/student/insights', methods=['GET'])
def student_insights():
    """Dashboard enrichment for the authenticated student:
    ``{continueLearning: {moduleNumber, topicId, topicTitle, step,
    path} | null, weakSkillRecommendations: [{skillCode, label,
    activityId, activityTitle, moduleNumber, path, reason}],
    streakCalendar: [{date, active, xp}] (last 28 days),
    achievementHistory: [{type, title, detail, at, xp}] (newest
    first, limit 30)}``."""
    student, err = _student_or_error()
    if err:
        return err
    course = get_course()
    if course:
        ensure_enrolment(student, course)
        db.session.commit()
    return jsonify({
        'continueLearning': _continue_learning(student, course),
        'weakSkillRecommendations': _weak_skill_recommendations(
            student, course),
        'streakCalendar': _streak_calendar(student),
        'achievementHistory': _achievement_history(student),
    })
