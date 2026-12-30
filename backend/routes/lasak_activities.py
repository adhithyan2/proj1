"""LASAK Increment 3 APIs: lessons notes/video, practice/challenge
scoring, assignments + staff review, notifications, Google Ads
simulation persistence, boss endpoint.

Identity comes from the JWT only. Students act only on their own data;
staff (staff/faculty/college_admin Admin rows) act only on assigned
students; platform admins (admin/superadmin) act on all.

Boss passing score: module.passing_score, default 70 and configurable
via admin PATCH. (The Stitch mock showed 80 on boss screens; 70 is the
platform default — set 80 per module if the trainer decides so.)

The Google Ads simulation engine (backend/google_ads_sim.py) is owned
by a parallel workstream and imported lazily: if it is absent, sim
endpoints return 503 with a clear error instead of breaking the app.
Expected engine API: ENGINE_VERSION, get_scenario(),
simulate_campaign(config), score_campaign(config, result=None,
passing_score=70), fixture_config(name).
"""
import json
import os
import uuid
from datetime import datetime
from urllib.parse import urlparse

from flask import Blueprint, current_app, jsonify, request

from authz import (
    ADMIN_ROLES, STAFF_ROLES, current_identity, current_role,
    current_user_id, is_admin_role,
)
from lasak_activity_models import (
    LasakActivity, LasakActivityAttempt, LasakAssignment,
    LasakAssignmentSubmission, LasakSimulationAttempt,
    LasakStaffStudentAssignment, LasakSubmissionReview, LasakTopicNote,
    LasakVideoProgress,
)
from lasak_activity_service import (
    SIM_LABEL, activity_public_dict, attempt_dict, latest_submission,
    score_attempt, submission_dict, weak_skills_for_student,
)
from lasak_models import (
    LasakLesson, LasakModule, LasakTopic, LasakTopicProgress,
)
from lasak_service import (
    award_xp, compute_states, ensure_enrolment, get_course,
    level_for_xp, ordered_modules, skill_scores, xp_total,
    _sync_student_counters,
)
from models import Admin, Notification, Student, db

lasak_activities_bp = Blueprint('lasak_activities', __name__)

ALLOWED_UPLOAD_EXTS = {'pdf', 'png', 'jpg', 'jpeg', 'docx', 'txt', 'md',
                       'zip'}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
SIM_XP = 150
SIM_BOSS_XP = 300


def _error(message, status=400):
    return jsonify({'error': message}), status


def _student_or_error():
    if current_identity() is None:
        return None, _error('Authentication required', 401)
    if current_role() != 'student':
        return None, _error('Student account required', 403)
    student = Student.query.get(current_user_id())
    if not student or (student.role or 'student') != 'student':
        return None, _error('Student not found', 404)
    return student, None


def _staff_or_error():
    """Return (admin_row, is_platform_admin, error_response)."""
    if current_identity() is None:
        return None, False, _error('Authentication required', 401)
    role = current_role()
    if role not in STAFF_ROLES and role not in ADMIN_ROLES:
        return None, False, _error('Staff access required', 403)
    admin = Admin.query.get(current_user_id())
    if not admin:
        return None, False, _error('Staff account not found', 403)
    if admin.is_active is False:
        return None, False, _error('Account is inactive', 403)
    return admin, is_admin_role(role), None


def _states(student):
    course = get_course()
    if not course:
        return None, {}, {}
    ensure_enrolment(student, course)
    module_states, topic_states = compute_states(student, course)
    return course, module_states, topic_states


def _assigned_student_ids(admin, is_platform_admin):
    if is_platform_admin:
        return None  # all
    return {row.student_id for row in
            LasakStaffStudentAssignment.query.filter_by(
                staff_id=admin.id).all()}


def _can_access_student(admin, is_platform_admin, student_id):
    if is_platform_admin:
        return True
    return LasakStaffStudentAssignment.query.filter_by(
        staff_id=admin.id, student_id=student_id).first() is not None


def _notify(student_id, title, message, kind='assignment'):
    db.session.add(Notification(student_id=student_id, title=title,
                                message=message, notification_type=kind))


# ------------------------------------------------------- notes / video
@lasak_activities_bp.route('/topics/<int:topic_id>/notes', methods=['PUT'])
def put_topic_notes(topic_id):
    student, err = _student_or_error()
    if err:
        return err
    topic = LasakTopic.query.get(topic_id)
    if not topic or topic.status != 'published':
        return _error('Topic not found', 404)
    _, _, topic_states = _states(student)
    if topic_states.get(topic.id) == 'locked':
        return _error('Topic is locked.', 403)
    data = request.get_json(silent=True) or {}
    body = data.get('body')
    if not isinstance(body, str):
        return _error('body (string) is required', 400)
    if len(body) > 20000:
        return _error('Notes are too long (max 20000 characters)', 400)
    note = LasakTopicNote.query.filter_by(student_id=student.id,
                                          topic_id=topic.id).first()
    if not note:
        note = LasakTopicNote(student_id=student.id, topic_id=topic.id)
        db.session.add(note)
    note.body = body
    note.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'topicId': topic.id, 'notes': note.body,
                    'updatedAt': note.updated_at.isoformat()})


