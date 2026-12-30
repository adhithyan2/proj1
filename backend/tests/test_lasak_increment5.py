"""LASAK Increment 5 tests: generic P1 simulations, capstone,
certificates, admin content editors/rubrics, settings wiring
(level_xp / badge_xp_multiplier), notification hooks.

The coordinator wires ``lasak_increment5_bp`` + model imports into
``app.create_app``/``migrations/env.py``; until then (and afterwards,
harmlessly) these tests build their own minimal Flask app with the
Increment 5 + activities blueprints on a temp SQLite DB, seeded via
``seed_lasak``. Simulation tests use the real ``p1_sims`` registry
when present (skipped otherwise) and a forced-missing module for the
503 path.
"""
import io
import itertools
import sys
import uuid

import pytest

from conftest import auth_header

_counter = itertools.count(9000)


@pytest.fixture(scope='module')
def inc5_app(tmp_path_factory):
    from flask import Flask

    import lasak_activity_models  # noqa: F401
    import lasak_increment4_models  # noqa: F401
    import lasak_increment5_models  # noqa: F401
    import lasak_models  # noqa: F401
    from lasak_service import seed_lasak
    from models import bcrypt, db
    from routes.lasak_activities import lasak_activities_bp
    from routes.lasak_increment5 import lasak_increment5_bp

    tmp = tmp_path_factory.mktemp('inc5')
    flask_app = Flask(__name__)
    flask_app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{tmp}/inc5.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY='test-only-secret-key-not-for-production',
        JWT_SECRET_KEY='test-only-jwt-secret-not-for-production',
        LASAK_UPLOAD_DIR=str(tmp / 'uploads'),
    )
    db.init_app(flask_app)
    bcrypt.init_app(flask_app)
    flask_app.register_blueprint(lasak_increment5_bp,
                                 url_prefix='/api/lasak')
    flask_app.register_blueprint(lasak_activities_bp,
                                 url_prefix='/api/lasak')
    with flask_app.app_context():
        db.create_all()
        seed_lasak()
    return flask_app


@pytest.fixture()
def client5(inc5_app):
    return inc5_app.test_client()


def make_student(app, name='Inc5 Student'):
    from models import Student, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        student = Student(
            name=name,
            email=f'inc5-{n}-{uuid.uuid4().hex[:6]}@example.test',
            role='student')
        student.set_password('inc5-test-password')
        db.session.add(student)
        db.session.commit()
        return student.id, generate_token(student.id, 'student')


def make_staff(app, role='staff'):
    from models import Admin, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        admin = Admin(username=f'inc5staff{n}',
                      email=f'inc5staff{n}@example.test',
                      role=role, name=f'Inc5 Staff {n}',
                      is_active=True)
        admin.set_password('staff-test-password')
        db.session.add(admin)
        db.session.commit()
        return admin.id, generate_token(
            admin.id, 'admin' if role in ('admin', 'superadmin')
            else role)


def complete_modules(app, student_id, numbers):
    """Mark every topic of the given modules completed (direct rows;
    module state is derived from topic progress)."""
    from lasak_models import LasakModule, LasakTopicProgress
    from models import db
    with app.app_context():
        for number in numbers:
            module = LasakModule.query.filter_by(number=number).first()
            for topic in module.topics:
                if not LasakTopicProgress.query.filter_by(
                        student_id=student_id,
                        topic_id=topic.id).first():
                    db.session.add(LasakTopicProgress(
                        student_id=student_id, topic_id=topic.id,
                        state='completed',
                        steps_completed=['learn', 'watch', 'explore',
                                         'practice', 'challenge',
                                         'results']))
        db.session.commit()


def notifications(client, token):
    resp = client.get('/api/lasak/notifications',
                      headers=auth_header(token))
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()


