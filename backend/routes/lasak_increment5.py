"""LASAK Increment 5 APIs: generic P1 simulations, capstone,
certificates, admin content editors, notification read aliases.

Identity comes from the JWT only. Students act only on their own
data; staff (staff/faculty/college_admin Admin rows) act only on
assigned students; platform admins (admin/superadmin) act on all and
are the only role allowed on the content editors. The single public
endpoint is ``GET /verify/<code>`` (certificate verification), which
returns only name/course/date/status. Errors use the existing shape:
``{'error': message}`` + status.

The P1 simulation engines (``backend/p1_sims.py``, parallel
workstream) are imported lazily per request: ``SIMULATIONS`` maps
slug -> {slug, module_number, title, skill_code, engine_version,
get_scenario, simulate, fixture_config}; ``simulate(config)`` returns
{simulated, engineVersion, score, mastery, criticalFailures,
metrics, explanations, feedback/rubric, weakSkills}. If the module
is absent, sim endpoints return 503 (same pattern as the Google Ads
simulation in lasak_activities) instead of breaking the app.

Notifications: list/read/read-all already exist in
lasak_activities (GET + POST). Only PUT aliases for read/read-all
are added here (method-distinct, no route conflict).

Capstone edit rule (documented choice): deliverables are editable
only while the project is ``draft`` or ``revision_required``;
editing while ``submitted``/``under_review``/``approved`` is 409 so
staff always review a stable submission.
"""
import io
import json
import os
import secrets
import uuid
from datetime import datetime
from urllib.parse import urlparse
from xml.sax.saxutils import escape as _xml_escape

from flask import Blueprint, current_app, jsonify, request, send_file
from sqlalchemy.exc import IntegrityError

from authz import (
    ADMIN_ROLES, STAFF_ROLES, current_identity, current_role,
    current_user_id, is_admin_role,
)
from lasak_activity_models import (
    LasakActivity, LasakActivityQuestion, LasakAssignment,
    LasakSimulationAttempt, LasakStaffStudentAssignment,
)
from lasak_increment4_models import LasakSetting, audit
from lasak_increment5_models import (
    CAPSTONE_DELIVERABLES, CAPSTONE_KINDS, CAPSTONE_TITLES,
    LasakCapstoneDeliverable, LasakCapstoneProject, LasakCertificate,
)
from lasak_models import TOPIC_STEPS, LasakLesson, LasakModule, LasakTopic
from lasak_service import (
    _setting_value_safe, _sync_student_counters, award_xp,
    compute_states, ensure_enrolment, get_course, notify_student,
    ordered_modules,
)
from models import Admin, Notification, Student, db

lasak_increment5_bp = Blueprint('lasak_increment5', __name__)

ALLOWED_UPLOAD_EXTS = {'pdf', 'png', 'jpg', 'jpeg', 'docx', 'txt', 'md',
                       'zip'}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
SIM_XP = 200          # first mastery per P1 simulation slug
CAPSTONE_XP = 500     # capstone approval, once
KNOWN_SIM_SLUGS = ('ga4', 'seo', 'meta_ads', 'social_content', 'email')
QUESTION_TYPES = ('mcq', 'scenario', 'matching', 'ordering')
CONTENT_STATUSES = ('draft', 'published', 'archived')
# Increment 6 verification workflow states, stored in content_status:
# draft -> verified -> published (reject returns to draft, unpublish
# returns published -> verified). 'archived' remains a legacy
# content_status value settable via the editors; it is not a
# verification state and no verify action is valid from it except
# reject (-> draft).
VERIFICATION_STATUSES = ('draft', 'verified', 'published')
# Lesson video embeds are allowlisted to YouTube/Vimeo over https.
# Anything else (http, javascript:, data:, other hosts, credentials
# in the URL) is rejected so student pages never embed arbitrary URLs.
VIDEO_URL_HOSTS = frozenset({
    'youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be',
    'youtube-nocookie.com', 'www.youtube-nocookie.com',
    'vimeo.com', 'www.vimeo.com', 'player.vimeo.com',
})
# Simulation slug -> module number, used by the completeness report
# when the p1_sims registry is unavailable (google_ads is module 06).
SIM_MODULE_FALLBACK = {'google_ads': 6, 'ga4': 9, 'seo': 3,
                       'meta_ads': 7, 'social_content': 5, 'email': 8}
SIM_LABEL = 'Simulated data — not live campaign performance.'


def _error(message, status=400, **extra):
    payload = {'error': message}
    payload.update(extra)
    return jsonify(payload), status


def _iso(value):
    return value.isoformat() if value else None


def _student_or_error():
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


def _admin_or_error():
    """Platform admin only; inactive admins blocked."""
    if current_identity() is None:
        return None, _error('Authentication required', 401)
    if not is_admin_role(current_role()):
        return None, _error('Admin access required', 403)
    admin = Admin.query.get(current_user_id())
    if admin is not None and admin.is_active is False:
        return None, _error('Account is inactive', 403)
    return admin, None


def _can_access_student(admin, is_platform_admin, student_id):
    if is_platform_admin:
        return True
    return LasakStaffStudentAssignment.query.filter_by(
        staff_id=admin.id, student_id=student_id).first() is not None


def _audit(admin, action, entity_type, entity_id, details=None):
    audit(admin.id if admin else current_user_id(), current_role(),
          action, entity_type, entity_id, details or {})


def _states(student):
    course = get_course()
    if not course:
        return None, {}, {}
    ensure_enrolment(student, course)
    module_states, topic_states = compute_states(student, course)
    return course, module_states, topic_states


def _jsonable(value):
    try:
        return json.loads(json.dumps(value, default=str))
    except Exception:
        return {'raw': str(value)}


def _valid_url(url):
    if not isinstance(url, str) or len(url) > 1000:
        return False
    parsed = urlparse(url)
    return parsed.scheme in ('http', 'https') and bool(parsed.netloc)


# ------------------------------------------------- generic P1 simulations
def _p1_registry():
    """Lazy import of the parallel workstream's p1_sims registry.
    Returns the SIMULATIONS dict, or None when unavailable."""
    try:
        import p1_sims
        registry = getattr(p1_sims, 'SIMULATIONS', None)
        if not isinstance(registry, dict) or not registry:
            return None
        return registry
    except Exception:
        return None


def _sim_entry(slug):
    """(entry, error_response). 503 when the engine module is absent,
    404 for an unknown slug."""
    registry = _p1_registry()
    if registry is None:
        return None, _error('Simulation engine is not available yet',
                            503)
    entry = registry.get(slug)
    if not isinstance(entry, dict) or not callable(entry.get('simulate')):
        return None, _error('Simulation not found', 404)
    return entry, None


def _module_by_number(number):
    if number is None:
        return None
    return LasakModule.query.filter_by(number=number).order_by(
        LasakModule.id).first()


def _sim_lock(student, entry):
    """(module, module_state, locked) for a registry entry."""
    _course, module_states, _topics = _states(student)
    module = _module_by_number(entry.get('module_number'))
    state = module_states.get(module.id) if module else None
    return module, state, state == 'locked'


def _rubric_passing_score(slug):
    """Admin rubric override (LasakSetting ``rubric:<slug>``) or None."""
    value = _setting_value_safe(f'rubric:{slug}')
    if isinstance(value, dict):
        score = value.get('passingScore', value.get('passing_score'))
        if isinstance(score, (int, float)) \
                and not isinstance(score, bool) and 0 <= score <= 100:
            return float(score)
    return None


def _sim_summary(student, slug, entry):
    module, state, locked = _sim_lock(student, entry)
    best = (LasakSimulationAttempt.query
            .filter_by(student_id=student.id, simulation=slug)
            .filter(LasakSimulationAttempt.score.isnot(None))
            .order_by(LasakSimulationAttempt.score.desc()).first())
    mastered = LasakSimulationAttempt.query.filter_by(
        student_id=student.id, simulation=slug, mastery=True).first()
    return {
        'slug': slug,
        'title': entry.get('title') or slug,
        'skillCode': entry.get('skill_code'),
        'moduleNumber': entry.get('module_number'),
        'moduleId': module.id if module else None,
        'moduleState': state,
        'locked': locked,
        'engineVersion': entry.get('engine_version'),
        'passingScore': _rubric_passing_score(slug) or 70,
        'bestScore': best.score if best else None,
        'mastery': mastered is not None,
        'simulated': True, 'label': SIM_LABEL,
    }


def _sim_attempt_dict(attempt, xp_awarded=None):
    result = attempt.result or {}
    rubric = attempt.rubric or {}

    def pick(*sources_keys):
        for source, key in sources_keys:
            if isinstance(source, dict) and source.get(key) is not None:
                return source.get(key)
        return None

    return {
        'id': attempt.id, 'slug': attempt.simulation,
        'simulation': attempt.simulation,
        'mode': attempt.mode, 'status': attempt.status,
        'config': attempt.config or {},
        'score': attempt.score,
        'passingScore': pick((rubric, 'passingScore')),
        'mastery': bool(attempt.mastery),
        'criticalFailures': pick((rubric, 'criticalFailures'),
                                 (result, 'criticalFailures')) or [],
        'metrics': pick((result, 'metrics'), (rubric, 'metrics')),
        'explanations': pick((result, 'explanations'),
                             (rubric, 'explanations')) or [],
        'feedback': pick((result, 'feedback'), (rubric, 'feedback')),
        'weakSkills': pick((result, 'weakSkills'),
                           (rubric, 'weakSkills')) or [],
        'result': result, 'rubric': rubric,
        'engineVersion': attempt.engine_version,
        'xpAwarded': attempt.xp_awarded if xp_awarded is None
        else xp_awarded,
        'simulated': True, 'label': SIM_LABEL,
        'createdAt': _iso(attempt.created_at),
        'submittedAt': _iso(attempt.submitted_at),
    }