@lasak_activities_bp.route('/topics/<int:topic_id>/video-progress',
                           methods=['POST'])
def post_video_progress(topic_id):
    student, err = _student_or_error()
    if err:
        return err
    topic = LasakTopic.query.get(topic_id)
    if not topic or topic.status != 'published':
        return _error('Topic not found', 404)
    _, _, topic_states = _states(student)
    if topic_states.get(topic.id) == 'locked':
        return _error('Topic is locked.', 403)
    data = request.get_json(silent=True) or {}
    lesson = LasakLesson.query.get(data.get('lessonId') or 0)
    if not lesson or lesson.topic_id != topic.id:
        return _error('lessonId must belong to this topic', 400)
    try:
        watched = float(data.get('watchedSeconds'))
        duration = float(data.get('durationSeconds'))
    except (TypeError, ValueError):
        return _error('watchedSeconds and durationSeconds must be '
                      'numbers', 400)
    if watched < 0 or duration <= 0:
        return _error('watchedSeconds must be >= 0 and durationSeconds '
                      '> 0', 400)
    progress = LasakVideoProgress.query.filter_by(
        student_id=student.id, lesson_id=lesson.id).first()
    if not progress:
        progress = LasakVideoProgress(student_id=student.id,
                                      lesson_id=lesson.id)
        db.session.add(progress)
    # Never regress watched time.
    progress.watched_seconds = max(progress.watched_seconds or 0, watched)
    progress.duration_seconds = duration
    progress.percent = min(
        100.0, round(100 * progress.watched_seconds / duration, 2))
    progress.completed = progress.percent >= 90
    progress.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'lessonId': lesson.id, 'percent': progress.percent,
                    'completed': bool(progress.completed),
                    'watchedSeconds': progress.watched_seconds,
                    'durationSeconds': progress.duration_seconds})


# ------------------------------------------------------------ activities
@lasak_activities_bp.route('/topics/<int:topic_id>/activities',
                           methods=['GET'])
def topic_activities(topic_id):
    student, err = _student_or_error()
    if err:
        return err
    topic = LasakTopic.query.get(topic_id)
    if not topic or topic.status != 'published':
        return _error('Topic not found', 404)
    _, _, topic_states = _states(student)
    if topic_states.get(topic.id) == 'locked':
        return _error('Topic is locked.', 403)
    activities = (LasakActivity.query
                  .filter_by(topic_id=topic.id, status='published')
                  .order_by(LasakActivity.kind, LasakActivity.id).all())
    # Practice before challenge for display.
    order = {'practice': 0, 'challenge': 1, 'boss': 2}
    activities.sort(key=lambda a: (order.get(a.kind, 9), a.id))
    return jsonify({
        'simulated': False,
        'activities': [activity_public_dict(a, student)
                       for a in activities],
    })


@lasak_activities_bp.route('/activities/<int:activity_id>/attempts',
                           methods=['POST'])
def submit_attempt(activity_id):
    student, err = _student_or_error()
    if err:
        return err
    activity = LasakActivity.query.get(activity_id)
    if not activity or activity.status != 'published':
        return _error('Activity not found', 404)
    _, module_states, topic_states = _states(student)
    if activity.topic_id and topic_states.get(activity.topic_id) == 'locked':
        return _error('Topic is locked.', 403)
    if module_states.get(activity.module_id) == 'locked':
        return _error('Module is locked.', 403)
    if activity.max_attempts and activity.max_attempts > 0:
        used = LasakActivityAttempt.query.filter_by(
            student_id=student.id, activity_id=activity.id).count()
        if used >= activity.max_attempts:
            return _error(
                f'Maximum attempts ({activity.max_attempts}) reached '
                f'for this activity.', 403)
    data = request.get_json(silent=True) or {}
    answers = data.get('answers')
    if not isinstance(answers, dict):
        return _error('answers object is required', 400)
    result = score_attempt(student, activity, answers)
    try:
        from lasak_analytics import record_event
        record_event(student.id, 'activity_completed', 'activity',
                     activity.id,
                     {'module_id': activity.module_id,
                      'topic_id': activity.topic_id,
                      'passed': bool(result.get('passed'))})
    except Exception:
        pass
    return jsonify({'simulated': False, 'attempt': result}), 201


@lasak_activities_bp.route('/activities/<int:activity_id>/attempts',
                           methods=['GET'])
def list_attempts(activity_id):
    student, err = _student_or_error()
    if err:
        return err
    activity = LasakActivity.query.get(activity_id)
    if not activity:
        return _error('Activity not found', 404)
    attempts = (LasakActivityAttempt.query
                .filter_by(student_id=student.id, activity_id=activity.id)
                .order_by(LasakActivityAttempt.submitted_at.desc()).all())
    return jsonify({'simulated': False,
                    'attempts': [attempt_dict(a) for a in attempts]})


