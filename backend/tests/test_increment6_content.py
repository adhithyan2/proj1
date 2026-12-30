"""LASAK Increment 6 (worker B) tests: content verification workflow
(review queue / verify transitions / completeness), lesson video URL
validation, and seed enrichment (Module 10 fact-check activity, boss
activities for every module except the Module 06 simulation boss).

Own minimal Flask app on a temp SQLite DB (same pattern as the
Increment 5 tests), seeded via ``seed_lasak`` which now also runs the
Increment 6 seed enrichment.
"""
import itertools
import uuid

import pytest

from conftest import auth_header

_counter = itertools.count(9600)


@pytest.fixture(scope='module')
def inc6_app(tmp_path_factory):
    from flask import Flask

    import lasak_activity_models  # noqa: F401
    import lasak_increment4_models  # noqa: F401
    import lasak_increment5_models  # noqa: F401
    import lasak_models  # noqa: F401
    from lasak_service import seed_lasak
    from models import bcrypt, db
    from routes.lasak import lasak_bp
    from routes.lasak_activities import lasak_activities_bp
    from routes.lasak_increment5 import lasak_increment5_bp

    tmp = tmp_path_factory.mktemp('inc6')
    flask_app = Flask(__name__)
    flask_app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{tmp}/inc6.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY='test-only-secret-key-not-for-production',
        JWT_SECRET_KEY='test-only-jwt-secret-not-for-production',
        LASAK_UPLOAD_DIR=str(tmp / 'uploads'),
    )
    db.init_app(flask_app)
    bcrypt.init_app(flask_app)
    flask_app.register_blueprint(lasak_bp, url_prefix='/api/lasak')
    flask_app.register_blueprint(lasak_increment5_bp,
                                 url_prefix='/api/lasak')
    flask_app.register_blueprint(lasak_activities_bp,
                                 url_prefix='/api/lasak')
    with flask_app.app_context():
        db.create_all()
        seed_lasak()
    return flask_app


@pytest.fixture()
def client6(inc6_app):
    return inc6_app.test_client()


def make_user(app, role):
    from models import Admin, Student, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        if role == 'student':
            user = Student(name='Inc6 Student',
                           email=f'inc6-{n}-{uuid.uuid4().hex[:6]}'
                                 '@example.test',
                           role='student')
            user.set_password('inc6-test-password')
            db.session.add(user)
            db.session.commit()
            return user.id, generate_token(user.id, 'student')
        user = Admin(username=f'inc6{role}{n}',
                     email=f'inc6{role}{n}@example.test',
                     role=role, name=f'Inc6 {role}', is_active=True)
        user.set_password('inc6-test-password')
        db.session.add(user)
        db.session.commit()
        token_role = 'admin' if role in ('admin', 'superadmin') else role
        return user.id, generate_token(user.id, token_role)


def _verify(client, headers, kind, item_id, action, note=None):
    body = {'action': action}
    if note is not None:
        body['note'] = note
    return client.post(
        f'/api/lasak/admin/content/{kind}/{item_id}/verify',
        json=body, headers=headers)


# ------------------------------------------------------------------ authz
def test_content_workflow_authz(inc6_app, client6):
    _sid, student_token = make_user(inc6_app, 'student')
    _fid, staff_token = make_user(inc6_app, 'staff')
    _aid, admin_token = make_user(inc6_app, 'superadmin')
    urls = ['/api/lasak/admin/content/review-queue',
            '/api/lasak/admin/content/completeness']
    for token in (student_token, staff_token):
        for url in urls:
            assert client6.get(url, headers=auth_header(
                token)).status_code == 403
        assert _verify(client6, auth_header(token), 'lesson', 1,
                       'verify').status_code == 403
    for url in urls:
        assert client6.get(url).status_code == 401
    assert _verify(client6, {}, 'lesson', 1,
                   'verify').status_code == 401
    for url in urls:
        assert client6.get(url, headers=auth_header(
            admin_token)).status_code == 200