@lasak_increment5_bp.route('/simulations', methods=['GET'])
def list_simulations():
    student, err = _student_or_error()
    if err:
        return err
    registry = _p1_registry()
    if registry is None:
        return _error('Simulation engine is not available yet', 503)
    sims = [_sim_summary(student, slug, entry)
            for slug, entry in registry.items()
            if isinstance(entry, dict)]
    sims.sort(key=lambda s: (s['moduleNumber'] is None,
                             s['moduleNumber'] or 0, s['slug']))
    return jsonify({'simulated': True, 'label': SIM_LABEL,
                    'simulations': sims})


@lasak_increment5_bp.route('/simulations/<slug>/scenario',
                           methods=['GET'])
def sim_scenario(slug):
    student, err = _student_or_error()
    if err:
        return err
    entry, err = _sim_entry(slug)
    if err:
        return err
    module, state, locked = _sim_lock(student, entry)
    scenario = None
    getter = entry.get('get_scenario')
    try:
        scenario = _jsonable(getter() if callable(getter) else getter)
    except Exception as exc:
        return _error(f'Simulation scenario unavailable: {exc}', 503)
    payload = {
        'simulated': True, 'label': SIM_LABEL, 'slug': slug,
        'title': entry.get('title') or slug,
        'skillCode': entry.get('skill_code'),
        'moduleNumber': entry.get('module_number'),
        'moduleId': module.id if module else None,
        'moduleState': state, 'locked': locked,
        'passingScore': _rubric_passing_score(slug) or 70,
        'engineVersion': entry.get('engine_version'),
        'scenario': scenario,
    }
    fixture = entry.get('fixture_config')
    if isinstance(fixture, dict):
        payload['fixtureConfig'] = _jsonable(fixture)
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


@lasak_increment5_bp.route('/simulations/<slug>/draft', methods=['POST'])
def sim_create_draft(slug):
    student, err = _student_or_error()
    if err:
        return err
    _entry, err = _sim_entry(slug)
    if err:
        return err
    data = request.get_json(silent=True) or {}
    config, mode, err = _validate_sim_payload(data)
    if err:
        return err
    if config is None:
        return _error('config object is required', 400)
    attempt = LasakSimulationAttempt(
        student_id=student.id, simulation=slug, mode=mode,
        config=config, status='draft')
    db.session.add(attempt)
    db.session.commit()
    return jsonify({'attempt': _sim_attempt_dict(attempt)}), 201


def _own_sim_attempt(student, slug, attempt_id):
    return LasakSimulationAttempt.query.filter_by(
        id=attempt_id, student_id=student.id, simulation=slug).first()


@lasak_increment5_bp.route(
    '/simulations/<slug>/attempts/<int:attempt_id>', methods=['PUT'])
def sim_update_draft(slug, attempt_id):
    student, err = _student_or_error()
    if err:
        return err
    attempt = _own_sim_attempt(student, slug, attempt_id)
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


def _run_simulation(student, slug, entry, attempt):
    """Run the engine, persist result/rubric, award first-mastery XP.
    Returns (payload_dict, error_response)."""
    module, _state, locked = _sim_lock(student, entry)
    if locked:
        return None, _error(
            f'Module {entry.get("module_number")} is locked. Complete '
            f'the previous module first.', 403)
    try:
        outcome = entry['simulate'](attempt.config or {})
    except Exception as exc:
        return None, _error(f'Simulation failed: {exc}', 400)
    if not isinstance(outcome, dict):
        return None, _error('Simulation failed: invalid engine result',
                            400)
    outcome = _jsonable(outcome)
    score = outcome.get('score')
    try:
        score = float(score) if score is not None else None
    except (TypeError, ValueError):
        score = None
    critical = outcome.get('criticalFailures') or []
    override = _rubric_passing_score(slug)
    passing = override if override is not None else 70
    if override is not None:
        # Admin rubric override replaces the engine mastery threshold.
        mastery = bool(score is not None and score >= passing
                       and not critical)
    elif outcome.get('mastery') is not None:
        mastery = bool(outcome['mastery']) and not critical
    else:
        mastery = bool(score is not None and score >= passing
                       and not critical)
    rubric = outcome.get('rubric')
    if not isinstance(rubric, dict):
        rubric = {}
    rubric = dict(rubric)
    rubric.setdefault('passingScore', passing)
    rubric.setdefault('criticalFailures', critical)
    if outcome.get('feedback') is not None:
        rubric.setdefault('feedback', outcome['feedback'])
    attempt.result = outcome
    attempt.rubric = rubric
    attempt.score = score
    attempt.mastery = mastery
    attempt.engine_version = str(
        outcome.get('engineVersion')
        or entry.get('engine_version') or 'unknown')
    attempt.status = 'submitted'
    attempt.submitted_at = datetime.utcnow()
    attempt.updated_at = datetime.utcnow()
    xp_awarded = 0
    if mastery:
        xp_awarded, _ = award_xp(
            student, SIM_XP, f'simulation_{slug}_mastery',
            'simulation', attempt.id,
            f'xp:student:{student.id}:simulation:{slug}:mastery')
        _sync_student_counters(student)
        if xp_awarded:
            notify_student(
                student.id, 'Simulation mastered',
                f'You reached mastery in the '
                f'{entry.get("title") or slug} simulation. '
                f'+{xp_awarded} XP.', kind='simulation')
    attempt.xp_awarded = xp_awarded
    db.session.commit()
    return _sim_attempt_dict(attempt, xp_awarded=xp_awarded), None


@lasak_increment5_bp.route(
    '/simulations/<slug>/attempts/<int:attempt_id>/submit',
    methods=['POST'])
def sim_submit_attempt(slug, attempt_id):
    student, err = _student_or_error()
    if err:
        return err
    entry, err = _sim_entry(slug)
    if err:
        return err
    attempt = _own_sim_attempt(student, slug, attempt_id)
    if not attempt:
        return _error('Simulation attempt not found', 404)
    if attempt.status != 'draft':
        return _error('Attempt has already been submitted', 409)
    data = request.get_json(silent=True) or {}
    if data.get('config') is not None:
        if not isinstance(data['config'], dict):
            return _error('config must be an object', 400)
        attempt.config = data['config']
    payload, err = _run_simulation(student, slug, entry, attempt)
    if err:
        db.session.rollback()
        return err
    return jsonify({'attempt': payload})


@lasak_increment5_bp.route('/simulations/<slug>/submit',
                           methods=['POST'])
def sim_submit_direct(slug):
    student, err = _student_or_error()
    if err:
        return err
    entry, err = _sim_entry(slug)
    if err:
        return err
    data = request.get_json(silent=True) or {}
    config, mode, err = _validate_sim_payload(data)
    if err:
        return err
    if config is None:
        return _error('config object is required', 400)
    attempt = LasakSimulationAttempt(
        student_id=student.id, simulation=slug, mode=mode,
        config=config, status='draft')
    db.session.add(attempt)
    db.session.flush()
    payload, err = _run_simulation(student, slug, entry, attempt)
    if err:
        db.session.rollback()
        return err
    return jsonify({'attempt': payload}), 201


@lasak_increment5_bp.route('/simulations/<slug>/attempts',
                           methods=['GET'])
def sim_list_attempts(slug):
    student, err = _student_or_error()
    if err:
        return err
    _entry, err = _sim_entry(slug)
    if err:
        return err
    rows = (LasakSimulationAttempt.query
            .filter_by(student_id=student.id, simulation=slug)
            .order_by(LasakSimulationAttempt.created_at.desc(),
                      LasakSimulationAttempt.id.desc()).all())
    return jsonify({'simulated': True, 'label': SIM_LABEL,
                    'attempts': [_sim_attempt_dict(r) for r in rows]})


@lasak_increment5_bp.route(
    '/simulations/<slug>/attempts/<int:attempt_id>', methods=['GET'])
def sim_get_attempt(slug, attempt_id):
    student, err = _student_or_error()
    if err:
        return err
    attempt = _own_sim_attempt(student, slug, attempt_id)
    if not attempt:
        return _error('Simulation attempt not found', 404)
    return jsonify({'attempt': _sim_attempt_dict(attempt)})


# ---------------------------------------------------------------- capstone
def _get_or_create_capstone(student):
    project = LasakCapstoneProject.query.filter_by(
        student_id=student.id).first()
    if project is None:
        project = LasakCapstoneProject(student_id=student.id,
                                       status='draft')
        db.session.add(project)
        db.session.flush()
    existing = {d.kind for d in project.deliverables}
    for kind, title in CAPSTONE_DELIVERABLES:
        if kind not in existing:
            db.session.add(LasakCapstoneDeliverable(
                project_id=project.id, kind=kind, title=title,
                status='empty'))
    db.session.commit()
    db.session.refresh(project)
    return project


def _deliverable_dict(deliverable):
    return {
        'id': deliverable.id, 'kind': deliverable.kind,
        'title': deliverable.title or CAPSTONE_TITLES.get(
            deliverable.kind, deliverable.kind),
        'text': deliverable.text, 'url': deliverable.url,
        'hasFile': bool(deliverable.file_path),
        'fileName': deliverable.original_name,
        'fileSize': deliverable.file_size,
        'status': deliverable.status,
        'complete': deliverable.is_complete,
        'updatedAt': _iso(deliverable.updated_at),
    }


def _capstone_dict(project, student=None):
    by_kind = {d.kind: d for d in project.deliverables}
    checklist = []
    for kind, title in CAPSTONE_DELIVERABLES:
        row = by_kind.get(kind)
        if row is None:
            checklist.append({
                'kind': kind, 'title': title, 'text': None,
                'url': None, 'hasFile': False, 'fileName': None,
                'fileSize': None, 'status': 'empty',
                'complete': False, 'updatedAt': None})
        else:
            checklist.append(_deliverable_dict(row))
    completed = sum(1 for item in checklist if item['complete'])
    payload = {
        'id': project.id, 'studentId': project.student_id,
        'status': project.status,
        'editable': project.status in ('draft', 'revision_required'),
        'portfolioCaseStudy': project.portfolio_case_study,
        'feedback': project.feedback, 'marks': project.marks,
        'submittedAt': _iso(project.submitted_at),
        'reviewedAt': _iso(project.reviewed_at),
        'reviewedBy': project.reviewed_by,
        'checklist': checklist,
        'deliverables': checklist,
        'completedCount': completed,
        'totalCount': len(CAPSTONE_DELIVERABLES),
        'progressPercent': round(
            100 * completed / len(CAPSTONE_DELIVERABLES)),
        'missing': [item['kind'] for item in checklist
                    if not item['complete']],
        'createdAt': _iso(project.created_at),
        'updatedAt': _iso(project.updated_at),
    }
    if student is not None:
        payload['studentName'] = student.name
        payload['studentEmail'] = student.email
    return payload