@lasak_activities_bp.route('/attempts/<int:attempt_id>', methods=['GET'])
def get_attempt(attempt_id):
    attempt = LasakActivityAttempt.query.get(attempt_id)
    if not attempt:
        return _error('Attempt not found', 404)
    if current_role() == 'student':
        student, err = _student_or_error()
        if err:
            return err
        if attempt.student_id != student.id:
            return _error('Attempt not found', 404)
    else:
        admin, is_platform, err = _staff_or_error()
        if err:
            return err
        if not _can_access_student(admin, is_platform, attempt.student_id):
            return _error('Student is not assigned to you', 403)
    return jsonify({'simulated': False, 'attempt': attempt_dict(attempt)})


# ----------------------------------------------------------- assignments
def _assignment_dict(assignment, student, module_states):
    module = LasakModule.query.get(assignment.module_id)
    latest = latest_submission(assignment.id, student.id) if student else None
    module_state = module_states.get(assignment.module_id, 'locked')
    if module_state == 'locked':
        state = 'locked'
    elif latest and latest.status == 'approved':
        state = 'completed'
    else:
        state = 'available'
    return {
        'id': assignment.id, 'moduleId': assignment.module_id,
        'moduleCode': module.code if module else None,
        'moduleTitle': module.title if module else None,
        'moduleState': module_state, 'state': state,
        'title': assignment.title,
        'instructions': assignment.instructions,
        'rubric': assignment.rubric or [],
        'xpReward': assignment.xp_reward,
        'dueAt': assignment.due_at.isoformat()
        if assignment.due_at else None,
        'requiresStaffApproval': bool(assignment.requires_staff_approval),
        'status': assignment.status,
        'contentStatus': assignment.content_status,
        'submissionStatus': latest.status if latest else 'not_started',
        'submission': submission_dict(latest),
    }


@lasak_activities_bp.route('/assignments', methods=['GET'])
def list_assignments():
    student, err = _student_or_error()
    if err:
        return err
    _, module_states, _ = _states(student)
    db.session.commit()
    assignments = (LasakAssignment.query
                   .filter_by(status='published')
                   .join(LasakModule,
                         LasakAssignment.module_id == LasakModule.id)
                   .order_by(LasakModule.number).all())
    return jsonify({
        'simulated': False,
        'assignments': [_assignment_dict(a, student, module_states)
                        for a in assignments],
    })


@lasak_activities_bp.route('/assignments/<int:assignment_id>',
                           methods=['GET'])
def get_assignment(assignment_id):
    student, err = _student_or_error()
    if err:
        return err
    assignment = LasakAssignment.query.get(assignment_id)
    if not assignment or assignment.status != 'published':
        return _error('Assignment not found', 404)
    _, module_states, _ = _states(student)
    return jsonify({'simulated': False,
                    'assignment': _assignment_dict(assignment, student,
                                                  module_states)})


@lasak_activities_bp.route('/assignments/<int:assignment_id>/submissions',
                           methods=['POST'])
def submit_assignment(assignment_id):
    student, err = _student_or_error()
    if err:
        return err
    assignment = LasakAssignment.query.get(assignment_id)
    if not assignment or assignment.status != 'published':
        return _error('Assignment not found', 404)
    _, module_states, _ = _states(student)
    if module_states.get(assignment.module_id) == 'locked':
        return _error('Module is locked. Complete the previous module '
                      'first.', 403)
    latest = latest_submission(assignment.id, student.id)
    if latest and latest.status not in ('revision_required', 'rejected'):
        return _error(
            f'You already have a submission with status '
            f'"{latest.status}". Resubmission is allowed only after '
            f'revision is requested or a rejection.', 409)

    if request.files or request.form:
        text = (request.form.get('text') or '').strip() or None
        url = (request.form.get('url') or '').strip() or None
        upload = request.files.get('file')
    else:
        data = request.get_json(silent=True) or {}
        text = (data.get('text') or '').strip() or None \
            if isinstance(data.get('text'), str) else None
        url = (data.get('url') or '').strip() or None \
            if isinstance(data.get('url'), str) else None
        upload = None
    if text and len(text) > 50000:
        return _error('Submission text is too long', 400)
    if url:
        parsed = urlparse(url)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            return _error('url must be a valid http(s) URL', 400)

    file_path = file_name = None
    file_size = None
    if upload is not None and upload.filename:
        file_name = os.path.basename(upload.filename)
        ext = file_name.rsplit('.', 1)[-1].lower() \
            if '.' in file_name else ''
        if ext not in ALLOWED_UPLOAD_EXTS:
            return _error(
                'File type not allowed. Allowed: '
                + ', '.join(sorted(ALLOWED_UPLOAD_EXTS)), 400)
        max_bytes = current_app.config.get('LASAK_MAX_UPLOAD_BYTES',
                                           MAX_UPLOAD_BYTES)
        upload.stream.seek(0, os.SEEK_END)
        file_size = upload.stream.tell()
        upload.stream.seek(0)
        if file_size > max_bytes:
            return _error('File is too large (max 10MB)', 400)
        if file_size == 0:
            return _error('Uploaded file is empty', 400)
        base = current_app.config.get('LASAK_UPLOAD_DIR') or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'uploads', 'lasak')
        folder = os.path.join(base, str(student.id))
        os.makedirs(folder, exist_ok=True)
        stored = f'{uuid.uuid4().hex}.{ext}'
        upload.save(os.path.join(folder, stored))
        # Relative server-side path only; never exposed in API payloads.
        file_path = os.path.join('lasak', str(student.id), stored)

    if not text and not url and not file_path:
        return _error('Provide at least one of text, url, or file', 400)

    submission = LasakAssignmentSubmission(
        assignment_id=assignment.id, student_id=student.id, text=text,
        url=url, file_path=file_path, file_name=file_name,
        file_size=file_size, status='submitted',
        submitted_at=datetime.utcnow())
    db.session.add(submission)
    db.session.commit()
    return jsonify({'simulated': False,
                    'submission': submission_dict(submission)}), 201