# ------------------------------------------------------------- simulations
def test_p1_simulations_real_registry_lock_xp_once_ownership(
        inc5_app, client5):
    p1_sims = pytest.importorskip('p1_sims')
    if not getattr(p1_sims, 'SIMULATIONS', None):
        pytest.skip('p1_sims registry not present yet')
    sid, token = make_student(inc5_app)
    _other_id, other_token = make_student(inc5_app)
    headers = auth_header(token)

    resp = client5.get('/api/lasak/simulations', headers=headers)
    assert resp.status_code == 200, resp.get_json()
    sims = {s['slug']: s for s in resp.get_json()['simulations']}
    assert {'ga4', 'seo', 'meta_ads', 'social_content',
            'email'} <= set(sims)
    # Every P1 sim sits in module >= 3, so all start locked.
    assert all(s['locked'] for s in sims.values())
    assert sims['seo']['moduleNumber'] == 3

    resp = client5.get('/api/lasak/simulations/seo/scenario',
                       headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['locked'] is True

    strong = p1_sims.SIMULATIONS['seo']['fixture_config']('strong')
    resp = client5.post('/api/lasak/simulations/seo/submit',
                        json={'config': strong}, headers=headers)
    assert resp.status_code == 403, resp.get_json()

    # Unlock module 3 by completing modules 1-2.
    complete_modules(inc5_app, sid, [1, 2])
    resp = client5.get('/api/lasak/simulations/seo/scenario',
                       headers=headers)
    assert resp.get_json()['locked'] is False

    resp = client5.post('/api/lasak/simulations/seo/draft',
                        json={'config': strong}, headers=headers)
    assert resp.status_code == 201, resp.get_json()
    attempt_id = resp.get_json()['attempt']['id']

    # Ownership: another student cannot read/edit the draft.
    assert client5.get(
        f'/api/lasak/simulations/seo/attempts/{attempt_id}',
        headers=auth_header(other_token)).status_code == 404
    assert client5.put(
        f'/api/lasak/simulations/seo/attempts/{attempt_id}',
        json={'config': strong},
        headers=auth_header(other_token)).status_code == 404

    resp = client5.put(
        f'/api/lasak/simulations/seo/attempts/{attempt_id}',
        json={'config': strong, 'mode': 'independent'},
        headers=headers)
    assert resp.status_code == 200

    resp = client5.post(
        f'/api/lasak/simulations/seo/attempts/{attempt_id}/submit',
        json={}, headers=headers)
    assert resp.status_code == 200, resp.get_json()
    attempt = resp.get_json()['attempt']
    assert attempt['mastery'] is True
    assert attempt['score'] >= 80
    assert attempt['xpAwarded'] == 200
    assert attempt['simulated'] is True

    # Re-submit of the same attempt is blocked; a fresh mastery
    # attempt earns no further XP (ledger idempotency).
    assert client5.post(
        f'/api/lasak/simulations/seo/attempts/{attempt_id}/submit',
        json={}, headers=headers).status_code == 409
    resp = client5.post('/api/lasak/simulations/seo/submit',
                        json={'config': strong}, headers=headers)
    assert resp.status_code == 201
    assert resp.get_json()['attempt']['mastery'] is True
    assert resp.get_json()['attempt']['xpAwarded'] == 0

    resp = client5.get('/api/lasak/simulations/seo/attempts',
                       headers=headers)
    assert len(resp.get_json()['attempts']) == 2
    assert client5.get('/api/lasak/simulations/nope/scenario',
                       headers=headers).status_code == 404
    assert client5.post('/api/lasak/simulations/seo/submit',
                        json={'config': 'not-an-object'},
                        headers=headers).status_code == 400
    titles = [n['title'] for n in notifications(client5, token)
              ['notifications']]
    assert 'Simulation mastered' in titles


def test_p1_simulations_missing_engine_503(inc5_app, client5,
                                           monkeypatch):
    _sid, token = make_student(inc5_app)
    monkeypatch.setitem(sys.modules, 'p1_sims', None)
    resp = client5.get('/api/lasak/simulations',
                       headers=auth_header(token))
    assert resp.status_code == 503
    resp = client5.post('/api/lasak/simulations/seo/submit',
                        json={'config': {}},
                        headers=auth_header(token))
    assert resp.status_code == 503


def test_rubric_override_changes_mastery_threshold(inc5_app, client5):
    p1_sims = pytest.importorskip('p1_sims')
    if not getattr(p1_sims, 'SIMULATIONS', None):
        pytest.skip('p1_sims registry not present yet')
    sid, token = make_student(inc5_app)
    _admin_id, admin_token = make_staff(inc5_app, role='superadmin')
    complete_modules(inc5_app, sid, [1, 2])
    strong = p1_sims.SIMULATIONS['seo']['fixture_config']('strong')

    resp = client5.patch('/api/lasak/admin/rubrics/seo',
                         json={'passingScore': 99},
                         headers=auth_header(admin_token))
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['rubric']['overridden'] is True
    try:
        resp = client5.post('/api/lasak/simulations/seo/submit',
                            json={'config': strong},
                            headers=auth_header(token))
        attempt = resp.get_json()['attempt']
        assert attempt['score'] < 99
        assert attempt['mastery'] is False
        assert attempt['xpAwarded'] == 0
    finally:
        resp = client5.delete('/api/lasak/admin/rubrics/seo',
                              headers=auth_header(admin_token))
        assert resp.status_code == 200
        assert resp.get_json()['rubric']['overridden'] is False
    resp = client5.post('/api/lasak/simulations/seo/submit',
                        json={'config': strong},
                        headers=auth_header(token))
    assert resp.get_json()['attempt']['mastery'] is True
    assert resp.get_json()['attempt']['xpAwarded'] == 200


# ---------------------------------------------------------------- capstone
def test_capstone_lifecycle_authz_review_xp_once(inc5_app, client5):
    from lasak_activity_models import LasakStaffStudentAssignment
    from lasak_increment5_models import CAPSTONE_KINDS
    from lasak_service import xp_total
    from models import db

    sid, token = make_student(inc5_app, name='Capstone Student')
    staff_id, staff_token = make_staff(inc5_app)
    _other_staff, other_staff_token = make_staff(inc5_app)
    with inc5_app.app_context():
        db.session.add(LasakStaffStudentAssignment(staff_id=staff_id,
                                                   student_id=sid))
        db.session.commit()
        xp_before = xp_total(sid)
    headers = auth_header(token)

    resp = client5.get('/api/lasak/capstone', headers=headers)
    assert resp.status_code == 200, resp.get_json()
    capstone = resp.get_json()['capstone']
    assert capstone['status'] == 'draft'
    assert capstone['totalCount'] == 15
    assert capstone['completedCount'] == 0
    assert capstone['progressPercent'] == 0
    assert [d['kind'] for d in capstone['checklist']] == \
        list(CAPSTONE_KINDS)

    resp = client5.post('/api/lasak/capstone/submit', json={},
                        headers=headers)
    assert resp.status_code == 400
    assert len(resp.get_json()['missing']) == 15

    assert client5.put('/api/lasak/capstone/deliverables/nope',
                       json={'text': 'x'},
                       headers=headers).status_code == 404
    assert client5.put(
        '/api/lasak/capstone/deliverables/business_audience',
        json={'url': 'not a url'}, headers=headers).status_code == 400

    for kind in CAPSTONE_KINDS:
        if kind == 'final_presentation':
            continue
        resp = client5.put(f'/api/lasak/capstone/deliverables/{kind}',
                           json={'text': f'Work for {kind}.'},
                           headers=headers)
        assert resp.status_code == 200, resp.get_json()
    # Bad upload type rejected; good upload completes the checklist.
    resp = client5.post(
        '/api/lasak/capstone/deliverables/final_presentation/upload',
        data={'file': (io.BytesIO(b'MZ'), 'evil.exe')},
        content_type='multipart/form-data', headers=headers)
    assert resp.status_code == 400
    resp = client5.post(
        '/api/lasak/capstone/deliverables/final_presentation/upload',
        data={'file': (io.BytesIO(b'%PDF-1.4 fake'), 'slides.pdf')},
        content_type='multipart/form-data', headers=headers)
    assert resp.status_code == 201, resp.get_json()
    assert resp.get_json()['deliverable']['hasFile'] is True
    assert resp.get_json()['deliverable']['fileName'] == 'slides.pdf'
    assert 'file_path' not in str(resp.get_json())
    assert resp.get_json()['capstone']['progressPercent'] == 100
    assert resp.get_json()['capstone']['portfolioCaseStudy'] == \
        'Work for portfolio_case_study.'

    resp = client5.post('/api/lasak/capstone/submit', json={},
                        headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['capstone']['status'] == 'submitted'
    # No edits while under review.
    assert client5.put(
        '/api/lasak/capstone/deliverables/business_audience',
        json={'text': 'changed'}, headers=headers).status_code == 409

    # Staff queue: assigned staff sees it, unassigned does not.
    resp = client5.get('/api/lasak/staff/capstone-queue',
                       headers=auth_header(staff_token))
    assert sid in [c['studentId'] for c in resp.get_json()['capstones']]
    resp = client5.get('/api/lasak/staff/capstone-queue',
                       headers=auth_header(other_staff_token))
    assert sid not in [c['studentId']
                       for c in resp.get_json()['capstones']]
    assert client5.get(f'/api/lasak/staff/capstone/{sid}',
                       headers=auth_header(
                           other_staff_token)).status_code == 403
    assert client5.get(f'/api/lasak/staff/capstone/{sid}',
                       headers=headers).status_code == 403

    # Revision requires feedback.
    assert client5.post(f'/api/lasak/staff/capstone/{sid}/review',
                        json={'decision': 'revision'},
                        headers=auth_header(
                            staff_token)).status_code == 400
    resp = client5.post(
        f'/api/lasak/staff/capstone/{sid}/review',
        json={'decision': 'revision', 'feedback': 'Tighten the SEO '
              'plan.', 'marks': 55},
        headers=auth_header(staff_token))
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['capstone']['status'] == \
        'revision_required'
    titles = [n['title'] for n in notifications(client5, token)
              ['notifications']]
    assert 'Capstone revision requested' in titles

    # Editable again, resubmit, start review, approve (+XP once).
    assert client5.put(
        '/api/lasak/capstone/deliverables/seo_audit_keyword_plan',
        json={'text': 'Revised SEO plan.'},
        headers=headers).status_code == 200
    assert client5.post('/api/lasak/capstone/submit', json={},
                        headers=headers).status_code == 200
    resp = client5.post(f'/api/lasak/staff/capstone/{sid}/start-review',
                        json={}, headers=auth_header(staff_token))
    assert resp.get_json()['capstone']['status'] == 'under_review'
    resp = client5.post(
        f'/api/lasak/staff/capstone/{sid}/review',
        json={'decision': 'approve', 'marks': 88,
              'feedback': 'Strong portfolio.'},
        headers=auth_header(staff_token))
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['capstone']['status'] == 'approved'
    assert resp.get_json()['capstone']['xpAwarded'] == 500
    assert client5.post(f'/api/lasak/staff/capstone/{sid}/review',
                        json={'decision': 'approve'},
                        headers=auth_header(
                            staff_token)).status_code == 409
    assert client5.put(
        '/api/lasak/capstone/deliverables/business_audience',
        json={'text': 'changed'}, headers=headers).status_code == 409
    with inc5_app.app_context():
        assert xp_total(sid) == xp_before + 500
    titles = [n['title'] for n in notifications(client5, token)
              ['notifications']]
    assert 'Capstone approved' in titles


# ------------------------------------------------------------ certificates
def _approve_capstone_direct(app, student_id):
    from lasak_increment5_models import LasakCapstoneProject
    from models import db
    with app.app_context():
        project = LasakCapstoneProject.query.filter_by(
            student_id=student_id).first()
        if project is None:
            project = LasakCapstoneProject(student_id=student_id)
            db.session.add(project)
        project.status = 'approved'
        db.session.commit()


def test_certificate_eligibility_issue_verify_revoke(inc5_app, client5):
    from lasak_increment4_models import LasakAuditLog
    from models import db

    sid, token = make_student(inc5_app, name='Cert Student')
    _other_id, other_token = make_student(inc5_app)
    _admin_id, admin_token = make_staff(inc5_app, role='superadmin')
    headers = auth_header(token)

    resp = client5.get('/api/lasak/certificates/eligibility',
                       headers=headers)
    eligibility = resp.get_json()['eligibility']
    assert eligibility['eligible'] is False
    assert eligibility['modulesTotal'] == 18
    assert len(eligibility['reasons']) == 2
    assert client5.post('/api/lasak/certificates/issue', json={},
                        headers=headers).status_code == 403

    complete_modules(inc5_app, sid, list(range(1, 19)))
    _approve_capstone_direct(inc5_app, sid)
    resp = client5.get('/api/lasak/certificates/eligibility',
                       headers=headers)
    assert resp.get_json()['eligibility']['eligible'] is True

    resp = client5.post('/api/lasak/certificates/issue', json={},
                        headers=headers)
    assert resp.status_code == 201, resp.get_json()
    cert = resp.get_json()['certificate']
    code = cert['code']
    assert code.startswith('LASAK-') and len(code) >= 20
    # Idempotent re-issue returns the same certificate.
    resp = client5.post('/api/lasak/certificates/issue', json={},
                        headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['certificate']['code'] == code
    resp = client5.get('/api/lasak/certificates/mine', headers=headers)
    assert [c['code'] for c in resp.get_json()['certificates']] == [code]

    # Public verify: minimal fields only, no auth needed.
    resp = client5.get(f'/api/lasak/verify/{code}')
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload['valid'] is True
    assert payload['studentName'] == 'Cert Student'
    assert payload['courseTitle']
    assert set(payload) == {'valid', 'status', 'code', 'studentName',
                            'courseTitle', 'issuedAt'}
    assert client5.get('/api/lasak/verify/LASAK-NOPE').status_code == 404

    # Download: owner + admin only, real PDF bytes.
    resp = client5.get(f'/api/lasak/certificates/{code}/download',
                       headers=headers)
    assert resp.status_code == 200
    assert resp.data.startswith(b'%PDF')
    assert client5.get(f'/api/lasak/certificates/{code}/download',
                       headers=auth_header(
                           other_token)).status_code == 403
    assert client5.get(
        f'/api/lasak/certificates/{code}/download').status_code == 401
    assert client5.get(f'/api/lasak/certificates/{code}/download',
                       headers=auth_header(
                           admin_token)).status_code == 200

    # Revoke: admin only, audited, notified; verify flips to invalid.
    assert client5.post(f'/api/lasak/admin/certificates/{code}/revoke',
                        json={}, headers=headers).status_code == 403
    resp = client5.post(f'/api/lasak/admin/certificates/{code}/revoke',
                        json={'reason': 'Issued in error'},
                        headers=auth_header(admin_token))
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['certificate']['status'] == 'revoked'
    payload = client5.get(f'/api/lasak/verify/{code}').get_json()
    assert payload['valid'] is False and payload['status'] == 'revoked'
    assert client5.get(f'/api/lasak/certificates/{code}/download',
                       headers=headers).status_code == 410
    assert client5.post(f'/api/lasak/admin/certificates/{code}/revoke',
                        json={}, headers=auth_header(
                            admin_token)).status_code == 409
    with inc5_app.app_context():
        assert LasakAuditLog.query.filter_by(
            action='certificate.revoke').count() >= 1
    titles = [n['title'] for n in notifications(client5, token)
              ['notifications']]
    assert 'Certificate issued' in titles
    assert 'Certificate revoked' in titles

    # Re-issue after revocation mints a fresh code.
    resp = client5.post('/api/lasak/certificates/issue', json={},
                        headers=headers)
    assert resp.status_code == 201
    assert resp.get_json()['certificate']['code'] != code


def test_certificate_settings_can_relax_requirements(inc5_app, client5):
    from lasak_increment4_models import LasakSetting
    from models import db

    _sid, token = make_student(inc5_app)
    headers = auth_header(token)
    assert client5.post('/api/lasak/certificates/issue', json={},
                        headers=headers).status_code == 403
    with inc5_app.app_context():
        for key in ('certificate_require_all_modules',
                    'certificate_require_capstone'):
            db.session.add(LasakSetting(key=key, value=False))
        db.session.commit()
    try:
        resp = client5.get('/api/lasak/certificates/eligibility',
                           headers=headers)
        assert resp.get_json()['eligibility']['eligible'] is True
        assert client5.post('/api/lasak/certificates/issue', json={},
                            headers=headers).status_code == 201
    finally:
        with inc5_app.app_context():
            LasakSetting.query.filter(LasakSetting.key.in_(
                ('certificate_require_all_modules',
                 'certificate_require_capstone'))).delete(
                     synchronize_session=False)
            db.session.commit()


# ------------------------------------------------------- admin editors
def test_admin_content_editors_authz_and_audit(inc5_app, client5):
    from lasak_activity_models import LasakActivity
    from lasak_increment4_models import LasakAuditLog
    from lasak_models import LasakModule, LasakTopic
    from models import db

    _sid, student_token = make_student(inc5_app)
    _staff_id, staff_token = make_staff(inc5_app)
    _admin_id, admin_token = make_staff(inc5_app, role='superadmin')
    admin_headers = auth_header(admin_token)
    for token in (student_token, staff_token):
        assert client5.get('/api/lasak/admin/lessons',
                           headers=auth_header(token)).status_code == 403
        assert client5.patch('/api/lasak/admin/rubrics/seo',
                             json={'passingScore': 80},
                             headers=auth_header(token)).status_code == 403
    assert client5.get('/api/lasak/admin/lessons').status_code == 401

    with inc5_app.app_context():
        module = LasakModule.query.filter_by(number=1).first()
        topic = LasakTopic(module_id=module.id,
                           slug=f'inc5-editor-{uuid.uuid4().hex[:8]}',
                           title='Editor test topic', order_index=99,
                           status='draft', content_status='draft')
        db.session.add(topic)
        db.session.commit()
        topic_id = topic.id
        activity = LasakActivity.query.order_by(LasakActivity.id).first()
        activity_id = activity.id
        original = (activity.title, activity.passing_score,
                    activity.status, activity.content_status)
        audit_before = LasakAuditLog.query.count()

    # Lesson CRUD.
    resp = client5.post('/api/lasak/admin/lessons', json={
        'topicId': topic_id, 'kind': 'learn', 'title': 'Intro',
        'bodyMd': '# Hi', 'status': 'draft'}, headers=admin_headers)
    assert resp.status_code == 201, resp.get_json()
    lesson_id = resp.get_json()['lesson']['id']
    assert client5.post('/api/lasak/admin/lessons', json={
        'topicId': topic_id, 'kind': 'learn', 'title': 'Dupe'},
        headers=admin_headers).status_code == 409
    assert client5.post('/api/lasak/admin/lessons', json={
        'topicId': topic_id, 'kind': 'bogus', 'title': 'X'},
        headers=admin_headers).status_code == 400
    resp = client5.get(f'/api/lasak/admin/lessons?topic_id={topic_id}',
                       headers=admin_headers)
    assert [l['id'] for l in resp.get_json()['lessons']] == [lesson_id]
    resp = client5.patch(f'/api/lasak/admin/lessons/{lesson_id}',
                         json={'title': 'Intro v2',
                               'status': 'published',
                               'keyPoints': ['a', 'b']},
                         headers=admin_headers)
    assert resp.get_json()['lesson']['title'] == 'Intro v2'
    assert resp.get_json()['lesson']['status'] == 'published'
    assert client5.delete(f'/api/lasak/admin/lessons/{lesson_id}',
                          headers=admin_headers).status_code == 200
    assert client5.get(f'/api/lasak/admin/lessons/{lesson_id}',
                       headers=admin_headers).status_code == 404

    # Question CRUD (correct answer is admin-visible here).
    resp = client5.post(
        f'/api/lasak/admin/activities/{activity_id}/questions', json={
            'type': 'mcq', 'prompt': 'Pick A?',
            'options': [{'id': 'a', 'label': 'A'},
                        {'id': 'b', 'label': 'B'}],
            'correct': 'a', 'explanation': 'A is right.',
            'skillCode': 'seo', 'points': 10},
        headers=admin_headers)
    assert resp.status_code == 201, resp.get_json()
    question = resp.get_json()['question']
    assert question['correct'] == 'a'
    resp = client5.patch(f"/api/lasak/admin/questions/{question['id']}",
                         json={'correct': 'b', 'points': 5},
                         headers=admin_headers)
    assert resp.get_json()['question']['correct'] == 'b'
    resp = client5.get(
        f'/api/lasak/admin/activities/{activity_id}/questions',
        headers=admin_headers)
    assert question['id'] in [q['id']
                              for q in resp.get_json()['questions']]
    assert client5.delete(f"/api/lasak/admin/questions/{question['id']}",
                          headers=admin_headers).status_code == 200

    # Activity PATCH + restore.
    resp = client5.patch(f'/api/lasak/admin/activities/{activity_id}',
                         json={'passingScore': 65, 'status': 'draft',
                               'contentStatus': 'published'},
                         headers=admin_headers)
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['activity']['passingScore'] == 65
    assert resp.get_json()['activity']['contentStatus'] == 'published'
    assert client5.patch(f'/api/lasak/admin/activities/{activity_id}',
                         json={'passingScore': 101},
                         headers=admin_headers).status_code == 400
    client5.patch(f'/api/lasak/admin/activities/{activity_id}', json={
        'title': original[0], 'passingScore': original[1],
        'status': original[2], 'contentStatus': original[3]},
        headers=admin_headers)

    # Rubrics list/get/patch/delete + validation.
    resp = client5.get('/api/lasak/admin/rubrics',
                       headers=admin_headers)
    assert resp.status_code == 200
    assert {'ga4', 'seo', 'meta_ads', 'social_content',
            'email'} <= {r['slug'] for r in resp.get_json()['rubrics']}
    assert client5.patch('/api/lasak/admin/rubrics/seo',
                         json={'passingScore': 101},
                         headers=admin_headers).status_code == 400
    assert client5.get('/api/lasak/admin/rubrics/nope',
                       headers=admin_headers).status_code == 404
    # google-ads alias normalises to the google_ads rubric key.
    resp = client5.get('/api/lasak/admin/rubrics/google-ads',
                       headers=admin_headers)
    assert resp.status_code == 200
    assert resp.get_json()['rubric']['slug'] == 'google_ads'

    # Flat question list/create (editor UI contract), string options
    # and a label correct-answer normalise to [{id,label}] + id.
    resp = client5.post('/api/lasak/admin/questions', json={
        'activityId': activity_id, 'type': 'mcq', 'prompt': 'Flat?',
        'options': ['Yes', 'No'], 'correctAnswer': 'Yes', 'points': 5},
        headers=admin_headers)
    assert resp.status_code == 201, resp.get_json()
    flat_q = resp.get_json()['question']
    assert flat_q['options'] == [{'id': 'a', 'label': 'Yes'},
                                 {'id': 'b', 'label': 'No'}]
    assert flat_q['correct'] == 'a'
    resp = client5.get(
        f'/api/lasak/admin/questions?activity_id={activity_id}',
        headers=admin_headers)
    assert flat_q['id'] in [q['id']
                            for q in resp.get_json()['questions']]
    assert client5.delete(f"/api/lasak/admin/questions/{flat_q['id']}",
                          headers=admin_headers).status_code == 200

    with inc5_app.app_context():
        actions = {row.action for row in LasakAuditLog.query.all()}
        assert LasakAuditLog.query.count() > audit_before
    assert {'lesson.create', 'lesson.update', 'lesson.delete',
            'question.create', 'question.update', 'question.delete',
            'activity.update'} <= actions


# -------------------------------------------------------- settings wiring
def _set_setting(app, key, value):
    from lasak_increment4_models import LasakSetting
    from models import db
    with app.app_context():
        row = LasakSetting.query.filter_by(key=key).first()
        if value is None:
            if row is not None:
                db.session.delete(row)
        elif row is None:
            db.session.add(LasakSetting(key=key, value=value))
        else:
            row.value = value
        db.session.commit()


def test_level_xp_setting_changes_level(inc5_app):
    from lasak_service import level_for_xp
    with inc5_app.app_context():
        assert level_for_xp(0) == (1, 1000)  # Increment 7 default
        assert level_for_xp(1000) == (2, 1000)
    _set_setting(inc5_app, 'level_xp', 100)
    try:
        with inc5_app.app_context():
            assert level_for_xp(250) == (3, 50)
            assert level_for_xp(0) == (1, 100)
    finally:
        _set_setting(inc5_app, 'level_xp', None)
    # Invalid values fall back to the 1000 default.
    _set_setting(inc5_app, 'level_xp', 5)
    try:
        with inc5_app.app_context():
            assert level_for_xp(500) == (1, 500)
    finally:
        _set_setting(inc5_app, 'level_xp', None)


def test_badge_xp_multiplier_applies_to_badge_award(inc5_app):
    from lasak_models import TOPIC_STEPS, LasakBadge, LasakModule
    from lasak_service import complete_step, xp_total
    from models import Student, db

    sid, _token = make_student(inc5_app)
    with inc5_app.app_context():
        badge = LasakBadge.query.filter_by(
            criteria_code='first_topic').first()
        original_xp = badge.xp_reward
        badge.xp_reward = 100
        db.session.commit()
    _set_setting(inc5_app, 'badge_xp_multiplier', 2)
    try:
        with inc5_app.app_context():
            student = Student.query.get(sid)
            topic = LasakModule.query.filter_by(
                number=1).first().topics[0]
            for step in TOPIC_STEPS:
                result = complete_step(student, topic, step)
            assert 'first_steps' in result['badgesAwarded']
            # Topic XP + 100 badge XP x2 multiplier.
            assert xp_total(sid) == topic.xp_reward + 200
    finally:
        _set_setting(inc5_app, 'badge_xp_multiplier', None)
        with inc5_app.app_context():
            badge = LasakBadge.query.filter_by(
                criteria_code='first_topic').first()
            badge.xp_reward = original_xp
            db.session.commit()


def test_boss_unlock_notification(inc5_app, client5):
    from lasak_models import TOPIC_STEPS, LasakModule
    from lasak_service import complete_step
    from models import Student

    sid, token = make_student(inc5_app)
    # Boss module is 9; complete 1-7 and all but the last topic of 8.
    complete_modules(inc5_app, sid, [1, 2, 3, 4, 5, 6, 7])
    from lasak_models import LasakTopicProgress
    from models import db
    with inc5_app.app_context():
        module8 = LasakModule.query.filter_by(number=8).first()
        topics = [t for t in module8.topics if t.status == 'published']
        for topic in topics[:-1]:
            db.session.add(LasakTopicProgress(
                student_id=sid, topic_id=topic.id, state='completed',
                steps_completed=list(TOPIC_STEPS)))
        db.session.commit()
        student = Student.query.get(sid)
        result = None
        for step in TOPIC_STEPS:
            result = complete_step(student, topics[-1], step)
        assert result['unlockedModuleId'] is not None
    titles = [n['title'] for n in notifications(client5, token)
              ['notifications']]
    assert 'Boss challenge available' in titles


def test_google_ads_mastery_notification(inc5_app, client5):
    import google_ads_sim
    sid, token = make_student(inc5_app)
    complete_modules(inc5_app, sid, [1, 2, 3, 4, 5])
    resp = client5.post(
        '/api/lasak/simulations/google-ads/submit',
        json={'config': google_ads_sim.fixture_config('strong')},
        headers=auth_header(token))
    assert resp.status_code == 201, resp.get_json()
    assert resp.get_json()['attempt']['mastery'] is True
    titles = [n['title'] for n in notifications(client5, token)
              ['notifications']]
    assert 'Simulation mastered' in titles


def test_notification_put_aliases_and_ownership(inc5_app, client5):
    from models import Notification, db
    sid, token = make_student(inc5_app)
    _other_id, other_token = make_student(inc5_app)
    with inc5_app.app_context():
        rows = [Notification(student_id=sid, title=f'N{i}',
                             message='m', notification_type='general')
                for i in range(2)]
        db.session.add_all(rows)
        db.session.commit()
        first_id = rows[0].id
    headers = auth_header(token)
    assert notifications(client5, token)['unreadCount'] == 2
    assert client5.put(f'/api/lasak/notifications/{first_id}/read',
                       json={}, headers=auth_header(
                           other_token)).status_code == 404
    resp = client5.put(f'/api/lasak/notifications/{first_id}/read',
                       json={}, headers=headers)
    assert resp.get_json()['isRead'] is True
    resp = client5.put('/api/lasak/notifications/read-all', json={},
                       headers=headers)
    assert resp.get_json()['unreadCount'] == 0
    assert notifications(client5, token)['unreadCount'] == 0