def _capstone_editable_or_error(project):
    if project.status == 'approved':
        return _error('Capstone is approved and can no longer be '
                      'edited', 409)
    if project.status in ('submitted', 'under_review'):
        return _error('Capstone is under review and cannot be edited '
                      'until a revision is requested', 409)
    return None


@lasak_increment5_bp.route('/capstone', methods=['GET'])
def get_capstone():
    student, err = _student_or_error()
    if err:
        return err
    project = _get_or_create_capstone(student)
    return jsonify({'simulated': False,
                    'capstone': _capstone_dict(project, student)})


@lasak_increment5_bp.route('/capstone/deliverables/<kind>',
                           methods=['PUT'])
def put_capstone_deliverable(kind):
    student, err = _student_or_error()
    if err:
        return err
    if kind not in CAPSTONE_KINDS:
        return _error('Unknown deliverable kind', 404)
    project = _get_or_create_capstone(student)
    err = _capstone_editable_or_error(project)
    if err:
        return err
    data = request.get_json(silent=True) or {}
    deliverable = LasakCapstoneDeliverable.query.filter_by(
        project_id=project.id, kind=kind).first()
    if 'title' in data:
        if data['title'] is not None and (
                not isinstance(data['title'], str)
                or len(data['title']) > 200):
            return _error('title must be text up to 200 characters',
                          400)
        deliverable.title = data['title'] or CAPSTONE_TITLES[kind]
    if 'text' in data:
        if data['text'] is not None and not isinstance(data['text'],
                                                       str):
            return _error('text must be text', 400)
        if data['text'] and len(data['text']) > 50000:
            return _error('Deliverable text is too long', 400)
        deliverable.text = (data['text'] or '').strip() or None
    if 'url' in data:
        url = (data['url'] or '').strip() \
            if isinstance(data['url'], str) else data['url']
        if url and not _valid_url(url):
            return _error('url must be a valid http(s) URL', 400)
        deliverable.url = url or None
    deliverable.status = 'draft' if deliverable.is_complete else 'empty'
    deliverable.updated_at = datetime.utcnow()
    if kind == 'portfolio_case_study':
        project.portfolio_case_study = deliverable.text
    project.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'simulated': False,
                    'deliverable': _deliverable_dict(deliverable),
                    'capstone': _capstone_dict(project, student)})


@lasak_increment5_bp.route('/capstone/deliverables/<kind>/upload',
                           methods=['POST'])
def upload_capstone_deliverable(kind):
    student, err = _student_or_error()
    if err:
        return err
    if kind not in CAPSTONE_KINDS:
        return _error('Unknown deliverable kind', 404)
    project = _get_or_create_capstone(student)
    err = _capstone_editable_or_error(project)
    if err:
        return err
    upload = request.files.get('file')
    if upload is None or not upload.filename:
        return _error('file is required', 400)
    # Same validation pattern as assignment uploads: extension
    # allowlist + 10MB cap, random stored name, never executed.
    original_name = os.path.basename(upload.filename)
    ext = original_name.rsplit('.', 1)[-1].lower() \
        if '.' in original_name else ''
    if ext not in ALLOWED_UPLOAD_EXTS:
        return _error('File type not allowed. Allowed: '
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
    # Validate optional form fields BEFORE writing the file.
    title = (request.form.get('title') or '').strip()
    text = (request.form.get('text') or '').strip()
    if len(text) > 50000:
        return _error('Deliverable text is too long', 400)
    url = (request.form.get('url') or '').strip()
    if url and not _valid_url(url):
        return _error('url must be a valid http(s) URL', 400)
    base = current_app.config.get('LASAK_UPLOAD_DIR') or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'uploads', 'lasak')
    folder = os.path.join(base, str(student.id), 'capstone')
    os.makedirs(folder, exist_ok=True)
    stored = f'{uuid.uuid4().hex}.{ext}'
    upload.save(os.path.join(folder, stored))

    deliverable = LasakCapstoneDeliverable.query.filter_by(
        project_id=project.id, kind=kind).first()
    deliverable.file_path = os.path.join(
        'lasak', str(student.id), 'capstone', stored)
    deliverable.original_name = original_name
    deliverable.file_size = file_size
    if title:
        deliverable.title = title[:200]
    if text:
        deliverable.text = text
    if url:
        deliverable.url = url
    deliverable.status = 'draft'
    deliverable.updated_at = datetime.utcnow()
    if kind == 'portfolio_case_study' and deliverable.text:
        project.portfolio_case_study = deliverable.text
    project.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'simulated': False,
                    'deliverable': _deliverable_dict(deliverable),
                    'capstone': _capstone_dict(project, student)}), 201


@lasak_increment5_bp.route('/capstone/submit', methods=['POST'])
def submit_capstone():
    student, err = _student_or_error()
    if err:
        return err
    project = _get_or_create_capstone(student)
    err = _capstone_editable_or_error(project)
    if err:
        return err
    payload = _capstone_dict(project, student)
    if payload['missing']:
        return _error(
            'All 15 deliverables need text, a URL, or a file before '
            'submission', 400, missing=payload['missing'])
    project.status = 'submitted'
    project.submitted_at = datetime.utcnow()
    project.feedback = None
    project.marks = None
    project.reviewed_at = None
    project.reviewed_by = None
    project.updated_at = datetime.utcnow()
    for deliverable in project.deliverables:
        deliverable.status = 'submitted'
    db.session.commit()
    return jsonify({'simulated': False,
                    'capstone': _capstone_dict(project, student)})


@lasak_increment5_bp.route('/staff/capstone-queue', methods=['GET'])
def staff_capstone_queue():
    admin, is_platform, err = _staff_or_error()
    if err:
        return err
    query = LasakCapstoneProject.query
    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    else:
        query = query.filter(LasakCapstoneProject.status.in_(
            ('submitted', 'under_review')))
    rows = query.order_by(LasakCapstoneProject.submitted_at,
                          LasakCapstoneProject.id).all()
    out = []
    for project in rows:
        if not _can_access_student(admin, is_platform,
                                   project.student_id):
            continue
        student = Student.query.get(project.student_id)
        out.append(_capstone_dict(project, student))
    return jsonify({'simulated': False, 'capstones': out})


def _staff_capstone_or_error(student_id):
    admin, is_platform, err = _staff_or_error()
    if err:
        return None, None, err
    if not _can_access_student(admin, is_platform, student_id):
        return None, None, _error('Student is not assigned to you', 403)
    project = LasakCapstoneProject.query.filter_by(
        student_id=student_id).first()
    if not project:
        return None, None, _error('Capstone not found', 404)
    return admin, project, None


@lasak_increment5_bp.route('/staff/capstone/<int:student_id>',
                           methods=['GET'])
def staff_get_capstone(student_id):
    _admin, project, err = _staff_capstone_or_error(student_id)
    if err:
        return err
    student = Student.query.get(student_id)
    return jsonify({'simulated': False,
                    'capstone': _capstone_dict(project, student)})


@lasak_increment5_bp.route(
    '/staff/capstone/<int:student_id>/start-review', methods=['POST'])
def staff_start_capstone_review(student_id):
    admin, project, err = _staff_capstone_or_error(student_id)
    if err:
        return err
    if project.status != 'submitted':
        return _error(f'Capstone with status "{project.status}" '
                      f'cannot move to under_review', 409)
    project.status = 'under_review'
    project.reviewed_by = admin.id
    project.updated_at = datetime.utcnow()
    _audit(admin, 'capstone.start_review', 'lasak_capstone_project',
           project.id, {'studentId': student_id})
    db.session.commit()
    student = Student.query.get(student_id)
    return jsonify({'simulated': False,
                    'capstone': _capstone_dict(project, student)})


@lasak_increment5_bp.route('/staff/capstone/<int:student_id>/review',
                           methods=['POST'])
def staff_review_capstone(student_id):
    admin, project, err = _staff_capstone_or_error(student_id)
    if err:
        return err
    if project.status not in ('submitted', 'under_review'):
        return _error(f'Capstone with status "{project.status}" '
                      f'cannot be reviewed', 409)
    data = request.get_json(silent=True) or {}
    decision = data.get('decision')
    decision = {'approved': 'approve',
                'revision_required': 'revision'}.get(decision, decision)
    if decision not in ('approve', 'revision'):
        return _error('decision must be approve or revision', 400)
    feedback = (data.get('feedback') or '').strip() \
        if isinstance(data.get('feedback'), str) else None
    if decision == 'revision' and not feedback:
        return _error('feedback is required for revision', 400)
    marks = data.get('marks')
    if marks is not None:
        if isinstance(marks, bool):
            return _error('marks must be an integer 0-100', 400)
        try:
            marks = int(marks)
        except (TypeError, ValueError):
            return _error('marks must be an integer 0-100', 400)
        if not 0 <= marks <= 100:
            return _error('marks must be an integer 0-100', 400)

    project.status = 'approved' if decision == 'approve' \
        else 'revision_required'
    project.feedback = feedback
    project.marks = marks
    project.reviewed_by = admin.id
    project.reviewed_at = datetime.utcnow()
    project.updated_at = datetime.utcnow()
    for deliverable in project.deliverables:
        deliverable.status = project.status
    _audit(admin, 'capstone.review', 'lasak_capstone_project',
           project.id, {'decision': decision, 'marks': marks,
                        'studentId': student_id})
    xp_awarded = 0
    student = Student.query.get(student_id)
    if decision == 'approve':
        if student:
            xp_awarded, _ = award_xp(
                student, CAPSTONE_XP, 'capstone_approved', 'capstone',
                project.id,
                f'xp:student:{student_id}:capstone:approved')
            _sync_student_counters(student)
        notify_student(
            student_id, 'Capstone approved',
            'Your capstone project was approved.'
            + (f' +{xp_awarded} XP.' if xp_awarded else '')
            + (f' Feedback: {feedback}' if feedback else ''),
            kind='capstone')
    else:
        notify_student(
            student_id, 'Capstone revision requested',
            f'Please revise your capstone project. '
            f'Feedback: {feedback}', kind='capstone')
    db.session.commit()
    payload = _capstone_dict(project, student)
    payload['xpAwarded'] = xp_awarded
    return jsonify({'simulated': False, 'capstone': payload})


