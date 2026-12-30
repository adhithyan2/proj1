"""LASAK EDU APIs (Increment 2). Identity comes from the JWT only —
never from URL/body student ids. Students see only their own progress;
staff/admin roles are recognised for curriculum management."""
from datetime import datetime

from flask import Blueprint, jsonify, request

from authz import current_identity, current_role, current_user_id, is_admin_role
from lasak_models import (
    TOPIC_STEPS, LasakBadge, LasakLesson, LasakModule, LasakPhase,
    LasakStudentBadge, LasakTopic, LasakTopicProgress, LasakXpTransaction,
)
from lasak_service import (
    ProgressionError, complete_step, compute_states, ensure_enrolment,
    get_course, level_for_xp, ordered_modules, skill_scores, streak_days,
    weekly_xp, xp_total,
)
from lasak_activity_models import (
    LasakAssignment, LasakTopicNote, LasakVideoProgress,
)
from lasak_activity_service import latest_submission
from models import Admin, Student, db

lasak_bp = Blueprint('lasak', __name__)

STAFF_ROLES = frozenset({'staff', 'faculty', 'college_admin'})


def _error(message, status=400):
    return jsonify({'error': message}), status


def _student_or_error():
    """Resolve the JWT student. Staff/admin tokens have no student
    progress of their own, so student endpoints reject them with 403."""
    if current_identity() is None:
        return None, _error('Authentication required', 401)
    if current_role() != 'student':
        return None, _error('Student account required', 403)
    student = Student.query.get(current_user_id())
    if not student:
        return None, _error('Student not found', 404)
    if (student.role or 'student') != 'student':
        return None, _error('Student account required', 403)
    return student, None


def _require_admin():
    if current_identity() is None:
        return _error('Authentication required', 401)
    if not is_admin_role(current_role()):
        return _error('Admin access required', 403)
    admin = Admin.query.get(current_user_id())
    if admin is not None and admin.is_active is False:
        return _error('Account is inactive', 403)
    return None


def _student_summary(student):
    total = xp_total(student.id)
    level, to_next = level_for_xp(total)
    return {
        'id': student.id, 'name': student.name, 'email': student.email,
        'avatarUrl': student.avatar_url, 'role': student.role or 'student',
        'level': level, 'xp': total, 'xpToNextLevel': to_next,
        'streakDays': streak_days(student.id),
    }


def _lesson_dict(lesson, topic, video_map):
    progress = video_map.get(lesson.id)
    return {
        'id': lesson.id, 'kind': lesson.kind, 'title': lesson.title,
        'bodyMd': lesson.body_md,
        'concept': lesson.concept or topic.description,
        'keyPoints': lesson.key_points or topic.objectives or [],
        'example': lesson.example,
        'resources': lesson.resources or [],
        'videoUrl': lesson.video_url,
        'videoProgress': ({
            'watchedSeconds': progress.watched_seconds,
            'durationSeconds': progress.duration_seconds,
            'percent': progress.percent,
            'completed': bool(progress.completed),
        } if progress else None),
    }


def _topic_dict(topic, state, prog=None, include_lessons=False,
                student=None):
    data = {
        'id': topic.id, 'slug': topic.slug, 'title': topic.title,
        'description': topic.description,
        'objectives': topic.objectives or [],
        'state': state, 'estMinutes': topic.estimated_minutes,
        'xpReward': topic.xp_reward,
        'steps': list(TOPIC_STEPS),
        'stepsCompleted': list(prog.steps_completed or []) if prog else [],
        'bestScore': prog.best_score if prog else None,
        'stars': (prog.stars or 0) if prog else 0,
        'contentStatus': topic.content_status,
        'notes': '',
    }
    if student is not None:
        note = LasakTopicNote.query.filter_by(
            student_id=student.id, topic_id=topic.id).first()
        data['notes'] = note.body if note else ''
    if include_lessons:
        video_map = {}
        if student is not None:
            video_map = {v.lesson_id: v for v in
                         LasakVideoProgress.query.filter_by(
                             student_id=student.id).all()}
        data['lessons'] = [
            _lesson_dict(lesson, topic, video_map)
            for lesson in topic.lessons if lesson.status == 'published']
    return data