# ------------------------------------------------------------- transitions
def test_verify_transitions_lesson_and_audit(inc6_app, client6):
    from lasak_increment4_models import LasakAuditLog
    from lasak_models import LasakLesson, LasakModule, LasakTopic
    from models import db

    admin_id, admin_token = make_user(inc6_app, 'superadmin')
    headers = auth_header(admin_token)
    with inc6_app.app_context():
        module = LasakModule.query.filter_by(number=1).first()
        topic = LasakTopic(
            module_id=module.id,
            slug=f'inc6-verify-{uuid.uuid4().hex[:8]}',
            title='Verify test topic', order_index=98,
            status='draft', content_status='draft')
        db.session.add(topic)
        db.session.flush()
        lesson = LasakLesson(topic_id=topic.id, kind='learn',
                             title='Verify me', status='published',
                             content_status='draft', order_index=0)
        db.session.add(lesson)
        db.session.commit()
        lesson_id = lesson.id
        audit_before = LasakAuditLog.query.filter(
            LasakAuditLog.action.like('content.%')).count()

    # publish/reject/unpublish from draft are invalid; verify works
    # and keeps the lesson visible (status unchanged).
    assert _verify(client6, headers, 'lesson', lesson_id,
                   'publish').status_code == 409
    assert _verify(client6, headers, 'lesson', lesson_id,
                   'unpublish').status_code == 409
    assert _verify(client6, headers, 'lesson', lesson_id, 'reject',
                   note='no').status_code == 409
    resp = _verify(client6, headers, 'lesson', lesson_id, 'verify',
                   note='Checked against trainer notes')
    assert resp.status_code == 200, resp.get_json()
    body = resp.get_json()
    assert body['previousContentStatus'] == 'draft'
    assert body['contentStatus'] == 'verified'
    assert body['status'] == 'published'
    assert body['item']['verifiedBy'] == admin_id
    assert body['item']['verifiedAt']
    assert body['item']['verificationNote'] == \
        'Checked against trainer notes'
    assert body['item']['moduleNumber'] == 1

    # verify again is invalid; publish works; publish again invalid.
    assert _verify(client6, headers, 'lesson', lesson_id,
                   'verify').status_code == 409
    resp = _verify(client6, headers, 'lesson', lesson_id, 'publish')
    assert resp.get_json()['contentStatus'] == 'published'
    assert resp.get_json()['status'] == 'published'
    conflict = _verify(client6, headers, 'lesson', lesson_id,
                       'publish')
    assert conflict.status_code == 409
    assert conflict.get_json()['allowedActions'] == \
        ['reject', 'unpublish']

    # unpublish returns to verified and hides; reject needs a note,
    # then returns to draft, hides and clears the verifier.
    resp = _verify(client6, headers, 'lesson', lesson_id,
                   'unpublish')
    assert resp.get_json()['contentStatus'] == 'verified'
    assert resp.get_json()['status'] == 'draft'
    assert _verify(client6, headers, 'lesson', lesson_id,
                   'reject').status_code == 400
    resp = _verify(client6, headers, 'lesson', lesson_id, 'reject',
                   note='Example figures are wrong')
    body = resp.get_json()
    assert body['contentStatus'] == 'draft'
    assert body['status'] == 'draft'
    assert body['item']['verifiedBy'] is None
    assert body['item']['verifiedAt'] is None
    assert body['item']['verificationNote'] == \
        'Example figures are wrong'

    # Bad action / kind / id.
    assert _verify(client6, headers, 'lesson', lesson_id,
                   'explode').status_code == 400
    assert _verify(client6, headers, 'widget', lesson_id,
                   'verify').status_code == 400
    assert _verify(client6, headers, 'lesson', 99999999,
                   'verify').status_code == 404
    # Plural kind aliases work.
    assert _verify(client6, headers, 'lessons', lesson_id,
                   'verify').status_code == 200

    with inc6_app.app_context():
        actions = [row.action for row in LasakAuditLog.query.filter(
            LasakAuditLog.action.like('content.%'),
            LasakAuditLog.entity_id == lesson_id).all()]
        assert LasakAuditLog.query.filter(
            LasakAuditLog.action.like('content.%')).count() \
            > audit_before
    assert actions.count('content.verify') == 2
    assert 'content.publish' in actions
    assert 'content.unpublish' in actions
    assert 'content.reject' in actions