# ------------------------------------------------------------ certificates
def _certificate_eligibility(student):
    course, module_states, _topics = _states(student)
    modules = ordered_modules(course) if course else []
    completed = sum(1 for m in modules
                    if module_states.get(m.id) == 'completed')
    project = LasakCapstoneProject.query.filter_by(
        student_id=student.id).first()
    capstone_status = project.status if project else 'not_started'
    require_modules = _setting_value_safe(
        'certificate_require_all_modules', True) is not False
    require_capstone = _setting_value_safe(
        'certificate_require_capstone', True) is not False
    modules_ok = bool(modules) and completed == len(modules)
    capstone_ok = capstone_status == 'approved'
    reasons = []
    if require_modules and not modules_ok:
        reasons.append(
            f'Complete all {len(modules)} modules '
            f'({completed}/{len(modules)} completed).')
    if require_capstone and not capstone_ok:
        reasons.append(
            f'Capstone must be approved (current: {capstone_status}).')
    return {
        'eligible': not reasons,
        'courseId': course.id if course else None,
        'courseTitle': course.title if course else None,
        'modulesCompleted': completed,
        'modulesTotal': len(modules),
        'allModulesCompleted': modules_ok,
        'capstoneStatus': capstone_status,
        'capstoneApproved': capstone_ok,
        'requireAllModules': require_modules,
        'requireCapstone': require_capstone,
        'reasons': reasons,
    }


def _certificate_dict(cert, student=None):
    payload = {
        'id': cert.id, 'code': cert.code, 'status': cert.status,
        'studentId': cert.student_id, 'courseId': cert.course_id,
        'courseTitle': cert.course_title,
        'issuedAt': _iso(cert.issued_at),
        'revokedAt': _iso(cert.revoked_at),
        'revokeReason': cert.revoke_reason,
        'verifyPath': f'/api/lasak/verify/{cert.code}',
        'downloadPath': f'/api/lasak/certificates/{cert.code}/download',
    }
    if student is not None:
        payload['studentName'] = student.name
    return payload


def _new_certificate_code():
    # LASAK- + 80 bits of entropy as grouped hex: readable, unguessable.
    raw = secrets.token_hex(10).upper()
    return 'LASAK-' + '-'.join(raw[i:i + 4] for i in range(0, 20, 4))


@lasak_increment5_bp.route('/certificates/eligibility', methods=['GET'])
def certificate_eligibility():
    student, err = _student_or_error()
    if err:
        return err
    existing = LasakCertificate.query.filter_by(
        student_id=student.id, status='issued').first()
    payload = _certificate_eligibility(student)
    payload['certificate'] = _certificate_dict(existing, student) \
        if existing else None
    return jsonify({'simulated': False, 'eligibility': payload})


@lasak_increment5_bp.route('/certificates/issue', methods=['POST'])
def issue_certificate():
    student, err = _student_or_error()
    if err:
        return err
    existing = LasakCertificate.query.filter_by(
        student_id=student.id, status='issued').first()
    if existing:
        # Idempotent: re-issuing returns the same certificate.
        return jsonify({'simulated': False, 'alreadyIssued': True,
                        'certificate': _certificate_dict(existing,
                                                         student)})
    eligibility = _certificate_eligibility(student)
    if not eligibility['eligible']:
        return _error('Certificate requirements are not met yet', 403,
                      eligibility=eligibility)
    cert = LasakCertificate(
        student_id=student.id, course_id=eligibility['courseId'],
        course_title=eligibility['courseTitle'],
        code=_new_certificate_code(), status='issued',
        issued_at=datetime.utcnow(),
        eligibility_snapshot=eligibility)
    db.session.add(cert)
    try:
        db.session.flush()
    except IntegrityError:  # code collision (astronomically unlikely)
        db.session.rollback()
        cert.code = _new_certificate_code()
        db.session.add(cert)
        db.session.flush()
    notify_student(
        student.id, 'Certificate issued',
        f'Your certificate for {cert.course_title} has been issued. '
        f'Verification code: {cert.code}', kind='certificate')
    db.session.commit()
    return jsonify({'simulated': False, 'alreadyIssued': False,
                    'certificate': _certificate_dict(cert, student)}), 201


@lasak_increment5_bp.route('/certificates/mine', methods=['GET'])
def my_certificates():
    student, err = _student_or_error()
    if err:
        return err
    rows = (LasakCertificate.query.filter_by(student_id=student.id)
            .order_by(LasakCertificate.issued_at.desc(),
                      LasakCertificate.id.desc()).all())
    return jsonify({'simulated': False, 'certificates': [
        _certificate_dict(cert, student) for cert in rows]})


def _certificate_pdf(cert, student):
    """Render the certificate PDF in memory with reportlab (already a
    dependency). Increment 7 layout: LASAK navy/gold branding on
    landscape A4, drawn with the canvas API so the border, rules and
    footer sit at fixed positions regardless of name/course length
    (long names/courses wrap via Paragraph). Text is the real record:
    student name, course title, issue date, verification code and
    verify URL (``LASAK_PUBLIC_BASE_URL`` env + ``/verify/<code>``,
    or the ``/verify/<code>`` path when no public base is set). No QR
    code: the ``qrcode`` package is not in requirements."""
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen import canvas
    from reportlab.platypus import Paragraph

    navy = HexColor('#0F172A')       # LASAK surface navy
    navy_soft = HexColor('#1E293B')
    gold = HexColor('#B45309')       # print-safe darkening of #FBBF24
    gold_light = HexColor('#FBBF24')  # LASAK gold accent
    ink = HexColor('#111827')
    muted = HexColor('#475569')

    width, height = landscape(A4)
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=landscape(A4))
    pdf.setTitle('LASAK EDU Certificate')
    pdf.setAuthor('LASAK EDU')

    # Page background + double border (navy outer, gold inner).
    pdf.setFillColor(white)
    pdf.rect(0, 0, width, height, stroke=0, fill=1)
    pdf.setStrokeColor(navy)
    pdf.setLineWidth(3)
    pdf.rect(28, 28, width - 56, height - 56, stroke=1, fill=0)
    pdf.setStrokeColor(gold_light)
    pdf.setLineWidth(1)
    pdf.rect(38, 38, width - 76, height - 76, stroke=1, fill=0)
    # Navy header band inside the border.
    pdf.setFillColor(navy)
    pdf.rect(38, height - 108, width - 76, 70, stroke=0, fill=1)
    pdf.setFillColor(gold_light)
    pdf.rect(38, height - 112, width - 76, 4, stroke=0, fill=1)
    pdf.setFillColor(white)
    pdf.setFont('Helvetica-Bold', 24)
    pdf.drawCentredString(width / 2, height - 78, 'LASAK EDU')
    pdf.setFont('Helvetica', 10)
    pdf.drawCentredString(
        width / 2, height - 96,
        'Digital Marketing with AI Agents')

    def centred_paragraph(text, y_top, font, size, leading, colour,
                          max_width=width - 220):
        style = ParagraphStyle(
            f'cert-{font}-{size}', fontName=font, fontSize=size,
            leading=leading, alignment=1, textColor=colour)
        para = Paragraph(_xml_escape(text), style)
        _w, h = para.wrap(max_width, height)
        para.drawOn(pdf, (width - max_width) / 2, y_top - h)
        return y_top - h

    pdf.setFillColor(gold)
    pdf.setFont('Helvetica-Bold', 30)
    pdf.drawCentredString(width / 2, height - 168,
                          'Certificate of Completion')
    # Gold rule under the title.
    pdf.setStrokeColor(gold_light)
    pdf.setLineWidth(2)
    pdf.line(width / 2 - 90, height - 182, width / 2 + 90,
             height - 182)

    pdf.setFillColor(muted)
    pdf.setFont('Helvetica', 13)
    pdf.drawCentredString(width / 2, height - 214,
                          'This is to certify that')
    y = centred_paragraph(student.name if student else '',
                          height - 228, 'Helvetica-Bold', 30, 36, ink)
    pdf.setStrokeColor(gold_light)
    pdf.setLineWidth(1)
    pdf.line(width / 2 - 200, y - 10, width / 2 + 200, y - 10)
    pdf.setFillColor(muted)
    pdf.setFont('Helvetica', 13)
    pdf.drawCentredString(width / 2, y - 36,
                          'has successfully completed')
    y = centred_paragraph(cert.course_title or '', y - 48,
                          'Helvetica-Bold', 20, 26, navy_soft)

    issued = cert.issued_at.strftime('%d %B %Y') if cert.issued_at \
        else ''
    base_url = (os.environ.get('LASAK_PUBLIC_BASE_URL') or '').strip()
    verify_text = (f'{base_url.rstrip("/")}/verify/{cert.code}'
                   if base_url else f'/verify/{cert.code}')
    # Footer block pinned above the inner border.
    pdf.setFillColor(ink)
    pdf.setFont('Helvetica', 12)
    pdf.drawCentredString(width / 2, 118, f'Issued on {issued}')
    pdf.setFont('Helvetica-Bold', 12)
    pdf.drawCentredString(width / 2, 98,
                          f'Verification code: {cert.code}')
    pdf.setFillColor(muted)
    pdf.setFont('Helvetica', 11)
    pdf.drawCentredString(width / 2, 80, f'Verify at {verify_text}')

    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return buffer


@lasak_increment5_bp.route('/certificates/<code>/download',
                           methods=['GET'])