def _module_dict(module, module_states, topic_states, topic_prog,
                 include_lessons=False, student=None):
    prog_topics = [t for t in module.topics if t.status == 'published']
    completed = sum(1 for t in prog_topics
                    if topic_states.get(t.id) == 'completed')
    # Stars from best scores once complete (3 >=90 avg, 2 >=70, else 1);
    # step-completion sets best_score=100, preserving Increment 2 stars.
    if prog_topics and completed == len(prog_topics):
        scores = [topic_prog[t.id].best_score for t in prog_topics
                  if topic_prog.get(t.id)
                  and topic_prog[t.id].best_score is not None]
        avg = sum(scores) / len(scores) if scores else 100
        stars = 3 if avg >= 90 else (2 if avg >= 70 else 1)
    else:
        stars = 1 if completed else 0
    return {
        'id': module.id, 'code': module.code, 'number': module.number,
        'title': module.title, 'subtitle': module.subtitle,
        'description': module.description,
        'state': module_states.get(module.id, 'locked'),
        'isBoss': bool(module.is_boss), 'stars': stars,
        'xpReward': module.xp_reward, 'passingScore': module.passing_score,
        'contentStatus': module.content_status,
        'topics': [_topic_dict(t, topic_states.get(t.id, 'locked'),
                               topic_prog.get(t.id), include_lessons,
                               student=student)
                   for t in prog_topics],
    }


def _course_or_404():
    course = get_course()
    if not course:
        return None, _error('LASAK course is not seeded yet', 404)
    return course, None


@lasak_bp.route('/course/map', methods=['GET'])
def course_map():
    student, err = _student_or_error()
    if err:
        return err
    course, err = _course_or_404()
    if err:
        return err
    ensure_enrolment(student, course)
    db.session.commit()
    module_states, topic_states = compute_states(student, course)
    topic_prog = {p.topic_id: p for p in LasakTopicProgress.query.filter_by(
        student_id=student.id).all()}
    phases = []
    for phase in course.phases:
        if phase.status != 'published':
            continue
        phases.append({
            'id': phase.id, 'order': phase.order_index + 1,
            'title': phase.title, 'subtitle': phase.subtitle,
            'modules': [_module_dict(m, module_states, topic_states,
                                     topic_prog)
                        for m in phase.modules if m.status == 'published'],
        })
    return jsonify({
        'simulated': False, 'source': 'api',
        'student': _student_summary(student),
        'course': {'id': course.id, 'slug': course.slug,
                   'title': course.title},
        'phases': phases,
    })



def _deadlines(student, module_states):
    """Upcoming assignment deadlines for unlocked modules whose latest
    submission is not approved. Seeded assignments have due_at=None
    (no invented deadlines) until staff/admin set one."""
    now = datetime.utcnow()
    out = []
    assignments = (LasakAssignment.query
                   .filter(LasakAssignment.status == 'published',
                           LasakAssignment.due_at.isnot(None),
                           LasakAssignment.due_at >= now)
                   .order_by(LasakAssignment.due_at).all())
    for assignment in assignments:
        if module_states.get(assignment.module_id) == 'locked':
            continue
        latest = latest_submission(assignment.id, student.id)
        if latest and latest.status == 'approved':
            continue
        module = assignment.module_id and LasakModule.query.get(
            assignment.module_id)
        out.append({
            'id': assignment.id, 'assignmentId': assignment.id,
            'title': assignment.title,
            'moduleId': assignment.module_id,
            'moduleCode': module.code if module else None,
            'dueAt': assignment.due_at.isoformat(),
            'status': latest.status if latest else 'not_started',
        })
    return out[:10]