@lasak_activities_bp.route('/submissions/mine', methods=['GET'])
def my_submissions():
    student, err = _student_or_error()
    if err:
        return err
    rows = (LasakAssignmentSubmission.query
            .filter_by(student_id=student.id)
            .order_by(LasakAssignmentSubmission.submitted_at.desc()).all())
    out = []
    for row in rows:
        data = submission_dict(row)
        assignment = LasakAssignment.query.get(row.assignment_id)
        data['assignmentTitle'] = assignment.title if assignment else None
        data['moduleId'] = assignment.module_id if assignment else None
        out.append(data)
    return jsonify({'simulated': False, 'submissions': out})


# ------------------------------------------------------------ staff side
def _student_summary_for_staff(student):
    total = xp_total(student.id)
    level, _ = level_for_xp(total)
    course = get_course()
    completed_modules = 0
    current_module = None
    if course:
        module_states, _ = compute_states(student, course)
        modules = ordered_modules(course)
        completed_modules = sum(
            1 for m in modules if module_states.get(m.id) == 'completed')
        current = next((m for m in modules if module_states.get(m.id)
                        in ('current', 'boss')), None)
        if current:
            current_module = {'id': current.id, 'code': current.code,
                              'title': current.title,
                              'state': module_states.get(current.id)}
    pending = LasakAssignmentSubmission.query.filter(
        LasakAssignmentSubmission.student_id == student.id,
        LasakAssignmentSubmission.status.in_(
            ('submitted', 'under_review'))).count()
    return {
        'id': student.id, 'name': student.name, 'email': student.email,
        'xp': total, 'level': level,
        'completedModules': completed_modules,
        'currentModule': current_module,
        'weakSkills': weak_skills_for_student(student.id),
        'pendingSubmissions': pending,
    }


def _visible_students(admin, is_platform_admin):
    ids = _assigned_student_ids(admin, is_platform_admin)
    query = Student.query.filter_by(role='student')
    if ids is not None:
        if not ids:
            return []
        query = query.filter(Student.id.in_(ids))
    return query.order_by(Student.name).all()


def _review_queue_rows(admin, is_platform_admin):
    ids = _assigned_student_ids(admin, is_platform_admin)
    query = LasakAssignmentSubmission.query.filter(
        LasakAssignmentSubmission.status.in_(
            ('submitted', 'under_review')))
    if ids is not None:
        if not ids:
            return []
        query = query.filter(
            LasakAssignmentSubmission.student_id.in_(ids))
    return query.order_by(
        LasakAssignmentSubmission.submitted_at.asc()).all()


def _submission_with_context(submission):
    data = submission_dict(submission)
    assignment = LasakAssignment.query.get(submission.assignment_id)
    student = Student.query.get(submission.student_id)
    module = LasakModule.query.get(assignment.module_id) \
        if assignment else None
    data.update({
        'assignmentTitle': assignment.title if assignment else None,
        'moduleId': assignment.module_id if assignment else None,
        'moduleCode': module.code if module else None,
        'studentName': student.name if student else None,
        'studentEmail': student.email if student else None,
        'text': submission.text, 'url': submission.url,
    })
    return data


@lasak_activities_bp.route('/staff/dashboard', methods=['GET'])
def staff_dashboard():
    admin, is_platform, err = _staff_or_error()
    if err:
        return err
    students = _visible_students(admin, is_platform)
    summaries = [_student_summary_for_staff(s) for s in students]
    queue = _review_queue_rows(admin, is_platform)
    recent = sorted(queue, key=lambda r: r.submitted_at or datetime.min,
                    reverse=True)[:10]
    active = sum(1 for s in summaries
                 if s['xp'] > 0 or s['completedModules'] > 0
                 or s['pendingSubmissions'] > 0)
    return jsonify({
        'simulated': False,
        'assignedStudents': len(students),
        'activeStudents': active,
        'pendingReviews': len(queue),
        'students': summaries,
        'recentSubmissions': [_submission_with_context(r)
                              for r in recent],
    })


@lasak_activities_bp.route('/staff/students', methods=['GET'])
def staff_students():
    admin, is_platform, err = _staff_or_error()
    if err:
        return err
    students = _visible_students(admin, is_platform)
    return jsonify({'simulated': False,
                    'students': [_student_summary_for_staff(s)
                                 for s in students]})


@lasak_activities_bp.route('/staff/students/<int:student_id>',
                           methods=['GET'])