def download_certificate(code):
    if current_identity() is None:
        return _error('Authentication required', 401)
    cert = LasakCertificate.query.filter_by(code=code).first()
    if not cert:
        return _error('Certificate not found', 404)
    is_owner = current_role() == 'student' \
        and current_user_id() == cert.student_id
    if not is_owner and not is_admin_role(current_role()):
        return _error('Certificate belongs to another student', 403)
    if cert.status != 'issued':
        return _error('Certificate has been revoked', 410)
    student = Student.query.get(cert.student_id)
    return send_file(_certificate_pdf(cert, student),
                     as_attachment=True,
                     download_name=f'lasak-certificate-{cert.code}.pdf',
                     mimetype='application/pdf')


@lasak_increment5_bp.route('/verify/<code>', methods=['GET'])
def verify_certificate(code):
    """PUBLIC verification: name, course, issued date, status only.
    No email, ids, marks, or eligibility details."""
    cert = LasakCertificate.query.filter_by(code=code).first()
    if not cert:
        return _error('Certificate not found', 404)
    student = Student.query.get(cert.student_id)
    return jsonify({
        'valid': cert.status == 'issued',
        'status': cert.status,
        'code': cert.code,
        'studentName': student.name if student else None,
        'courseTitle': cert.course_title,
        'issuedAt': _iso(cert.issued_at),
    })


@lasak_increment5_bp.route('/admin/certificates/<code>/revoke',
                           methods=['POST'])
def revoke_certificate(code):
    admin, err = _admin_or_error()
    if err:
        return err
    cert = LasakCertificate.query.filter_by(code=code).first()
    if not cert:
        return _error('Certificate not found', 404)
    if cert.status == 'revoked':
        return _error('Certificate is already revoked', 409)
    data = request.get_json(silent=True) or {}
    reason = (data.get('reason') or '').strip() \
        if isinstance(data.get('reason'), str) else None
    cert.status = 'revoked'
    cert.revoked_at = datetime.utcnow()
    cert.revoke_reason = reason
    cert.revoked_by = admin.id if admin else current_user_id()
    cert.updated_at = datetime.utcnow()
    _audit(admin, 'certificate.revoke', 'lasak_certificate', cert.id,
           {'code': cert.code, 'studentId': cert.student_id,
            'reason': reason})
    notify_student(
        cert.student_id, 'Certificate revoked',
        f'Your certificate {cert.code} has been revoked.'
        + (f' Reason: {reason}' if reason else ''),
        kind='certificate')
    db.session.commit()
    student = Student.query.get(cert.student_id)
    return jsonify({'simulated': False,
                    'certificate': _certificate_dict(cert, student)})


# ------------------------------------------- notification PUT aliases
# GET /notifications and POST read/read-all already exist in
# lasak_activities; these PUT aliases complete the REST contract
# without duplicating those routes.
@lasak_increment5_bp.route('/notifications/<int:notification_id>/read',
                           methods=['PUT'])
def read_notification_put(notification_id):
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


@lasak_increment5_bp.route('/notifications/read-all', methods=['PUT'])
def read_all_notifications_put():
    student, err = _student_or_error()
    if err:
        return err
    updated = Notification.query.filter_by(
        student_id=student.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'updated': updated, 'unreadCount': 0})


# --------------------------------------------------- admin content editors
# Platform-admin only; every mutation is audit-logged. ``status`` is
# student visibility (draft/published/archived); ``contentStatus`` is
# the Increment 6 verification state (draft/verified/published, plus
# legacy 'archived'). The two are independent: seeded content is
# visible (status='published') but unverified
# (contentStatus='draft') until verified through the review queue
# below. Prefer the verify endpoint over setting contentStatus
# directly here, so verified_by/at/note and audit stay consistent.
def _lesson_dict(lesson):
    return {
        'id': lesson.id, 'topicId': lesson.topic_id,
        'kind': lesson.kind, 'title': lesson.title,
        'bodyMd': lesson.body_md, 'concept': lesson.concept,
        'keyPoints': lesson.key_points or [],
        'example': lesson.example, 'videoUrl': lesson.video_url,
        'resources': lesson.resources or [],
        'orderIndex': lesson.order_index, 'status': lesson.status,
        'contentStatus': lesson.content_status,
        'verifiedBy': lesson.verified_by,
        'verifiedAt': _iso(lesson.verified_at),
        'verificationNote': lesson.verification_note,
        'createdAt': _iso(lesson.created_at),
        'updatedAt': _iso(lesson.updated_at),
    }


_LESSON_TEXT_FIELDS = {
    'title': 'title', 'bodyMd': 'body_md', 'body_md': 'body_md',
    'body': 'body_md', 'content': 'body_md',
    'concept': 'concept', 'example': 'example',
    'videoUrl': 'video_url', 'video_url': 'video_url',
}


def _valid_video_url(url):
    """True for an https YouTube/Vimeo URL with no credentials.

    Empty/None means 'no video' and is handled by the caller.
    javascript:/data:/http and non-allowlisted hosts are rejected.
    """
    if not isinstance(url, str) or len(url) > 500:
        return False
    if url != url.strip() or any(ord(c) < 32 for c in url):
        return False
    parsed = urlparse(url)
    return (parsed.scheme == 'https'
            and (parsed.hostname or '').lower() in VIDEO_URL_HOSTS
            and not parsed.username and not parsed.password)


def _apply_lesson_fields(lesson, data, creating=False):
    """Validate + apply lesson fields. Returns error response or None."""
    # Validate videoUrl before mutating anything.
    for field in ('videoUrl', 'video_url'):
        if field in data and data[field] not in (None, ''):
            if not _valid_video_url(data[field]):
                return _error(
                    'videoUrl must be an https YouTube or Vimeo URL '
                    f'(hosts: {sorted(VIDEO_URL_HOSTS)})', 400)
    if 'kind' in data or creating:
        if data.get('kind') not in TOPIC_STEPS:
            return _error(f'kind must be one of {list(TOPIC_STEPS)}',
                          400)
        lesson.kind = data['kind']
    for field, attr in _LESSON_TEXT_FIELDS.items():
        if field in data:
            if data[field] is not None and not isinstance(data[field],
                                                          str):
                return _error(f'{field} must be text', 400)
            setattr(lesson, attr, data[field])
    if not lesson.video_url:
        lesson.video_url = None
    if not (lesson.title or '').strip():
        return _error('title is required', 400)
    for field, attr in (('keyPoints', 'key_points'),
                        ('key_points', 'key_points'),
                        ('resources', 'resources')):
        if field in data:
            if not isinstance(data[field], list):
                return _error(f'{field} must be a list', 400)
            setattr(lesson, attr, data[field])
    order = data.get('orderIndex', data.get('order_index'))
    if order is not None:
        if isinstance(order, bool) or not isinstance(order, int):
            return _error('orderIndex must be an integer', 400)
        lesson.order_index = order
    if data.get('status') is not None:
        if data['status'] not in CONTENT_STATUSES:
            return _error(
                f'status must be one of {list(CONTENT_STATUSES)}', 400)
        lesson.status = data['status']
    content_status = data.get('contentStatus',
                              data.get('content_status'))
    if content_status is not None:
        allowed = VERIFICATION_STATUSES + ('archived',)
        if content_status not in allowed:
            return _error(
                f'contentStatus must be one of {list(allowed)}', 400)
        lesson.content_status = content_status
    return None


@lasak_increment5_bp.route('/admin/lessons', methods=['GET', 'POST'])
def admin_lessons():
    admin, err = _admin_or_error()
    if err:
        return err
    if request.method == 'GET':
        topic_id = request.args.get('topic_id',
                                    request.args.get('topicId'))
        query = LasakLesson.query
        if topic_id:
            try:
                query = query.filter_by(topic_id=int(topic_id))
            except ValueError:
                return _error('topic_id must be an integer', 400)
        rows = query.order_by(LasakLesson.topic_id,
                              LasakLesson.order_index,
                              LasakLesson.id).all()
        return jsonify({'simulated': False,
                        'lessons': [_lesson_dict(r) for r in rows]})
    data = request.get_json(silent=True) or {}
    topic_id = data.get('topicId', data.get('topic_id'))
    topic = LasakTopic.query.get(topic_id) \
        if isinstance(topic_id, int) else None
    if not topic:
        return _error('topicId must be an existing topic', 400)
    lesson = LasakLesson(topic_id=topic.id, status='draft')
    err = _apply_lesson_fields(lesson, data, creating=True)
    if err:
        return err
    if LasakLesson.query.filter_by(topic_id=topic.id,
                                   kind=lesson.kind).first():
        return _error('A lesson of this kind already exists for the '
                      'topic', 409)
    db.session.add(lesson)
    db.session.flush()
    _audit(admin, 'lesson.create', 'lasak_lesson', lesson.id,
           {'topicId': topic.id, 'kind': lesson.kind,
            'title': lesson.title, 'status': lesson.status})
    db.session.commit()
    return jsonify({'simulated': False,
                    'lesson': _lesson_dict(lesson)}), 201


@lasak_increment5_bp.route('/admin/lessons/<int:lesson_id>',
                           methods=['GET', 'PATCH', 'DELETE'])
def admin_lesson_detail(lesson_id):
    admin, err = _admin_or_error()
    if err:
        return err
    lesson = LasakLesson.query.get(lesson_id)
    if not lesson:
        return _error('Lesson not found', 404)
    if request.method == 'GET':
        return jsonify({'simulated': False,
                        'lesson': _lesson_dict(lesson)})
    if request.method == 'DELETE':
        snapshot = {'topicId': lesson.topic_id, 'kind': lesson.kind,
                    'title': lesson.title}
        _audit(admin, 'lesson.delete', 'lasak_lesson', lesson.id,
               snapshot)
        db.session.delete(lesson)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return _error('Lesson is referenced by student progress '
                          'and cannot be deleted; set status to '
                          'archived instead', 409)
        return jsonify({'simulated': False, 'deleted': True,
                        'id': lesson_id})
    data = request.get_json(silent=True) or {}
    if not data:
        return _error('Provide fields to update', 400)
    err = _apply_lesson_fields(lesson, data)
    if err:
        db.session.rollback()
        return err
    clash = LasakLesson.query.filter(
        LasakLesson.topic_id == lesson.topic_id,
        LasakLesson.kind == lesson.kind,
        LasakLesson.id != lesson.id).first()
    if clash:
        db.session.rollback()
        return _error('A lesson of this kind already exists for the '
                      'topic', 409)
    lesson.updated_at = datetime.utcnow()
    _audit(admin, 'lesson.update', 'lasak_lesson', lesson.id,
           {'changed': sorted(data.keys()), 'status': lesson.status})
    db.session.commit()
    return jsonify({'simulated': False,
                    'lesson': _lesson_dict(lesson)})