@lasak_bp.route('/student/dashboard', methods=['GET'])
def student_dashboard():
    student, err = _student_or_error()
    if err:
        return err
    course, err = _course_or_404()
    if err:
        return err
    ensure_enrolment(student, course)
    db.session.commit()
    module_states, topic_states = compute_states(student, course)
    modules = ordered_modules(course)
    completed_modules = [m for m in modules
                         if module_states.get(m.id) == 'completed']
    current = next((m for m in modules
                    if module_states.get(m.id) in ('current', 'boss')), None)
    continue_learning = None
    if current:
        topic = next((t for t in current.topics
                      if topic_states.get(t.id) == 'current'), None)
        continue_learning = {
            'moduleId': current.id, 'moduleCode': current.code,
            'topicId': topic.id if topic else None,
            'title': current.title, 'subtitle': current.subtitle,
            'state': module_states.get(current.id),
        }
    skills = skill_scores(student)
    weak = sorted([s for s in skills if s['evidenceCount'] > 0],
                  key=lambda s: s['score'])[:2]
    for skill in weak:
        skill['tip'] = f"Practise more {skill['label']} topics to raise this score."
    earned_ids = {sb.badge_id for sb in LasakStudentBadge.query.filter_by(
        student_id=student.id).all()}
    badges = [{'id': b.id, 'code': b.code, 'label': b.name, 'icon': b.icon,
               'earned': b.id in earned_ids}
              for b in LasakBadge.query.order_by(LasakBadge.order_index).all()]
    activity = []
    for txn in (LasakXpTransaction.query.filter_by(student_id=student.id)
                .order_by(LasakXpTransaction.created_at.desc())
                .limit(10).all()):
        activity.append({
            'id': txn.id,
            'label': txn.reason_code.replace('_', ' ').title(),
            'xp': txn.amount,
            'when': txn.created_at.isoformat() if txn.created_at else None,
        })
    percent = round(100 * len(completed_modules) / len(modules)) if modules else 0
    return jsonify({
        'simulated': False, 'source': 'api',
        'student': _student_summary(student),
        'courseProgress': {
            'percent': percent,
            'completedModules': len(completed_modules),
            'totalModules': len(modules),
            'currentModuleId': current.id if current else None,
        },
        'skills': skills,
        'continueLearning': continue_learning,
        'recentActivity': activity,
        'deadlines': _deadlines(student, module_states),
        'weakSkills': weak,
        'badges': badges,
        'weeklyXp': weekly_xp(student.id),
    })


@lasak_bp.route('/student/progress', methods=['GET'])
def student_progress():
    student, err = _student_or_error()
    if err:
        return err
    course, err = _course_or_404()
    if err:
        return err
    module_states, topic_states = compute_states(student, course)
    return jsonify({
        'simulated': False, 'source': 'api',
        'student': _student_summary(student),
        'modules': [{'moduleId': mid, 'state': state}
                    for mid, state in sorted(module_states.items())],
        'topics': [{'topicId': tid, 'state': state}
                   for tid, state in sorted(topic_states.items())],
    })


@lasak_bp.route('/student/settings', methods=['PATCH'])
def student_settings():
    student, err = _student_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    if 'leaderboard_opt_in' in data:
        student.leaderboard_opt_in = bool(data['leaderboard_opt_in'])
    db.session.commit()
    return jsonify({'leaderboardOptIn': bool(student.leaderboard_opt_in)})


@lasak_bp.route('/modules/<int:module_id>', methods=['GET'])
def module_detail(module_id):
    student, err = _student_or_error()
    if err:
        return err
    module = LasakModule.query.get(module_id)
    if not module or module.status != 'published':
        return _error('Module not found', 404)
    course = module.phase.course
    module_states, topic_states = compute_states(student, course)
    if module_states.get(module.id) == 'locked':
        return _error('Module is locked. Complete the previous module first.',
                      403)
    topic_prog = {p.topic_id: p for p in LasakTopicProgress.query.filter_by(
        student_id=student.id).all()}
    return jsonify({
        'simulated': False, 'source': 'api',
        'student': _student_summary(student),
        'phase': {'id': module.phase.id, 'title': module.phase.title},
        'module': _module_dict(module, module_states, topic_states,
                               topic_prog, include_lessons=True,
                               student=student),
    })


