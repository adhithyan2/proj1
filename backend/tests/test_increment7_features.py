"""LASAK Increment 7 tests: curriculum search, bookmarks, student
insights, certificate PDF.

Own minimal Flask app (Increment 7 + Increment 5 blueprints) on a
temp SQLite DB seeded via ``seed_lasak``, same pattern as the
Increment 5 tests. Assertions avoid exact seed counts: search and
recommendation fixtures create their own uniquely-tokenised rows,
and certificate completion iterates whatever modules exist.
"""
import io
import itertools
import uuid
from datetime import datetime, timedelta

import pytest

from conftest import auth_header

_counter = itertools.count(7000)
TOKEN = 'zqxwvut'


@pytest.fixture(scope='module')
def inc7_app(tmp_path_factory):
    from flask import Flask

    import lasak_activity_models  # noqa: F401
    import lasak_increment4_models  # noqa: F401
    import lasak_increment5_models  # noqa: F401
    import lasak_increment7_models  # noqa: F401
    import lasak_models  # noqa: F401
    from lasak_activity_models import LasakActivity, LasakActivityQuestion
    from lasak_models import LasakLesson, LasakModule, LasakTopic
    from lasak_service import seed_lasak
    from models import bcrypt, db
    from routes.lasak_increment5 import lasak_increment5_bp
    from routes.lasak_increment7 import lasak_increment7_bp

    tmp = tmp_path_factory.mktemp('inc7')
    flask_app = Flask(__name__)
    flask_app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{tmp}/inc7.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY='test-only-secret-key-not-for-production',
        JWT_SECRET_KEY='test-only-jwt-secret-not-for-production',
        LASAK_UPLOAD_DIR=str(tmp / 'uploads'),
    )
    db.init_app(flask_app)
    bcrypt.init_app(flask_app)
    flask_app.register_blueprint(lasak_increment7_bp,
                                 url_prefix='/api/lasak')
    flask_app.register_blueprint(lasak_increment5_bp,
                                 url_prefix='/api/lasak')
    with flask_app.app_context():
        db.create_all()
        seed_lasak()
        # Deterministic search fixtures with a unique token, plus an
        # unpublished topic and a question whose answer must never
        # leak into search results.
        module = (LasakModule.query.filter_by(status='published')
                  .order_by(LasakModule.number).first())
        topic = LasakTopic(
            module_id=module.id, slug='inc7-search-topic',
            title=f'{TOKEN.title()} Search Topic',
            description=f'All about {TOKEN} fundamentals.',
            order_index=900, status='published')
        draft = LasakTopic(
            module_id=module.id, slug='inc7-draft-topic',
            title=f'{TOKEN.title()} Draft Topic',
            description=f'Unpublished {TOKEN} material.',
            order_index=901, status='draft')
        db.session.add_all([topic, draft])
        db.session.flush()
        db.session.add_all([
            LasakLesson(
                topic_id=topic.id, kind='learn',
                title=f'{TOKEN.title()} Lesson',
                concept=f'The {TOKEN} concept explained simply.',
                body_md=f'Body text covering {TOKEN} in depth.',
                key_points=[f'Remember the {TOKEN}keypoint rule'],
                order_index=0, status='published'),
            LasakLesson(
                topic_id=draft.id, kind='learn',
                title=f'{TOKEN.title()} Draft Lesson',
                concept=f'Draft {TOKEN} concept.',
                order_index=0, status='published'),
        ])
        activity = LasakActivity(
            topic_id=topic.id, module_id=module.id, kind='practice',
            title='Inc7 Search Practice', status='published',
            seed_key='inc7:search:practice')
        db.session.add(activity)
        db.session.flush()
        db.session.add(LasakActivityQuestion(
            activity_id=activity.id, type='mcq',
            prompt=f'What is {TOKEN}?',
            options=[{'id': 'a', 'label': 'One'},
                     {'id': 'b', 'label': 'Two'}],
            correct=f'{TOKEN}secretanswer',
            explanation=f'Because {TOKEN}secretanswer.',
            order_index=0))
        db.session.commit()
        flask_app.config['INC7_SEARCH_TOPIC_ID'] = topic.id
        flask_app.config['INC7_MODULE_ID'] = module.id
    return flask_app