def _question_dict(question):
    # Admin-only serializer: includes the correct answer, which the
    # student-facing serializers never expose before submission.
    # Questions have no visibility status; mirror the parent
    # activity's, but contentStatus is the question's own
    # verification state (Increment 6).
    activity = LasakActivity.query.get(question.activity_id)
    return {
        'id': question.id, 'activityId': question.activity_id,
        'topicId': activity.topic_id if activity else None,
        'type': question.type, 'prompt': question.prompt,
        'options': question.options, 'correct': question.correct,
        'correctAnswer': question.correct,
        'explanation': question.explanation,
        'skillCode': question.skill_code, 'points': question.points,
        'orderIndex': question.order_index,
        'status': activity.status if activity else 'draft',
        'contentStatus': question.content_status,
        'verifiedBy': question.verified_by,
        'verifiedAt': _iso(question.verified_at),
        'verificationNote': question.verification_note,
    }


def _apply_question_fields(question, data, creating=False):
    if 'type' in data or creating:
        if data.get('type') not in QUESTION_TYPES:
            return _error(f'type must be one of {list(QUESTION_TYPES)}',
                          400)
        question.type = data['type']
    prompt = data.get('prompt', data.get('question', data.get('text')))
    if prompt is not None or creating:
        if not isinstance(prompt, str) or not prompt.strip():
            return _error('prompt is required', 400)
        question.prompt = prompt
    if 'options' in data:
        if data['options'] is not None and not isinstance(
                data['options'], (list, dict)):
            return _error('options must be a list or object', 400)
        options = data['options']
        if isinstance(options, list) and options and all(
                isinstance(o, str) for o in options):
            # Editor UIs may send plain labels; store the canonical
            # [{id, label}] shape the scorer expects.
            options = [{'id': chr(97 + i) if i < 26 else str(i),
                        'label': label}
                       for i, label in enumerate(options)]
        question.options = options
    correct = data.get('correct', data.get(
        'correctAnswer', data.get('correct_answer',
                                  data.get('answer'))))
    if correct is not None:
        # A correct answer given as an option label maps to its id.
        if isinstance(correct, str) and isinstance(
                question.options, list):
            for option in question.options:
                if isinstance(option, dict) \
                        and option.get('label') == correct:
                    correct = option.get('id')
                    break
        question.correct = correct
    if 'explanation' in data:
        if data['explanation'] is not None and not isinstance(
                data['explanation'], str):
            return _error('explanation must be text', 400)
        question.explanation = data['explanation']
    skill = data.get('skillCode', data.get('skill_code'))
    if skill is not None:
        if not isinstance(skill, str) or len(skill) > 40:
            return _error('skillCode must be text up to 40 characters',
                          400)
        question.skill_code = skill
    if 'points' in data:
        points = data['points']
        if isinstance(points, bool) or not isinstance(points, int) \
                or not 0 <= points <= 1000:
            return _error('points must be an integer 0-1000', 400)
        question.points = points
    order = data.get('orderIndex', data.get('order_index'))
    if order is not None:
        if isinstance(order, bool) or not isinstance(order, int):
            return _error('orderIndex must be an integer', 400)
        question.order_index = order
    content_status = data.get('contentStatus',
                              data.get('content_status'))
    if content_status is not None:
        allowed = VERIFICATION_STATUSES + ('archived',)
        if content_status not in allowed:
            return _error(
                f'contentStatus must be one of {list(allowed)}', 400)
        question.content_status = content_status
    return None


@lasak_increment5_bp.route(
    '/admin/activities/<int:activity_id>/questions',
    methods=['GET', 'POST'])
def admin_activity_questions(activity_id):
    admin, err = _admin_or_error()
    if err:
        return err
    activity = LasakActivity.query.get(activity_id)
    if not activity:
        return _error('Activity not found', 404)
    if request.method == 'GET':
        rows = (LasakActivityQuestion.query
                .filter_by(activity_id=activity.id)
                .order_by(LasakActivityQuestion.order_index,
                          LasakActivityQuestion.id).all())
        return jsonify({'simulated': False, 'questions': [
            _question_dict(r) for r in rows]})
    data = request.get_json(silent=True) or {}
    question = LasakActivityQuestion(activity_id=activity.id)
    err = _apply_question_fields(question, data, creating=True)
    if err:
        return err
    db.session.add(question)
    db.session.flush()
    _audit(admin, 'question.create', 'lasak_activity_question',
           question.id, {'activityId': activity.id,
                         'type': question.type})
    db.session.commit()
    return jsonify({'simulated': False,
                    'question': _question_dict(question)}), 201


@lasak_increment5_bp.route('/admin/questions',
                           methods=['GET', 'POST'])
def admin_questions():
    admin, err = _admin_or_error()
    if err:
        return err
    if request.method == 'GET':
        query = LasakActivityQuestion.query
        activity_id = request.args.get(
            'activity_id', request.args.get('activityId'))
        if activity_id:
            try:
                query = query.filter_by(activity_id=int(activity_id))
            except ValueError:
                return _error('activity_id must be an integer', 400)
        rows = query.order_by(LasakActivityQuestion.activity_id,
                              LasakActivityQuestion.order_index,
                              LasakActivityQuestion.id).all()
        return jsonify({'simulated': False, 'questions': [
            _question_dict(r) for r in rows]})
    data = request.get_json(silent=True) or {}
    activity_id = data.get('activityId', data.get('activity_id'))
    activity = LasakActivity.query.get(activity_id) \
        if isinstance(activity_id, int) else None
    if not activity:
        return _error('activityId must be an existing activity', 400)
    question = LasakActivityQuestion(activity_id=activity.id)
    err = _apply_question_fields(question, data, creating=True)
    if err:
        return err
    db.session.add(question)
    db.session.flush()
    _audit(admin, 'question.create', 'lasak_activity_question',
           question.id, {'activityId': activity.id,
                         'type': question.type})
    db.session.commit()
    return jsonify({'simulated': False,
                    'question': _question_dict(question)}), 201


@lasak_increment5_bp.route('/admin/questions/<int:question_id>',
                           methods=['GET', 'PATCH', 'DELETE'])
def admin_question_detail(question_id):
    admin, err = _admin_or_error()
    if err:
        return err
    question = LasakActivityQuestion.query.get(question_id)
    if not question:
        return _error('Question not found', 404)
    if request.method == 'GET':
        return jsonify({'simulated': False,
                        'question': _question_dict(question)})
    if request.method == 'DELETE':
        _audit(admin, 'question.delete', 'lasak_activity_question',
               question.id, {'activityId': question.activity_id,
                             'type': question.type})
        db.session.delete(question)
        db.session.commit()
        return jsonify({'simulated': False, 'deleted': True,
                        'id': question_id})
    data = request.get_json(silent=True) or {}
    if not data:
        return _error('Provide fields to update', 400)
    err = _apply_question_fields(question, data)
    if err:
        db.session.rollback()
        return err
    _audit(admin, 'question.update', 'lasak_activity_question',
           question.id, {'changed': sorted(data.keys())})
    db.session.commit()
    return jsonify({'simulated': False,
                    'question': _question_dict(question)})


def _activity_admin_dict(activity):
    return {
        'id': activity.id, 'topicId': activity.topic_id,
        'moduleId': activity.module_id, 'kind': activity.kind,
        'title': activity.title, 'instructions': activity.instructions,
        'passingScore': activity.passing_score,
        'xpReward': activity.xp_reward,
        'maxAttempts': activity.max_attempts,
        'status': activity.status,
        'contentStatus': activity.content_status,
        'verifiedBy': activity.verified_by,
        'verifiedAt': _iso(activity.verified_at),
        'verificationNote': activity.verification_note,
        'questionCount': LasakActivityQuestion.query.filter_by(
            activity_id=activity.id).count(),
        'createdAt': _iso(activity.created_at),
        'updatedAt': _iso(activity.updated_at),
    }


@lasak_increment5_bp.route('/admin/activities', methods=['GET'])
def admin_activities():
    _admin, err = _admin_or_error()
    if err:
        return err
    query = LasakActivity.query
    module_id = request.args.get('module_id',
                                 request.args.get('moduleId'))
    if module_id:
        try:
            query = query.filter_by(module_id=int(module_id))
        except ValueError:
            return _error('module_id must be an integer', 400)
    if request.args.get('kind'):
        query = query.filter_by(kind=request.args['kind'])
    rows = query.order_by(LasakActivity.module_id,
                          LasakActivity.id).all()
    return jsonify({'simulated': False, 'activities': [
        _activity_admin_dict(r) for r in rows]})


@lasak_increment5_bp.route('/admin/activities/<int:activity_id>',
                           methods=['GET', 'PATCH'])