@lasak_bp.route('/topics/<int:topic_id>', methods=['GET'])
def topic_detail(topic_id):
    student, err = _student_or_error()
    if err:
        return err
    topic = LasakTopic.query.get(topic_id)
    if not topic or topic.status != 'published':
        return _error('Topic not found', 404)
    course = topic.module.phase.course
    _, topic_states = compute_states(student, course)
    if topic_states.get(topic.id) == 'locked':
        return _error('Topic is locked.', 403)
    prog = LasakTopicProgress.query.filter_by(student_id=student.id,
                                              topic_id=topic.id).first()
    return jsonify({
        'simulated': False, 'source': 'api',
        'module': {'id': topic.module.id, 'code': topic.module.code,
                   'title': topic.module.title},
        'topic': _topic_dict(topic, topic_states.get(topic.id), prog,
                             include_lessons=True, student=student),
    })


@lasak_bp.route('/topics/<int:topic_id>/steps/<step>/complete',
                methods=['POST'])
def complete_topic_step(topic_id, step):
    student, err = _student_or_error()
    if err:
        return err
    topic = LasakTopic.query.get(topic_id)
    if not topic or topic.status != 'published':
        return _error('Topic not found', 404)
    # Body student_id is deliberately ignored: JWT identity only.
    try:
        result = complete_step(student, topic, step)
    except ProgressionError as exc:
        db.session.rollback()
        return _error(str(exc), exc.status)
    result['simulated'] = False
    try:
        from lasak_analytics import record_event
        record_event(student.id, 'lesson_completed', 'topic', topic.id,
                     {'module_id': topic.module_id, 'topic_id': topic.id,
                      'step': step})
        if result.get('moduleCompleted') or result.get('module_completed'):
            record_event(student.id, 'module_completed', 'module',
                         topic.module_id, {'module_id': topic.module_id})
    except Exception:
        pass
    return jsonify(result)


@lasak_bp.route('/leaderboard', methods=['GET'])
def leaderboard():
    student, err = _student_or_error()
    if err:
        return err
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(50, max(1, int(request.args.get('per_page', 20))))
    except ValueError:
        return _error('Invalid pagination', 400)
    query = Student.query.filter_by(leaderboard_opt_in=True)
    if request.args.get('scope') == 'cohort' and student.college_id:
        query = query.filter_by(college_id=student.college_id)
    rows = []
    for peer in query.all():
        rows.append({'name': peer.name, 'xp': xp_total(peer.id),
                     'isYou': peer.id == student.id})
    rows.sort(key=lambda r: (-r['xp'], r['name'].lower()))
    total = len(rows)
    start = (page - 1) * per_page
    page_rows = rows[start:start + per_page]
    for i, row in enumerate(page_rows):
        row['rank'] = start + i + 1
    return jsonify({'simulated': False, 'source': 'api',
                    'leaderboard': page_rows, 'page': page,
                    'perPage': per_page, 'total': total,
                    'optedIn': bool(student.leaderboard_opt_in)})


# ------------------------------------------------- admin curriculum CRUD
@lasak_bp.route('/admin/modules', methods=['GET'])
def admin_list_modules():
    err = _require_admin()
    if err:
        return err
    modules = LasakModule.query.order_by(LasakModule.number).all()
    return jsonify({'modules': [{
        'id': m.id, 'number': m.number, 'code': m.code, 'title': m.title,
        'subtitle': m.subtitle, 'status': m.status,
        'contentStatus': m.content_status, 'isBoss': bool(m.is_boss),
        'xpReward': m.xp_reward, 'phaseId': m.phase_id,
        'passingScore': m.passing_score,
        'topicCount': len(m.topics),
    } for m in modules]})