def staff_student_detail(student_id):
    admin, is_platform, err = _staff_or_error()
    if err:
        return err
    if not _can_access_student(admin, is_platform, student_id):
        return _error('Student is not assigned to you', 403)
    student = Student.query.get(student_id)
    if not student:
        return _error('Student not found', 404)
    course = get_course()
    progress = {'modules': [], 'topics': []}
    if course:
        module_states, topic_states = compute_states(student, course)
        topic_prog = {p.topic_id: p for p in
                      LasakTopicProgress.query.filter_by(
                          student_id=student.id).all()}
        progress = {
            'modules': [{'moduleId': m.id, 'code': m.code,
                         'title': m.title,
                         'state': module_states.get(m.id)}
                        for m in ordered_modules(course)],
            'topics': [{'topicId': tid, 'state': state,
                        'bestScore': topic_prog[tid].best_score
                        if tid in topic_prog else None,
                        'stars': topic_prog[tid].stars
                        if tid in topic_prog else 0}
                       for tid, state in sorted(topic_states.items())],
        }
    submissions = (LasakAssignmentSubmission.query
                   .filter_by(student_id=student.id)
                   .order_by(LasakAssignmentSubmission
                             .submitted_at.desc()).all())
    return jsonify({
        'simulated': False,
        'student': _student_summary_for_staff(student),
        'progress': progress,
        'skills': skill_scores(student),
        'weakSkills': weak_skills_for_student(student.id),
        'submissions': [_submission_with_context(s) for s in submissions],
    })


@lasak_activities_bp.route('/staff/review-queue', methods=['GET'])
def staff_review_queue():
    admin, is_platform, err = _staff_or_error()
    if err:
        return err
    rows = _review_queue_rows(admin, is_platform)
    return jsonify({'simulated': False,
                    'submissions': [_submission_with_context(r)
                                    for r in rows]})


@lasak_activities_bp.route('/submissions/<int:submission_id>/review',
                           methods=['POST'])
def review_submission(submission_id):
    admin, is_platform, err = _staff_or_error()
    if err:
        return err
    submission = LasakAssignmentSubmission.query.get(submission_id)
    if not submission:
        return _error('Submission not found', 404)
    if not _can_access_student(admin, is_platform, submission.student_id):
        return _error('Student is not assigned to you', 403)
    if submission.status not in ('submitted', 'under_review'):
        return _error(
            f'Submission with status "{submission.status}" cannot be '
            f'reviewed again.', 409)
    data = request.get_json(silent=True) or {}
    decision = data.get('decision')
    if decision not in ('approve', 'revision', 'reject'):
        return _error('decision must be approve, revision, or reject', 400)
    feedback = (data.get('feedback') or '').strip() \
        if isinstance(data.get('feedback'), str) else None
    if decision in ('revision', 'reject') and not feedback:
        return _error('feedback is required for revision/reject', 400)
    marks = data.get('marks')
    if marks is not None:
        try:
            marks = int(marks)
        except (TypeError, ValueError):
            return _error('marks must be an integer 0-100', 400)
        if not 0 <= marks <= 100:
            return _error('marks must be an integer 0-100', 400)

    assignment = LasakAssignment.query.get(submission.assignment_id)
    student = Student.query.get(submission.student_id)
    status_map = {'approve': 'approved',
                  'revision': 'revision_required',
                  'reject': 'rejected'}
    submission.status = status_map[decision]
    submission.marks = marks
    submission.feedback = feedback
    submission.reviewed_by = admin.id
    submission.reviewed_at = datetime.utcnow()
    db.session.add(LasakSubmissionReview(
        submission_id=submission.id, reviewer_id=admin.id,
        decision=decision, marks=marks, feedback=feedback))
    # Increment 4: audit every review decision (approvals included).
    from lasak_increment4_models import audit as _audit
    _audit(admin.id, current_role(), 'submission.review',
           'lasak_assignment_submission', submission.id,
           {'decision': decision, 'marks': marks,
            'studentId': submission.student_id,
            'assignmentId': submission.assignment_id})

    xp_awarded = 0
    title = assignment.title if assignment else 'Assignment'
    if decision == 'approve':
        if assignment and student:
            xp_awarded, _ = award_xp(
                student, assignment.xp_reward, 'assignment_approved',
                'assignment', assignment.id,
                f'xp:student:{student.id}:assignment:{assignment.id}'
                f':approved')
            _sync_student_counters(student)
        _notify(submission.student_id, 'Assignment approved',
                f'Your submission for "{title}" was approved.'
                + (f' Feedback: {feedback}' if feedback else ''))
    elif decision == 'revision':
        _notify(submission.student_id, 'Revision requested',
                f'Please revise your submission for "{title}". '
                f'Feedback: {feedback}')
    else:
        _notify(submission.student_id, 'Assignment rejected',
                f'Your submission for "{title}" was rejected. '
                f'Feedback: {feedback}')
    db.session.commit()
    result = _submission_with_context(submission)
    result['xpAwarded'] = xp_awarded
    return jsonify({'simulated': False, 'submission': result})