def admin_activity_detail(activity_id):
    admin, err = _admin_or_error()
    if err:
        return err
    activity = LasakActivity.query.get(activity_id)
    if not activity:
        return _error('Activity not found', 404)
    if request.method == 'GET':
        return jsonify({'simulated': False,
                        'activity': _activity_admin_dict(activity)})
    data = request.get_json(silent=True) or {}
    if not data:
        return _error('Provide fields to update', 400)
    for field, attr in (('title', 'title'),
                        ('instructions', 'instructions')):
        if field in data:
            if data[field] is not None and not isinstance(data[field],
                                                          str):
                return _error(f'{field} must be text', 400)
            setattr(activity, attr, data[field])
    if not (activity.title or '').strip():
        db.session.rollback()
        return _error('title is required', 400)
    for field, attr, lo, hi in (
            ('passingScore', 'passing_score', 0, 100),
            ('passing_score', 'passing_score', 0, 100),
            ('xpReward', 'xp_reward', 0, 10000),
            ('xp_reward', 'xp_reward', 0, 10000),
            ('maxAttempts', 'max_attempts', 0, 100),
            ('max_attempts', 'max_attempts', 0, 100)):
        if field in data:
            value = data[field]
            if isinstance(value, bool) or not isinstance(value, int) \
                    or not lo <= value <= hi:
                db.session.rollback()
                return _error(f'{field} must be an integer {lo}-{hi}',
                              400)
            setattr(activity, attr, value)
    if 'status' in data:
        if data['status'] not in CONTENT_STATUSES:
            db.session.rollback()
            return _error(
                f'status must be one of {list(CONTENT_STATUSES)}', 400)
        activity.status = data['status']
    content_status = data.get('contentStatus',
                              data.get('content_status'))
    if content_status is not None:
        allowed = VERIFICATION_STATUSES + ('archived',)
        if content_status not in allowed:
            db.session.rollback()
            return _error('contentStatus must be one of '
                          f'{list(allowed)}', 400)
        activity.content_status = content_status
    activity.updated_at = datetime.utcnow()
    _audit(admin, 'activity.update', 'lasak_activity', activity.id,
           {'changed': sorted(data.keys()), 'status': activity.status,
            'contentStatus': activity.content_status,
            'passingScore': activity.passing_score})
    db.session.commit()
    return jsonify({'simulated': False,
                    'activity': _activity_admin_dict(activity)})


# Rubrics: per-simulation passing-score overrides stored in
# LasakSetting (``rubric:<slug>``) and honoured by sim submit above.
def _rubric_dict(slug):
    override = _rubric_passing_score(slug)
    return {'slug': slug, 'passingScore': override or 70,
            'defaultPassingScore': 70,
            'overridden': override is not None}


def _rubric_slug_key(slug):
    return slug.replace('-', '_')


def _known_rubric_slug(slug):
    slug = _rubric_slug_key(slug)
    registry = _p1_registry()
    if registry is not None:
        return slug in registry or slug == 'google_ads'
    return slug in KNOWN_SIM_SLUGS or slug == 'google_ads'


@lasak_increment5_bp.route('/admin/rubrics', methods=['GET'])
def admin_rubrics():
    _admin, err = _admin_or_error()
    if err:
        return err
    registry = _p1_registry()
    slugs = list(registry.keys()) if registry else list(KNOWN_SIM_SLUGS)
    return jsonify({'simulated': False, 'rubrics': [
        _rubric_dict(slug) for slug in slugs]})


@lasak_increment5_bp.route('/admin/rubrics/<slug>',
                           methods=['GET', 'PATCH', 'DELETE'])
def admin_rubric_detail(slug):
    admin, err = _admin_or_error()
    if err:
        return err
    if not _known_rubric_slug(slug):
        return _error('Unknown simulation slug', 404)
    slug = _rubric_slug_key(slug)
    if request.method == 'GET':
        return jsonify({'simulated': False,
                        'rubric': _rubric_dict(slug)})
    key = f'rubric:{slug}'
    row = LasakSetting.query.filter_by(key=key).first()
    if request.method == 'DELETE':
        if row is not None:
            db.session.delete(row)
            _audit(admin, 'rubric.delete', 'lasak_settings', None,
                   {'slug': slug})
            db.session.commit()
        return jsonify({'simulated': False,
                        'rubric': _rubric_dict(slug)})
    data = request.get_json(silent=True) or {}
    score = data.get('passingScore', data.get('passing_score'))
    if isinstance(score, bool) or not isinstance(score, (int, float)) \
            or not 0 <= score <= 100:
        return _error('passingScore must be a number 0-100', 400)
    if row is None:
        row = LasakSetting(key=key)
        db.session.add(row)
    row.value = {'passingScore': score}
    row.updated_by = admin.id if admin else current_user_id()
    row.updated_at = datetime.utcnow()
    _audit(admin, 'rubric.update', 'lasak_settings', None,
           {'slug': slug, 'passingScore': score})
    db.session.commit()
    return jsonify({'simulated': False, 'rubric': _rubric_dict(slug)})


# --------------------------------------- admin content verification (Inc 6)
# Platform-admin only; every transition is audit-logged.
#
# State machine on content_status (verification state), independent of
# the student-visibility ``status`` column where one exists:
#   verify:    draft     -> verified   (visibility unchanged, so
#                                       already-visible seeded draft
#                                       content stays visible)
#   publish:   verified  -> published  (status := 'published')
#   unpublish: published -> verified   (status := 'draft', hidden;
#                                       verification is retained)
#   reject:    verified|published|archived -> draft
#                                       (status := 'draft', hidden;
#                                       verified_by/at cleared; a
#                                       note is required)
# Anything else is 409. Questions have no visibility status; their
# parent activity's status gates student access, so publish/reject of
# a question only changes its verification state.
_CONTENT_KINDS = {
    'lesson': (LasakLesson, 'lasak_lesson'),
    'question': (LasakActivityQuestion, 'lasak_activity_question'),
    'activity': (LasakActivity, 'lasak_activity'),
    'assignment': (LasakAssignment, 'lasak_assignment'),
}
_CONTENT_KIND_ALIASES = {'lessons': 'lesson', 'questions': 'question',
                         'activities': 'activity',
                         'assignments': 'assignment',
                         # Boss challenges are activities with
                         # kind='boss'; the alias lets UIs filter /
                         # verify them as their own kind.
                         'boss': 'activity'}
_VERIFY_TRANSITIONS = {
    'verify': ({'draft'}, 'verified'),
    'publish': ({'verified'}, 'published'),
    'unpublish': ({'published'}, 'verified'),
    'reject': ({'verified', 'published', 'archived'}, 'draft'),
}


def _content_context(kind, row, topics=None, modules=None,
                     activities=None):
    """(module, topic, activity) context for a content row.

    Optional id->row maps avoid N+1 queries in list endpoints."""
    def _get(model, row_id, cache):
        if row_id is None:
            return None
        if cache is not None:
            return cache.get(row_id)
        return model.query.get(row_id)

    topic = activity = module = None
    if kind == 'lesson':
        topic = _get(LasakTopic, row.topic_id, topics)
        module = _get(LasakModule, topic.module_id if topic else None,
                      modules)
    elif kind == 'question':
        activity = _get(LasakActivity, row.activity_id, activities)
        if activity is not None:
            topic = _get(LasakTopic, activity.topic_id, topics)
            module = _get(LasakModule, activity.module_id, modules)
    elif kind == 'activity':
        activity = row
        topic = _get(LasakTopic, row.topic_id, topics)
        module = _get(LasakModule, row.module_id, modules)
    elif kind == 'assignment':
        module = _get(LasakModule, row.module_id, modules)
    return module, topic, activity


def _content_item_dict(kind, row, topics=None, modules=None,
                       activities=None):
    module, topic, activity = _content_context(
        kind, row, topics, modules, activities)
    if kind == 'question':
        title = (row.prompt or '')[:200]
    else:
        title = row.title
    item = {
        'kind': kind, 'id': row.id, 'title': title,
        # Questions mirror the parent activity's visibility status.
        'status': getattr(row, 'status', None) or (
            activity.status if activity else 'draft'),
        'contentStatus': row.content_status,
        'verificationStatus': row.content_status,
        'verifiedBy': row.verified_by,
        'verifiedAt': _iso(row.verified_at),
        'verificationNote': row.verification_note,
        'moduleId': module.id if module else None,
        'moduleNumber': module.number if module else None,
        'moduleCode': module.code if module else None,
        'moduleTitle': module.title if module else None,
        'topicId': topic.id if topic else None,
        'topicTitle': topic.title if topic else None,
        'activityId': activity.id if activity else None,
        'activityTitle': activity.title if activity else None,
        'createdAt': _iso(getattr(row, 'created_at', None)),
        'updatedAt': _iso(getattr(row, 'updated_at', None)),
    }
    if kind == 'lesson':
        item['lessonKind'] = row.kind
        item['videoUrl'] = row.video_url
    if kind == 'activity':
        item['activityKind'] = row.kind
        item['questionCount'] = len(row.questions)
    if kind == 'question':
        item['questionType'] = row.type
        item['prompt'] = row.prompt
    return item


def _allowed_verify_actions(content_status):
    return sorted(action for action, (sources, _target)
                  in _VERIFY_TRANSITIONS.items()
                  if content_status in sources)


@lasak_increment5_bp.route('/admin/content/review-queue',
                           methods=['GET'])