@pytest.fixture()
def client7(inc7_app):
    return inc7_app.test_client()


def make_student(app, name='Inc7 Student'):
    from models import Student, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        student = Student(
            name=name,
            email=f'inc7-{n}-{uuid.uuid4().hex[:6]}@example.test',
            role='student')
        student.set_password('inc7-test-password')
        db.session.add(student)
        db.session.commit()
        return student.id, generate_token(student.id, 'student')


def make_staff(app, role='staff'):
    from models import Admin, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        admin = Admin(username=f'inc7staff{n}',
                      email=f'inc7staff{n}@example.test',
                      role=role, name=f'Inc7 Staff {n}',
                      is_active=True)
        admin.set_password('staff-test-password')
        db.session.add(admin)
        db.session.commit()
        return admin.id, generate_token(
            admin.id, 'admin' if role in ('admin', 'superadmin')
            else role)


def first_published_topic_id(app):
    from lasak_models import LasakModule, LasakTopic
    with app.app_context():
        topic = (LasakTopic.query.join(LasakModule)
                 .filter(LasakTopic.status == 'published',
                         LasakModule.status == 'published')
                 .order_by(LasakModule.number,
                           LasakTopic.order_index).first())
        return topic.id


# ------------------------------------------------------------------ search
def test_search_finds_topic_and_lesson_no_leakage(inc7_app, client7):
    _sid, token = make_student(inc7_app)
    headers = auth_header(token)

    resp = client7.get(f'/api/lasak/search?q={TOKEN}', headers=headers)
    assert resp.status_code == 200, resp.get_json()
    results = resp.get_json()['results']
    assert results
    for result in results:
        assert set(result) == {
            'type', 'moduleNumber', 'moduleTitle', 'topicId',
            'topicTitle', 'lessonKind', 'title', 'snippet', 'path'}
        assert result['path'].startswith('/learn/')
    types = {r['type'] for r in results}
    assert 'topic' in types and 'lesson' in types
    topic_hits = [r for r in results if r['type'] == 'topic']
    assert topic_hits[0]['topicId'] == \
        inc7_app.config['INC7_SEARCH_TOPIC_ID']
    lesson_hits = [r for r in results if r['type'] == 'lesson']
    assert lesson_hits[0]['lessonKind'] == 'learn'
    assert 'step=learn' in lesson_hits[0]['path']
    # Unpublished content and question answers never appear.
    body = resp.get_data(as_text=True)
    assert 'Draft' not in body
    assert f'{TOKEN}secretanswer' not in body
    assert 'correct' not in body

    # key_points are searchable too.
    resp = client7.get(f'/api/lasak/search?q={TOKEN}keypoint',
                       headers=headers)
    assert resp.status_code == 200
    hits = resp.get_json()['results']
    assert hits and hits[0]['type'] == 'lesson'
    assert f'{TOKEN}keypoint' in hits[0]['snippet']

    # Short / missing query: documented 400 with empty results.
    for url in ('/api/lasak/search?q=a', '/api/lasak/search',
                '/api/lasak/search?q=%20%20'):
        resp = client7.get(url, headers=headers)
        assert resp.status_code == 400, url
        assert resp.get_json()['results'] == []

    # Result cap + shape on a broad query.
    resp = client7.get('/api/lasak/search?q=marketing',
                       headers=headers)
    assert resp.status_code == 200
    assert len(resp.get_json()['results']) <= 30