def test_verify_transitions_question_activity_assignment(inc6_app,
                                                         client6):
    from lasak_activity_models import (
        LasakActivity, LasakActivityQuestion, LasakAssignment,
    )
    from lasak_models import LasakModule
    from models import db

    _admin_id, admin_token = make_user(inc6_app, 'superadmin')
    headers = auth_header(admin_token)
    with inc6_app.app_context():
        module = LasakModule.query.filter_by(number=2).first()
        activity = LasakActivity(
            module_id=module.id, kind='practice',
            title='Inc6 verify activity', status='published',
            content_status='draft')
        db.session.add(activity)
        db.session.flush()
        question = LasakActivityQuestion(
            activity_id=activity.id, type='mcq', prompt='Pick A?',
            options=[{'id': 'a', 'label': 'A'}], correct='a',
            content_status='draft')
        assignment = LasakAssignment(
            module_id=module.id, title='Inc6 verify assignment',
            status='published', content_status='draft')
        db.session.add_all([question, assignment])
        db.session.commit()
        ids = {'activity': activity.id, 'question': question.id,
               'assignment': assignment.id}

    for kind, item_id in ids.items():
        assert _verify(client6, headers, kind, item_id,
                       'publish').status_code == 409
        resp = _verify(client6, headers, kind, item_id, 'verify',
                       note='ok')
        assert resp.status_code == 200, (kind, resp.get_json())
        assert resp.get_json()['item']['moduleNumber'] == 2
        resp = _verify(client6, headers, kind, item_id, 'publish')
        assert resp.get_json()['contentStatus'] == 'published'
        if kind != 'question':
            assert resp.get_json()['status'] == 'published'
        resp = _verify(client6, headers, kind, item_id, 'reject',
                       note='needs rework')
        assert resp.get_json()['contentStatus'] == 'draft'
        if kind != 'question':
            assert resp.get_json()['status'] == 'draft'


# ------------------------------------------------------------ review queue
def test_review_queue_filtering_and_pagination(inc6_app, client6):
    _admin_id, admin_token = make_user(inc6_app, 'superadmin')
    headers = auth_header(admin_token)

    resp = client6.get(
        '/api/lasak/admin/content/review-queue'
        '?kind=lesson&status=draft&perPage=5&page=1',
        headers=headers)
    assert resp.status_code == 200, resp.get_json()
    page1 = resp.get_json()
    assert page1['total'] >= 100  # seeded draft lessons
    assert page1['perPage'] == 5 and page1['page'] == 1
    assert len(page1['items']) == 5
    assert page1['countsByKind'] == {'lesson': page1['total']}
    for item in page1['items']:
        assert item['kind'] == 'lesson'
        assert item['contentStatus'] == 'draft'
        assert item['moduleNumber'] and item['moduleTitle']
        assert item['topicTitle']
    resp = client6.get(
        '/api/lasak/admin/content/review-queue'
        '?kind=lesson&status=draft&perPage=5&page=2',
        headers=headers)
    page2_ids = {i['id'] for i in resp.get_json()['items']}
    assert not page2_ids & {i['id'] for i in page1['items']}

    # All kinds by default; module filter narrows to one module.
    resp = client6.get(
        '/api/lasak/admin/content/review-queue?moduleNumber=10'
        '&perPage=100', headers=headers)
    body = resp.get_json()
    assert body['total'] > 0
    assert all(i['moduleNumber'] == 10 for i in body['items'])
    assert set(body['countsByKind']) == {
        'lesson', 'question', 'activity', 'assignment'}

    # 'unverified' alias + verified filter only returns verified.
    resp = client6.get(
        '/api/lasak/admin/content/review-queue?status=unverified'
        '&kind=activity&perPage=3', headers=headers)
    assert all(i['contentStatus'] == 'draft'
               for i in resp.get_json()['items'])
    resp = client6.get(
        '/api/lasak/admin/content/review-queue?status=verified'
        '&perPage=100', headers=headers)
    assert all(i['contentStatus'] == 'verified'
               for i in resp.get_json()['items'])

    # Boss alias: boss activities only.
    resp = client6.get(
        '/api/lasak/admin/content/review-queue?kind=boss'
        '&status=all&perPage=100', headers=headers)
    body = resp.get_json()
    assert body['total'] == 17
    assert all(i['kind'] == 'activity'
               and i['activityKind'] == 'boss'
               for i in body['items'])

    for bad in ('?kind=widget', '?status=bogus', '?perPage=0',
                '?perPage=101', '?page=0', '?page=abc'):
        assert client6.get('/api/lasak/admin/content/review-queue'
                           + bad, headers=headers).status_code == 400