def admin_content_review_queue():
    """Paginated content needing verification (default: draft).

    Query: kind=lesson|question|activity|assignment (omit for all),
    status=draft|verified|published|archived|all (default draft;
    'unverified' is an alias for draft), moduleId/moduleNumber,
    page (default 1), perPage (default 20, max 100; per_page/limit
    accepted as aliases).
    """
    _admin, err = _admin_or_error()
    if err:
        return err
    kind = request.args.get('kind')
    boss_only = kind == 'boss'
    if kind:
        kind = _CONTENT_KIND_ALIASES.get(kind, kind)
        if kind not in _CONTENT_KINDS:
            return _error('kind must be one of '
                          f'{sorted(_CONTENT_KINDS)} or boss', 400)
    status = request.args.get('status', 'draft')
    if status == 'unverified':
        status = 'draft'
    if status not in VERIFICATION_STATUSES + ('archived', 'all'):
        return _error('status must be one of draft, verified, '
                      'published, archived, all', 400)
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get(
            'perPage', request.args.get(
                'per_page', request.args.get('limit', 20))))
        module_id = request.args.get('moduleId',
                                     request.args.get('module_id'))
        module_number = request.args.get(
            'moduleNumber', request.args.get('module_number'))
        module_id = int(module_id) if module_id else None
        module_number = int(module_number) if module_number else None
    except (TypeError, ValueError):
        return _error('page/perPage/moduleId/moduleNumber must be '
                      'integers', 400)
    if page < 1 or not 1 <= per_page <= 100:
        return _error('page must be >= 1 and perPage 1-100', 400)

    topics = {t.id: t for t in LasakTopic.query.all()}
    modules = {m.id: m for m in LasakModule.query.all()}
    activities = {a.id: a for a in LasakActivity.query.all()}
    kinds = [kind] if kind else list(_CONTENT_KINDS)
    items = []
    counts_by_kind = {}
    for one_kind in kinds:
        model = _CONTENT_KINDS[one_kind][0]
        query = model.query
        if status != 'all':
            query = query.filter(model.content_status == status)
        if boss_only:
            query = query.filter(model.kind == 'boss')
        rows = query.order_by(model.id).all()
        kind_items = [_content_item_dict(one_kind, row, topics,
                                         modules, activities)
                      for row in rows]
        if module_id is not None:
            kind_items = [i for i in kind_items
                          if i['moduleId'] == module_id]
        if module_number is not None:
            kind_items = [i for i in kind_items
                          if i['moduleNumber'] == module_number]
        counts_by_kind['boss' if boss_only else one_kind] = \
            len(kind_items)
        items.extend(kind_items)
    kind_order = {name: i for i, name in enumerate(_CONTENT_KINDS)}
    items.sort(key=lambda i: (i['moduleNumber'] is None,
                              i['moduleNumber'] or 0,
                              kind_order[i['kind']], i['id']))
    total = len(items)
    start = (page - 1) * per_page
    return jsonify({
        'simulated': False,
        'items': items[start:start + per_page],
        'total': total, 'page': page, 'perPage': per_page,
        'totalPages': (total + per_page - 1) // per_page if total
        else 0,
        'countsByKind': counts_by_kind,
        'filters': {'kind': 'boss' if boss_only else kind,
                    'status': status,
                    'moduleId': module_id,
                    'moduleNumber': module_number},
    })


@lasak_increment5_bp.route(
    '/admin/content/<kind>/<int:item_id>/verify', methods=['POST'])
def admin_content_verify(kind, item_id):
    """Apply one verification transition. Body: {action, note}.

    action=verify|publish|unpublish|reject (see state machine above).
    Invalid transitions are 409; reject requires a non-empty note.
    """
    admin, err = _admin_or_error()
    if err:
        return err
    kind = _CONTENT_KIND_ALIASES.get(kind, kind)
    if kind not in _CONTENT_KINDS:
        return _error('kind must be one of '
                      f'{sorted(_CONTENT_KINDS)}', 400)
    model, entity_type = _CONTENT_KINDS[kind]
    row = model.query.get(item_id)
    if not row:
        return _error(f'{kind.capitalize()} not found', 404)
    data = request.get_json(silent=True) or {}
    action = data.get('action')
    if action not in _VERIFY_TRANSITIONS:
        return _error('action must be one of '
                      f'{sorted(_VERIFY_TRANSITIONS)}', 400)
    note = data.get('note')
    if note is not None and (not isinstance(note, str)
                             or len(note) > 2000):
        return _error('note must be text up to 2000 characters', 400)
    note = note.strip() if isinstance(note, str) else None
    if action == 'reject' and not note:
        return _error('A note is required when rejecting content', 400)
    sources, target = _VERIFY_TRANSITIONS[action]
    previous = row.content_status
    if previous not in sources:
        return _error(
            f'Cannot {action} content in state {previous!r}; '
            f'allowed actions: '
            f'{_allowed_verify_actions(previous) or "none"}',
            409, action=action, contentStatus=previous,
            allowedActions=_allowed_verify_actions(previous))
    row.content_status = target
    if note:
        row.verification_note = note
    if action == 'verify':
        row.verified_by = admin.id if admin else current_user_id()
        row.verified_at = datetime.utcnow()
    elif action == 'publish':
        if hasattr(row, 'status'):
            row.status = 'published'
        if row.verified_by is None:
            row.verified_by = admin.id if admin else current_user_id()
            row.verified_at = datetime.utcnow()
    elif action == 'unpublish':
        if hasattr(row, 'status'):
            row.status = 'draft'
    elif action == 'reject':
        if hasattr(row, 'status'):
            row.status = 'draft'
        row.verified_by = None
        row.verified_at = None
    if hasattr(row, 'updated_at'):
        row.updated_at = datetime.utcnow()
    _audit(admin, f'content.{action}', entity_type, row.id,
           {'kind': kind, 'from': previous, 'to': target,
            'status': getattr(row, 'status', None), 'note': note})
    db.session.commit()
    return jsonify({
        'simulated': False, 'kind': kind, 'id': row.id,
        'action': action, 'previousContentStatus': previous,
        'contentStatus': row.content_status,
        'status': getattr(row, 'status', None),
        'allowedActions': _allowed_verify_actions(row.content_status),
        'item': _content_item_dict(kind, row),
    })


def _simulation_modules():
    """{module_number: [simulation slugs]} from the p1 registry plus
    google_ads (module 06); falls back to the known mapping."""
    mapping = {}
    registry = _p1_registry()
    if registry:
        for slug, entry in registry.items():
            number = entry.get('module_number') \
                if isinstance(entry, dict) else None
            if number:
                mapping.setdefault(number, []).append(slug)
        mapping.setdefault(6, [])
        if 'google_ads' not in mapping[6]:
            mapping[6].append('google_ads')
    else:
        for slug, number in SIM_MODULE_FALLBACK.items():
            mapping.setdefault(number, []).append(slug)
    for slugs in mapping.values():
        slugs.sort()
    return mapping


def _verification_counts(rows):
    counts = {'total': len(rows), 'draft': 0, 'verified': 0,
              'published': 0, 'archived': 0}
    for row in rows:
        state = row.content_status
        counts[state if state in counts else 'draft'] += 1
    # Published content has passed verification, so percentVerified
    # counts verified + published.
    verified_or_published = counts['verified'] + counts['published']
    counts['verifiedOrPublished'] = verified_or_published
    counts['percentVerified'] = (
        round(100.0 * verified_or_published / counts['total'], 1)
        if counts['total'] else 0.0)
    counts['percentPublished'] = (
        round(100.0 * counts['published'] / counts['total'], 1)
        if counts['total'] else 0.0)
    return counts


@lasak_increment5_bp.route('/admin/content/completeness',
                           methods=['GET'])
def admin_content_completeness():
    """Per-module content coverage + verification progress (18
    modules when seeded), with totals. percentVerified counts
    verified + published over all lessons/questions/activities/
    assignments in the module."""
    _admin, err = _admin_or_error()
    if err:
        return err
    modules = LasakModule.query.order_by(LasakModule.number,
                                         LasakModule.id).all()
    topics = LasakTopic.query.all()
    lessons = LasakLesson.query.all()
    activities = LasakActivity.query.all()
    questions = LasakActivityQuestion.query.all()
    assignments = LasakAssignment.query.all()
    topic_module = {t.id: t.module_id for t in topics}
    activity_module = {a.id: a.module_id for a in activities}
    sim_modules = _simulation_modules()

    def _group(rows, module_of):
        grouped = {}
        for row in rows:
            grouped.setdefault(module_of(row), []).append(row)
        return grouped

    by_module = {
        'topics': _group(topics, lambda t: t.module_id),
        'lessons': _group(lessons,
                          lambda r: topic_module.get(r.topic_id)),
        'activities': _group(activities, lambda a: a.module_id),
        'questions': _group(
            questions, lambda q: activity_module.get(q.activity_id)),
        'assignments': _group(assignments, lambda a: a.module_id),
    }
    module_rows = []
    for module in modules:
        module_lessons = by_module['lessons'].get(module.id, [])
        module_activities = by_module['activities'].get(module.id, [])
        module_questions = by_module['questions'].get(module.id, [])
        module_assignments = by_module['assignments'].get(module.id,
                                                          [])
        boss = next((a for a in module_activities
                     if a.kind == 'boss'), None)
        simulations = sim_modules.get(module.number, [])
        # Module 06's boss is the Google Ads simulation, not an
        # activity (see lasak_activities boss endpoint).
        boss_kind = 'activity' if boss else (
            'simulation' if module.number == 6
            and 'google_ads' in simulations else None)
        counts = _verification_counts(
            module_lessons + module_questions + module_activities
            + module_assignments)
        module_rows.append({
            'moduleId': module.id, 'number': module.number,
            'code': module.code, 'title': module.title,
            'subtitle': module.subtitle,
            'isBoss': bool(module.is_boss),
            'contentStatus': module.content_status,
            'topics': len(by_module['topics'].get(module.id, [])),
            'lessons': len(module_lessons),
            'questions': len(module_questions),
            'activities': len(module_activities),
            'assignments': len(module_assignments),
            'simulations': simulations,
            'simulationCount': len(simulations),
            'hasSimulation': bool(simulations),
            'bossPresent': boss_kind is not None,
            'bossCount': 1 if boss_kind else 0,
            'bossKind': boss_kind,
            'bossActivityId': boss.id if boss else None,
            'videoLessons': sum(1 for r in module_lessons
                                if r.video_url),
            'counts': counts,
            'byKind': {
                'lesson': _verification_counts(module_lessons),
                'question': _verification_counts(module_questions),
                'activity': _verification_counts(module_activities),
                'assignment': _verification_counts(
                    module_assignments),
            },
            'percentVerified': counts['percentVerified'],
        })
    totals_counts = _verification_counts(
        lessons + questions + activities + assignments)
    return jsonify({
        'simulated': False,
        'modules': module_rows,
        'totals': {
            'modules': len(module_rows),
            'topics': len(topics), 'lessons': len(lessons),
            'questions': len(questions),
            'activities': len(activities),
            'assignments': len(assignments),
            'simulations': sum(len(v) for v in sim_modules.values()),
            'simulationSlugs': sorted(
                slug for slugs in sim_modules.values()
                for slug in slugs),
            'bossModules': sum(1 for m in module_rows
                               if m['bossPresent']),
            'videoLessons': sum(1 for r in lessons if r.video_url),
            'counts': totals_counts,
            'percentVerified': totals_counts['percentVerified'],
        },
    })