@lasak_bp.route('/admin/modules', methods=['POST'])
def admin_create_module():
    err = _require_admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    phase = LasakPhase.query.get(data.get('phase_id') or 0)
    if not phase:
        return _error('phase_id is required and must exist', 400)
    title = (data.get('title') or '').strip()
    number = data.get('number')
    if not title or not isinstance(number, int):
        return _error('title and integer number are required', 400)
    if LasakModule.query.filter_by(phase_id=phase.id,
                                   number=number).first():
        return _error('Module number already exists in this phase', 409)
    module = LasakModule(
        phase_id=phase.id, number=number, code=f'{number:02d}',
        title=title, subtitle=(data.get('subtitle') or '').strip() or None,
        description=data.get('description'), order_index=number,
        xp_reward=int(data.get('xp_reward') or 0),
        is_boss=bool(data.get('is_boss')),
        status=data.get('status') if data.get('status') in
        ('draft', 'published') else 'draft',
        content_status='draft')
    db.session.add(module)
    db.session.commit()
    return jsonify({'id': module.id, 'title': module.title}), 201


@lasak_bp.route('/admin/modules/<int:module_id>', methods=['PATCH'])
def admin_update_module(module_id):
    err = _require_admin()
    if err:
        return err
    module = LasakModule.query.get(module_id)
    if not module:
        return _error('Module not found', 404)
    data = request.get_json(silent=True) or {}
    for field, attr in (('title', 'title'), ('subtitle', 'subtitle'),
                        ('description', 'description')):
        if field in data:
            setattr(module, attr, data[field])
    if data.get('status') in ('draft', 'published'):
        module.status = data['status']
    if data.get('content_status') in ('draft', 'verified'):
        module.content_status = data['content_status']
    if 'xp_reward' in data:
        module.xp_reward = int(data['xp_reward'])
    if 'is_boss' in data:
        module.is_boss = bool(data['is_boss'])
    # Passing score is configurable per module (default 70; the Stitch
    # mock showed 80 for boss screens — 70 is the platform default).
    passing = data.get('passing_score', data.get('passingScore'))
    if passing is not None:
        try:
            passing = int(passing)
        except (TypeError, ValueError):
            return _error('passing_score must be an integer 0-100', 400)
        if not 0 <= passing <= 100:
            return _error('passing_score must be an integer 0-100', 400)
        module.passing_score = passing
    module.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'id': module.id, 'title': module.title,
                    'status': module.status,
                    'passingScore': module.passing_score})


@lasak_bp.route('/admin/topics', methods=['POST'])
def admin_create_topic():
    err = _require_admin()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    module = LasakModule.query.get(data.get('module_id') or 0)
    title = (data.get('title') or '').strip()
    if not module or not title:
        return _error('module_id and title are required', 400)
    from lasak_service import _slug
    slug = _slug(title)
    if LasakTopic.query.filter_by(module_id=module.id, slug=slug).first():
        return _error('Topic already exists in this module', 409)
    order = max([t.order_index for t in module.topics], default=-1) + 1
    topic = LasakTopic(module_id=module.id, slug=slug, title=title,
                       order_index=order,
                       description=data.get('description'),
                       objectives=data.get('objectives') or [],
                       estimated_minutes=int(data.get('estimated_minutes') or 30),
                       xp_reward=int(data.get('xp_reward') or 50),
                       status='draft', content_status='draft')
    db.session.add(topic)
    db.session.commit()
    return jsonify({'id': topic.id, 'title': topic.title}), 201


@lasak_bp.route('/admin/topics/<int:topic_id>', methods=['PATCH'])
def admin_update_topic(topic_id):
    err = _require_admin()
    if err:
        return err
    topic = LasakTopic.query.get(topic_id)
    if not topic:
        return _error('Topic not found', 404)
    data = request.get_json(silent=True) or {}
    for field in ('title', 'description'):
        if field in data:
            setattr(topic, field, data[field])
    if data.get('status') in ('draft', 'published'):
        topic.status = data['status']
    if data.get('content_status') in ('draft', 'verified'):
        topic.content_status = data['content_status']
    if 'objectives' in data:
        topic.objectives = data['objectives']
    topic.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'id': topic.id, 'title': topic.title,
                    'status': topic.status})