# ------------------------------------------------------------- completeness
def test_completeness_shape_and_coverage(inc6_app, client6):
    _admin_id, admin_token = make_user(inc6_app, 'superadmin')
    resp = client6.get('/api/lasak/admin/content/completeness',
                       headers=auth_header(admin_token))
    assert resp.status_code == 200, resp.get_json()
    body = resp.get_json()
    modules = body['modules']
    assert [m['number'] for m in modules] == list(range(1, 19))
    by_number = {m['number']: m for m in modules}
    for module in modules:
        for key in ('topics', 'lessons', 'questions', 'activities',
                    'assignments', 'simulations', 'bossPresent',
                    'videoLessons', 'counts', 'byKind',
                    'percentVerified'):
            assert key in module, (module['number'], key)
        assert module['topics'] >= 3
        assert module['lessons'] >= module['topics']
        assert module['assignments'] >= 1
        counts = module['counts']
        assert counts['total'] == (
            module['lessons'] + module['questions']
            + module['activities'] + module['assignments'])
        assert counts['draft'] + counts['verified'] \
            + counts['published'] + counts['archived'] \
            == counts['total']
        assert 0 <= module['percentVerified'] <= 100
        # Every module has a boss after Increment 6 seeding.
        assert module['bossPresent'] is True, module['number']
    assert by_number[6]['bossKind'] == 'simulation'
    assert by_number[6]['bossActivityId'] is None
    assert 'google_ads' in by_number[6]['simulations']
    for number, slug in ((3, 'seo'), (5, 'social_content'),
                         (7, 'meta_ads'), (8, 'email'), (9, 'ga4')):
        assert slug in by_number[number]['simulations']
    for number in (1, 9, 10, 18):
        assert by_number[number]['bossKind'] == 'activity'
        assert by_number[number]['bossActivityId']
    totals = body['totals']
    assert totals['modules'] == 18
    assert totals['bossModules'] == 18
    assert totals['simulations'] == 6
    assert totals['lessons'] == sum(m['lessons'] for m in modules)
    assert totals['counts']['total'] == sum(
        m['counts']['total'] for m in modules)