@lasak_activities_bp.route('/admin/staff-assignments', methods=['POST'])
def create_staff_assignment():
    if current_identity() is None:
        return _error('Authentication required', 401)
    if not is_admin_role(current_role()):
        return _error('Admin access required', 403)
    data = request.get_json(silent=True) or {}
    staff_id = data.get('staffId', data.get('staff_id'))
    student_id = data.get('studentId', data.get('student_id'))
    staff = Admin.query.get(staff_id or 0)
    if not staff or (staff.role or '') not in (
            STAFF_ROLES | ADMIN_ROLES):
        return _error('staffId must be a staff/admin account', 400)
    student = Student.query.get(student_id or 0)
    if not student:
        return _error('studentId must be an existing student', 400)
    existing = LasakStaffStudentAssignment.query.filter_by(
        staff_id=staff.id, student_id=student.id).first()
    if existing:
        return jsonify({'id': existing.id, 'staffId': staff.id,
                        'studentId': student.id,
                        'alreadyAssigned': True}), 200
    row = LasakStaffStudentAssignment(staff_id=staff.id,
                                      student_id=student.id)
    db.session.add(row)
    db.session.commit()
    return jsonify({'id': row.id, 'staffId': staff.id,
                    'studentId': student.id,
                    'alreadyAssigned': False}), 201


@lasak_activities_bp.route('/admin/staff-assignments', methods=['GET'])
def list_staff_assignments():
    if current_identity() is None:
        return _error('Authentication required', 401)
    if not is_admin_role(current_role()):
        return _error('Admin access required', 403)
    rows = LasakStaffStudentAssignment.query.order_by(
        LasakStaffStudentAssignment.id).all()
    out = []
    for row in rows:
        staff = Admin.query.get(row.staff_id)
        student = Student.query.get(row.student_id)
        out.append({
            'id': row.id, 'staffId': row.staff_id,
            'staffName': (staff.name or staff.username) if staff else None,
            'staffRole': staff.role if staff else None,
            'studentId': row.student_id,
            'studentName': student.name if student else None,
            'createdAt': row.created_at.isoformat()
            if row.created_at else None,
        })
    return jsonify({'assignments': out})


# ---------------------------------------------------------- notifications
@lasak_activities_bp.route('/notifications', methods=['GET'])
def list_notifications():
    student, err = _student_or_error()
    if err:
        return err
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(50, max(1, int(request.args.get('per_page', 20))))
    except ValueError:
        return _error('Invalid pagination', 400)
    query = Notification.query.filter_by(student_id=student.id)
    total = query.count()
    unread = query.filter_by(is_read=False).count()
    rows = (query.order_by(Notification.created_at.desc(),
                           Notification.id.desc())
            .offset((page - 1) * per_page).limit(per_page).all())
    return jsonify({
        'simulated': False,
        'notifications': [{
            'id': n.id, 'title': n.title, 'message': n.message,
            'type': n.notification_type, 'isRead': bool(n.is_read),
            'createdAt': n.created_at.isoformat()
            if n.created_at else None,
        } for n in rows],
        'page': page, 'perPage': per_page, 'total': total,
        'unreadCount': unread,
    })


@lasak_activities_bp.route('/notifications/<int:notification_id>/read',
                           methods=['POST'])
def read_notification(notification_id):
    student, err = _student_or_error()
    if err:
        return err
    note = Notification.query.filter_by(id=notification_id,
                                        student_id=student.id).first()
    if not note:
        return _error('Notification not found', 404)
    note.is_read = True
    db.session.commit()
    return jsonify({'id': note.id, 'isRead': True})


@lasak_activities_bp.route('/notifications/read-all', methods=['POST'])
def read_all_notifications():
    student, err = _student_or_error()
    if err:
        return err
    updated = Notification.query.filter_by(
        student_id=student.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'updated': updated, 'unreadCount': 0})


# ------------------------------------------------------------- simulation
def _sim_engine():
    """Lazy import: parallel workstream owns google_ads_sim.py."""
    try:
        import google_ads_sim
        for name in ('get_scenario', 'simulate_campaign',
                     'score_campaign'):
            if not callable(getattr(google_ads_sim, name, None)):
                return None
        return google_ads_sim
    except Exception:
        return None


def _module_by_number(number):
    return LasakModule.query.filter_by(number=number).order_by(
        LasakModule.id).first()


def _jsonable(value):
    try:
        return json.loads(json.dumps(value, default=str))
    except Exception:
        return {'raw': str(value)}


def _sim_attempt_dict(attempt, xp_awarded=None):
    result = attempt.result or {}
    rubric = attempt.rubric or {}
    def pick(*sources_keys):
        for source, key in sources_keys:
            if isinstance(source, dict) and source.get(key) is not None:
                return source.get(key)
        return None
    return {
        'id': attempt.id, 'mode': attempt.mode, 'status': attempt.status,
        'config': attempt.config or {},
        'score': attempt.score,
        'passingScore': pick((rubric, 'passingScore')),
        'mastery': bool(attempt.mastery),
        'criticalFailures': pick((rubric, 'criticalFailures'),
                                 (rubric, 'critical_failures'),
                                 (result, 'criticalFailures')) or [],
        'breakdown': pick((rubric, 'breakdown'), (result, 'breakdown')),
        'metrics': pick((result, 'metrics'), (rubric, 'metrics'),
                        (result, 'summary')),
        'daily': pick((result, 'daily'), (result, 'dailySeries'),
                      (result, 'days')),
        'explanations': pick((rubric, 'explanations'),
                             (result, 'explanations')) or [],
        'feedback': pick((rubric, 'feedback'), (result, 'feedback'),
                         (rubric, 'messages')),
        'result': result, 'rubric': rubric,
        'engineVersion': attempt.engine_version,
        'xpAwarded': attempt.xp_awarded if xp_awarded is None
        else xp_awarded,
        'simulated': True, 'label': SIM_LABEL,
        'createdAt': attempt.created_at.isoformat()
        if attempt.created_at else None,
        'submittedAt': attempt.submitted_at.isoformat()
        if attempt.submitted_at else None,
    }