def test_search_auth_roles(inc7_app, client7):
    assert client7.get(
        f'/api/lasak/search?q={TOKEN}').status_code == 401
    _sid, student_token = make_student(inc7_app)
    _staff_id, staff_token = make_staff(inc7_app, role='staff')
    _admin_id, admin_token = make_staff(inc7_app, role='superadmin')
    for token in (student_token, staff_token, admin_token):
        resp = client7.get(f'/api/lasak/search?q={TOKEN}',
                           headers=auth_header(token))
        assert resp.status_code == 200, resp.get_json()


# --------------------------------------------------------------- bookmarks
def test_bookmarks_crud_idempotent_authz(inc7_app, client7):
    _sid, token = make_student(inc7_app)
    _other_id, other_token = make_student(inc7_app)
    _staff_id, staff_token = make_staff(inc7_app, role='staff')
    headers = auth_header(token)
    topic_id = first_published_topic_id(inc7_app)

    resp = client7.get('/api/lasak/bookmarks', headers=headers)
    assert resp.status_code == 200
    assert resp.get_json() == {'bookmarks': []}

    resp = client7.post('/api/lasak/bookmarks',
                        json={'topicId': topic_id}, headers=headers)
    assert resp.status_code == 201, resp.get_json()
    bookmark = resp.get_json()['bookmark']
    assert set(bookmark) == {'id', 'topicId', 'topicTitle',
                             'moduleNumber', 'moduleTitle',
                             'createdAt', 'path'}
    assert bookmark['topicId'] == topic_id
    assert bookmark['topicTitle'] and bookmark['moduleTitle']
    assert bookmark['path'].startswith('/learn/')
    assert f'topicId={topic_id}' in bookmark['path']
    assert [b['id'] for b in resp.get_json()['bookmarks']] == \
        [bookmark['id']]

    # Idempotent re-bookmark: 200, same row, still one bookmark.
    resp = client7.post('/api/lasak/bookmarks',
                        json={'topicId': topic_id}, headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['bookmark']['id'] == bookmark['id']
    resp = client7.get('/api/lasak/bookmarks', headers=headers)
    assert len(resp.get_json()['bookmarks']) == 1

    # Ownership: another student sees none and cannot delete mine.
    resp = client7.get('/api/lasak/bookmarks',
                       headers=auth_header(other_token))
    assert resp.get_json() == {'bookmarks': []}
    assert client7.delete(f'/api/lasak/bookmarks/{topic_id}',
                          headers=auth_header(
                              other_token)).status_code == 404
    resp = client7.get('/api/lasak/bookmarks', headers=headers)
    assert len(resp.get_json()['bookmarks']) == 1

    # Validation + authz.
    assert client7.post('/api/lasak/bookmarks', json={},
                        headers=headers).status_code == 400
    assert client7.post('/api/lasak/bookmarks',
                        json={'topicId': 99999999},
                        headers=headers).status_code == 404
    assert client7.post('/api/lasak/bookmarks',
                        json={'topicId': topic_id},
                        headers=auth_header(staff_token)
                        ).status_code == 403
    assert client7.get('/api/lasak/bookmarks').status_code == 401
    assert client7.post('/api/lasak/bookmarks',
                        json={'topicId': topic_id}).status_code == 401

    resp = client7.delete(f'/api/lasak/bookmarks/{topic_id}',
                          headers=headers)
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['bookmarks'] == []
    assert client7.delete(f'/api/lasak/bookmarks/{topic_id}',
                          headers=headers).status_code == 404


# ---------------------------------------------------------------- insights
def test_insights_shape_continue_recommendations_streak_achievements(
        inc7_app, client7):
    from lasak_activity_models import (
        LasakActivity, LasakActivityAttempt, LasakActivityQuestion,
    )
    from lasak_models import (
        LasakBadge, LasakModule, LasakModuleProgress, LasakSkill,
        LasakStudentBadge, LasakTopic, LasakTopicProgress,
        LasakXpTransaction,
    )
    from models import db

    sid, token = make_student(inc7_app)
    _staff_id, staff_token = make_staff(inc7_app, role='staff')
    headers = auth_header(token)
    assert client7.get('/api/lasak/student/insights').status_code == 401
    assert client7.get('/api/lasak/student/insights',
                       headers=auth_header(staff_token)
                       ).status_code == 403

    resp = client7.get('/api/lasak/student/insights', headers=headers)
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    assert set(payload) == {'continueLearning',
                            'weakSkillRecommendations',
                            'streakCalendar', 'achievementHistory'}
    calendar = payload['streakCalendar']
    assert len(calendar) == 28
    assert calendar[-1]['date'] == datetime.utcnow().date().isoformat()
    assert all(set(day) == {'date', 'active', 'xp'} for day in calendar)
    assert payload['achievementHistory'] == []
    continue_learning = payload['continueLearning']
    assert continue_learning is not None
    assert set(continue_learning) >= {'moduleNumber', 'topicId',
                                      'topicTitle', 'step', 'path'}
    assert continue_learning['step'] == 'learn'
    first_topic_id = continue_learning['topicId']

    now = datetime.utcnow()
    with inc7_app.app_context():
        module = (LasakModule.query.filter_by(status='published')
                  .order_by(LasakModule.number).first())
        assert continue_learning['moduleNumber'] == module.number
        # Two steps done on the current topic -> next step 'explore'.
        db.session.add(LasakTopicProgress(
            student_id=sid, topic_id=first_topic_id,
            state='in_progress', steps_completed=['learn', 'watch'],
            started_at=now))
        # XP today + yesterday for the streak calendar / history.
        db.session.add_all([
            LasakXpTransaction(
                student_id=sid, amount=40, reason_code='topic_step_learn',
                source_type='topic', source_id=first_topic_id,
                idempotency_key=f'inc7:{sid}:today', created_at=now),
            LasakXpTransaction(
                student_id=sid, amount=25, reason_code='topic_step_watch',
                source_type='topic', source_id=first_topic_id,
                idempotency_key=f'inc7:{sid}:yesterday',
                created_at=now - timedelta(days=1)),
        ])
        # Badge + module completion for achievement history.
        badge = LasakBadge(code=f'inc7_badge_{sid}', name='Inc7 Badge',
                           description='Earned in tests')
        db.session.add(badge)
        db.session.flush()
        db.session.add(LasakStudentBadge(
            student_id=sid, badge_id=badge.id, awarded_at=now))
        db.session.add(LasakModuleProgress(
            student_id=sid, module_id=module.id, state='completed',
            completed_at=now - timedelta(hours=1), updated_at=now))
        # Weak skill with a recommendable practice activity.
        skill = LasakSkill(code=f'inc7_skill_{sid}', name='Inc7 Skill')
        db.session.add(skill)
        activity = LasakActivity(
            topic_id=first_topic_id, module_id=module.id,
            kind='practice', title='Inc7 Weak Skill Practice',
            status='published', seed_key=f'inc7:weak:{sid}')
        db.session.add(activity)
        db.session.flush()
        db.session.add(LasakActivityQuestion(
            activity_id=activity.id, type='mcq', prompt='Q?',
            options=[{'id': 'a', 'label': 'A'}], correct='a',
            skill_code=skill.code, order_index=0))
        db.session.add(LasakActivityAttempt(
            student_id=sid, activity_id=activity.id, answers={},
            score_percent=30, passed=False,
            weak_skills=[{'code': skill.code, 'label': 'Inc7 Skill'}],
            submitted_at=now))
        db.session.commit()
        activity_id = activity.id
        skill_code = skill.code

    resp = client7.get('/api/lasak/student/insights', headers=headers)
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()

    continue_learning = payload['continueLearning']
    assert continue_learning['topicId'] == first_topic_id
    assert continue_learning['step'] == 'explore'
    assert 'step=explore' in continue_learning['path']

    recommendations = payload['weakSkillRecommendations']
    mine = [r for r in recommendations
            if r['skillCode'] == skill_code]
    assert len(mine) == 1, recommendations
    rec = mine[0]
    assert set(rec) == {'skillCode', 'label', 'activityId',
                        'activityTitle', 'moduleNumber', 'path',
                        'reason'}
    assert rec['activityId'] == activity_id
    assert rec['label'] == 'Inc7 Skill'
    assert rec['path'].startswith(f'/practice/{activity_id}')
    assert rec['reason']

    calendar = payload['streakCalendar']
    assert calendar[-1]['active'] is True
    assert calendar[-1]['xp'] == 40
    assert calendar[-2]['active'] is True
    assert calendar[-2]['xp'] == 25
    assert calendar[0]['active'] is False
    assert calendar[0]['xp'] == 0

    history = payload['achievementHistory']
    assert history and len(history) <= 30
    assert all(set(entry) == {'type', 'title', 'detail', 'at', 'xp'}
               for entry in history)
    types = {entry['type'] for entry in history}
    assert {'badge', 'xp', 'module_complete'} <= types
    ats = [entry['at'] for entry in history]
    assert ats == sorted(ats, reverse=True)
    badge_entry = next(e for e in history if e['type'] == 'badge')
    assert badge_entry['title'] == 'Inc7 Badge'


# ------------------------------------------------------------- certificate
def test_certificate_pdf_bytes_and_verify_text(inc7_app, client7,
                                               monkeypatch):
    from lasak_increment5_models import LasakCapstoneProject
    from lasak_models import LasakModule, LasakTopicProgress
    from models import db

    sid, token = make_student(inc7_app, name='Inc7 Cert Student')
    _other_id, other_token = make_student(inc7_app)
    headers = auth_header(token)

    with inc7_app.app_context():
        # Complete every published topic of every module that exists
        # (seed counts may change; do not hard-code 18).
        for module in LasakModule.query.all():
            for topic in module.topics:
                if topic.status != 'published':
                    continue
                if not LasakTopicProgress.query.filter_by(
                        student_id=sid, topic_id=topic.id).first():
                    db.session.add(LasakTopicProgress(
                        student_id=sid, topic_id=topic.id,
                        state='completed',
                        steps_completed=['learn', 'watch', 'explore',
                                         'practice', 'challenge',
                                         'results']))
        project = LasakCapstoneProject(student_id=sid,
                                       status='approved')
        db.session.add(project)
        db.session.commit()

    resp = client7.post('/api/lasak/certificates/issue', json={},
                        headers=headers)
    assert resp.status_code == 201, resp.get_json()
    code = resp.get_json()['certificate']['code']

    resp = client7.get(f'/api/lasak/certificates/{code}/download',
                       headers=headers)
    assert resp.status_code == 200
    assert resp.data.startswith(b'%PDF')
    assert client7.get(f'/api/lasak/certificates/{code}/download',
                       headers=auth_header(other_token)
                       ).status_code == 403

    # Rendered text carries the real record + verify path.
    from pypdf import PdfReader
    text = PdfReader(io.BytesIO(resp.data)).pages[0].extract_text()
    assert 'LASAK EDU' in text
    assert 'Certificate of Completion' in text
    assert 'Inc7 Cert Student' in text
    assert code in text
    assert f'/verify/{code}' in text

    # With a public base URL the verify text is the full URL.
    monkeypatch.setenv('LASAK_PUBLIC_BASE_URL',
                       'https://learn.example.test/')
    resp = client7.get(f'/api/lasak/certificates/{code}/download',
                       headers=headers)
    assert resp.data.startswith(b'%PDF')
    text = PdfReader(io.BytesIO(resp.data)).pages[0].extract_text()
    assert f'https://learn.example.test/verify/{code}' in text