# ---------------------------------------------------------------- video URL
def test_video_url_validation_and_student_payload(inc6_app, client6):
    from lasak_models import LasakLesson, LasakModule
    from models import db

    _admin_id, admin_token = make_user(inc6_app, 'superadmin')
    headers = auth_header(admin_token)
    with inc6_app.app_context():
        module = LasakModule.query.filter_by(number=1).first()
        topic = sorted(module.topics, key=lambda t: t.order_index)[0]
        lesson = next(l for l in topic.lessons if l.kind == 'watch')
        lesson_id, topic_id = lesson.id, topic.id

    for bad in ('javascript:alert(1)', 'data:text/html;base64,PHNjcmlwdD4=',
                'http://www.youtube.com/watch?v=abc',
                'https://evil.example.com/embed/1',
                'https://www.youtube.com.evil.example.com/watch?v=1',
                'https://user:pass@www.youtube.com/watch?v=abc',
                '//www.youtube.com/watch?v=abc', 'not a url'):
        resp = client6.patch(f'/api/lasak/admin/lessons/{lesson_id}',
                             json={'videoUrl': bad}, headers=headers)
        assert resp.status_code == 400, (bad, resp.get_json())

    for good in ('https://www.youtube.com/watch?v=abc123',
                 'https://youtu.be/abc123',
                 'https://www.youtube-nocookie.com/embed/abc123',
                 'https://player.vimeo.com/video/12345'):
        resp = client6.patch(f'/api/lasak/admin/lessons/{lesson_id}',
                             json={'videoUrl': good}, headers=headers)
        assert resp.status_code == 200, (good, resp.get_json())
        assert resp.get_json()['lesson']['videoUrl'] == good

    # Student lesson payload includes the video URL.
    _sid, student_token = make_user(inc6_app, 'student')
    resp = client6.get(f'/api/lasak/topics/{topic_id}',
                       headers=auth_header(student_token))
    assert resp.status_code == 200, resp.get_json()
    lessons = resp.get_json()['topic']['lessons']
    watch = next(l for l in lessons if l['id'] == lesson_id)
    assert watch['videoUrl'] == 'https://player.vimeo.com/video/12345'

    # Clearing with empty string / null is allowed.
    resp = client6.patch(f'/api/lasak/admin/lessons/{lesson_id}',
                         json={'videoUrl': ''}, headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['lesson']['videoUrl'] is None
    with inc6_app.app_context():
        assert LasakLesson.query.get(lesson_id).video_url is None


# -------------------------------------------------------------------- seed
def test_seed_enrichment_and_idempotency(inc6_app):
    from lasak_activity_models import (
        LasakActivity, LasakActivityQuestion, LasakAssignment,
    )
    from lasak_models import LasakLesson, LasakModule, LasakTopic
    from lasak_seed_increment6 import FACT_CHECK_SEED_KEY
    from lasak_service import seed_lasak

    def snapshot():
        return {
            'activities': LasakActivity.query.count(),
            'questions': LasakActivityQuestion.query.count(),
            'assignments': LasakAssignment.query.count(),
            'lessons': LasakLesson.query.count(),
            'bosses': LasakActivity.query.filter_by(
                kind='boss').count(),
            'fact_check': LasakActivity.query.filter_by(
                seed_key=FACT_CHECK_SEED_KEY).count(),
        }

    with inc6_app.app_context():
        before = snapshot()
        assert before['fact_check'] == 1
        # Activity bosses for every module except 06 (simulation).
        assert before['bosses'] == 17
        modules = {m.number: m for m in LasakModule.query.all()}
        for number in range(1, 19):
            boss = LasakActivity.query.filter_by(
                module_id=modules[number].id, kind='boss').first()
            if number == 6:
                assert boss is None
            else:
                assert boss is not None, number
                assert boss.content_status == 'draft'
                assert boss.status == 'published'
                assert len(boss.questions) >= 6
        fact_check = LasakActivity.query.filter_by(
            seed_key=FACT_CHECK_SEED_KEY).first()
        assert fact_check.module_id == modules[10].id
        assert LasakTopic.query.get(fact_check.topic_id).slug \
                == 'fact-check-challenge'
        assert fact_check.content_status == 'draft'
        assert fact_check.status == 'published'
        assert len(fact_check.questions) == 8
        assert all(q.correct is not None and q.explanation
                   for q in fact_check.questions)
        assert all(q.content_status == 'draft'
                   for q in fact_check.questions)

        result = seed_lasak()
        assert snapshot() == before
        assert result['increment6Created'] == 0
        assert result['bossActivities'] == 17
        assert result['factCheckActivities'] == 1
        seed_lasak()
        assert snapshot() == before


def test_module10_fact_check_scoring_path(inc6_app, client6):
    from lasak_activity_models import LasakActivity
    from lasak_models import LasakModule, LasakTopicProgress
    from lasak_seed_increment6 import FACT_CHECK_SEED_KEY
    from models import db

    student_id, student_token = make_user(inc6_app, 'student')
    with inc6_app.app_context():
        # Unlock the fact-check topic by completing Modules 01-09
        # and the earlier Module 10 topics.
        for module in LasakModule.query.filter(
                LasakModule.number <= 10).all():
            for topic in module.topics:
                if topic.slug == 'fact-check-challenge':
                    continue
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
        activity = LasakActivity.query.filter_by(
            seed_key=FACT_CHECK_SEED_KEY).first()
        activity_id = activity.id
        answers = {str(q.id): q.correct for q in activity.questions}

    resp = client6.post(
        f'/api/lasak/activities/{activity_id}/attempts',
        json={'answers': answers},
        headers=auth_header(student_token))
    assert resp.status_code == 201, resp.get_json()
    attempt = resp.get_json()['attempt']
    assert attempt['scorePercent'] == 100
    assert attempt['passed'] is True