@lasak_activities_bp.route('/simulations/google-ads/scenario',
                           methods=['GET'])
def sim_scenario():
    student, err = _student_or_error()
    if err:
        return err
    engine = _sim_engine()
    if engine is None:
        return _error('Google Ads simulation engine is not available '
                      'yet', 503)
    _, module_states, _ = _states(student)
    module6 = _module_by_number(6)
    locked = bool(module6 and module_states.get(module6.id) == 'locked')
    try:
        scenario = _jsonable(engine.get_scenario())
    except Exception as exc:
        return _error(f'Simulation scenario unavailable: {exc}', 503)
    payload = {'simulated': True, 'label': SIM_LABEL, 'locked': locked,
               'moduleId': module6.id if module6 else None,
               'passingScore': module6.passing_score if module6 else 70,
               'scenario': scenario}
    if isinstance(scenario, dict):
        for key, value in scenario.items():
            payload.setdefault(key, value)
    return jsonify(payload)


def _validate_sim_payload(data):
    config = data.get('config')
    mode = data.get('mode') or 'guided'
    if mode not in ('guided', 'independent', 'boss'):
        return None, None, _error(
            'mode must be guided, independent, or boss', 400)
    if config is not None and not isinstance(config, dict):
        return None, None, _error('config must be an object', 400)
    return config, mode, None


@lasak_activities_bp.route('/simulations/google-ads/draft',
                           methods=['POST'])
def sim_create_draft():
    student, err = _student_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    config, mode, err = _validate_sim_payload(data)
    if err:
        return err
    if config is None:
        return _error('config object is required', 400)
    attempt = LasakSimulationAttempt(
        student_id=student.id, mode=mode, config=config, status='draft')
    db.session.add(attempt)
    db.session.commit()
    return jsonify({'attempt': _sim_attempt_dict(attempt)}), 201


@lasak_activities_bp.route(
    '/simulations/google-ads/attempts/<int:attempt_id>', methods=['PUT'])
def sim_update_draft(attempt_id):
    student, err = _student_or_error()
    if err:
        return err
    attempt = LasakSimulationAttempt.query.filter_by(
        id=attempt_id, student_id=student.id).first()
    if not attempt:
        return _error('Simulation attempt not found', 404)
    if attempt.status != 'draft':
        return _error('Only draft attempts can be edited', 409)
    data = request.get_json(silent=True) or {}
    config, mode, err = _validate_sim_payload(data)
    if err:
        return err
    if config is not None:
        attempt.config = config
    if data.get('mode'):
        attempt.mode = mode
    attempt.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'attempt': _sim_attempt_dict(attempt)})


def _run_simulation(student, attempt):
    """Run engine, persist result/rubric, award first-mastery XP.
    Returns (payload_dict, error_response)."""
    engine = _sim_engine()
    if engine is None:
        return None, _error('Google Ads simulation engine is not '
                            'available yet', 503)
    _, module_states, _ = _states(student)
    module6 = _module_by_number(6)
    if module6 and module_states.get(module6.id) == 'locked':
        return None, _error('Module 06 is locked. Complete the '
                            'previous module first.', 403)
    passing = module6.passing_score if module6 else 70
    config = attempt.config or {}
    try:
        result = engine.simulate_campaign(config)
        rubric = engine.score_campaign(config, result,
                                       passing_score=passing)
    except TypeError:
        try:
            rubric = engine.score_campaign(config, result)
        except Exception as exc:
            return None, _error(f'Simulation failed: {exc}', 400)
    except Exception as exc:
        return None, _error(f'Simulation failed: {exc}', 400)
    result = _jsonable(result)
    rubric = _jsonable(rubric)
    score = None
    mastery = False
    if isinstance(rubric, dict):
        for key in ('score', 'overallScore', 'totalScore', 'total'):
            if rubric.get(key) is not None:
                try:
                    score = float(rubric[key])
                except (TypeError, ValueError):
                    score = None
                break
        mastery = bool(rubric.get('mastery') or rubric.get('passed')
                       or rubric.get('mastered'))
    if score is not None and not mastery:
        mastery = score >= passing
    attempt.result = result if isinstance(result, dict) else {
        'value': result}
    attempt.rubric = rubric if isinstance(rubric, dict) else {
        'value': rubric}
    attempt.score = score
    attempt.mastery = mastery
    attempt.engine_version = str(getattr(engine, 'ENGINE_VERSION',
                                         'unknown'))
    attempt.status = 'submitted'
    attempt.submitted_at = datetime.utcnow()
    attempt.updated_at = datetime.utcnow()
    xp_awarded = 0
    if mastery:
        # First mastery per category: standard modes once, boss once
        # (boss worth more). Retries cannot farm XP.
        category = 'boss' if attempt.mode == 'boss' else 'standard'
        amount = SIM_BOSS_XP if category == 'boss' else SIM_XP
        xp_awarded, _ = award_xp(
            student, amount, f'simulation_google_ads_{category}_mastery',
            'simulation', attempt.id,
            f'xp:student:{student.id}:simulation:google_ads:mastery:'
            f'{category}')
        _sync_student_counters(student)
        if xp_awarded:
            _notify(student.id, 'Simulation mastered',
                    f'You reached mastery in the Google Ads simulation '
                    f'({category} mode). +{xp_awarded} XP.',
                    kind='simulation')
    attempt.xp_awarded = xp_awarded
    db.session.commit()
    return _sim_attempt_dict(attempt, xp_awarded=xp_awarded), None


@lasak_activities_bp.route(
    '/simulations/google-ads/attempts/<int:attempt_id>/submit',
    methods=['POST'])
def sim_submit_attempt(attempt_id):
    student, err = _student_or_error()
    if err:
        return err
    attempt = LasakSimulationAttempt.query.filter_by(
        id=attempt_id, student_id=student.id).first()
    if not attempt:
        return _error('Simulation attempt not found', 404)
    if attempt.status != 'draft':
        return _error('Attempt has already been submitted', 409)
    data = request.get_json(silent=True) or {}
    if data.get('config') is not None:
        if not isinstance(data['config'], dict):
            return _error('config must be an object', 400)
        attempt.config = data['config']
    payload, err = _run_simulation(student, attempt)
    if err:
        db.session.rollback()
        return err
    return jsonify({'attempt': payload})


@lasak_activities_bp.route('/simulations/google-ads/submit',
                           methods=['POST'])
def sim_submit_direct():
    student, err = _student_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    config, mode, err = _validate_sim_payload(data)
    if err:
        return err
    if config is None:
        return _error('config object is required', 400)
    attempt = LasakSimulationAttempt(
        student_id=student.id, mode=mode, config=config, status='draft')
    db.session.add(attempt)
    db.session.flush()
    payload, err = _run_simulation(student, attempt)
    if err:
        db.session.rollback()
        return err
    return jsonify({'attempt': payload}), 201


@lasak_activities_bp.route('/simulations/google-ads/attempts',
                           methods=['GET'])
def sim_list_attempts():
    student, err = _student_or_error()
    if err:
        return err
    rows = (LasakSimulationAttempt.query
            .filter_by(student_id=student.id, simulation='google_ads')
            .order_by(LasakSimulationAttempt.created_at.desc()).all())
    return jsonify({'simulated': True, 'label': SIM_LABEL,
                    'attempts': [_sim_attempt_dict(r) for r in rows]})


@lasak_activities_bp.route(
    '/simulations/google-ads/attempts/<int:attempt_id>', methods=['GET'])
def sim_get_attempt(attempt_id):
    student, err = _student_or_error()
    if err:
        return err
    attempt = LasakSimulationAttempt.query.filter_by(
        id=attempt_id, student_id=student.id).first()
    if not attempt:
        return _error('Simulation attempt not found', 404)
    return jsonify({'attempt': _sim_attempt_dict(attempt)})


# ------------------------------------------------------------------ boss
@lasak_activities_bp.route('/modules/<int:module_id>/boss', methods=['GET'])
def module_boss(module_id):
    student, err = _student_or_error()
    if err:
        return err
    module = LasakModule.query.get(module_id)
    if not module or module.status != 'published':
        return _error('Module not found', 404)
    _, module_states, _ = _states(student)
    locked = module_states.get(module.id) == 'locked'
    # Passing score configurable per module (default 70; Stitch mock
    # showed 80 — see module docstring).
    passing = module.passing_score or 70
    if module.number == 6:
        kind, activity_id, sim_mode = 'simulation', None, 'boss'
        message = ('Boss challenge: run the Google Ads simulation in '
                   'boss mode and reach mastery. Simulated data only.')
    else:
        boss = LasakActivity.query.filter_by(
            module_id=module.id, kind='boss', status='published').first()
        challenge = boss or (LasakActivity.query.filter_by(
            module_id=module.id, kind='challenge',
            status='published').order_by(LasakActivity.id).first())
        if challenge:
            kind = 'activity'
            activity_id = challenge.id
            sim_mode = None
            message = ('Boss challenge activity for this module.'
                       if boss else
                       'Module challenge activity acts as the boss '
                       'check for this module.')
        else:
            kind, activity_id, sim_mode = 'draft', None, None
            message = ('Boss challenge for this module is still in '
                       'draft and not yet available.')
    if locked:
        state = 'locked'
    elif kind == 'draft':
        state = 'draft'
    else:
        state = 'available'
    return jsonify({
        'simulated': kind == 'simulation',
        'moduleId': module.id, 'moduleCode': module.code,
        'state': state, 'passingScore': passing, 'kind': kind,
        'activityId': activity_id, 'simulationMode': sim_mode,
        'isBoss': bool(module.is_boss), 'message': message,
    })
