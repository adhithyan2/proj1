"""LASAK Increment 8 tests: trainer verification + lesson video.

Own minimal Flask app (Increment 8 blueprint only) on a temp SQLite
DB with hand-seeded curriculum, same pattern as the Increment 7
tests. This also proves the blueprint works before the coordinator
registers it in app.py: registration here uses the existing
convention ``url_prefix='/api/lasak'``.
"""
import itertools
import json

import pytest

from conftest import auth_header

# Import at collection time (not inside the fixture) so the
# Increment 8 columns attached to Admin/LasakLesson exist before
# ANY test fixture builds a database with create_all -- otherwise a
# session DB created by an earlier test file lacks admin.is_trainer
# and later Admin inserts fail. Once the coordinator registers the
# models module in app.py this is belt-and-braces.
import lasak_increment8_models  # noqa: F401,E402

_counter = itertools.count(8000)


@pytest.fixture(scope='module')
def inc8(tmp_path_factory):
    from flask import Flask

    import authz  # noqa: F401  (revoked_tokens)
    import lasak_activity_models  # noqa: F401
    import lasak_increment4_models  # noqa: F401  (audit log)
    import lasak_increment8_models  # noqa: F401
    import lasak_models  # noqa: F401
    from lasak_activity_models import (
        LasakActivity, LasakActivityQuestion, LasakAssignment)
    from lasak_models import (
        LasakCourse, LasakLesson, LasakModule, LasakPhase, LasakTopic)
    from models import Admin, Student, bcrypt, db
    from routes.auth import generate_token
    from routes.lasak_increment8 import lasak_increment8_bp

    tmp = tmp_path_factory.mktemp('inc8')
    flask_app = Flask(__name__)
    flask_app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{tmp}/inc8.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY='test-only-secret-key-not-for-production',
        JWT_SECRET_KEY='test-only-jwt-secret-not-for-production',
    )
    db.init_app(flask_app)
    bcrypt.init_app(flask_app)
    flask_app.register_blueprint(lasak_increment8_bp,
                                 url_prefix='/api/lasak')
    with flask_app.app_context():
        db.create_all()
        course = LasakCourse(slug='inc8-course', title='Inc8 Course',
                             status='published')
        db.session.add(course)
        db.session.flush()
        phase = LasakPhase(course_id=course.id, title='Phase 1',
                           order_index=0, status='published')
        db.session.add(phase)
        db.session.flush()
        module1 = LasakModule(phase_id=phase.id, number=1, code='01',
                              title='Module One', order_index=0,
                              status='published')
        module2 = LasakModule(phase_id=phase.id, number=2, code='02',
                              title='Module Two', order_index=1,
                              status='published')
        db.session.add_all([module1, module2])
        db.session.flush()
        topic1 = LasakTopic(module_id=module1.id, slug='intro-ads',
                            title='Intro Ads', order_index=0,
                            status='published')
        topic2 = LasakTopic(module_id=module2.id, slug='seo-basics',
                            title='SEO Basics', order_index=0,
                            status='published')
        db.session.add_all([topic1, topic2])
        db.session.flush()
        learn = LasakLesson(topic_id=topic1.id, kind='learn',
                            title='Learn Ads', body_md='Body text',
                            concept='Concept', order_index=0,
                            status='published', content_status='draft')
        watch = LasakLesson(topic_id=topic1.id, kind='watch',
                            title='Watch Ads', order_index=1,
                            status='published', content_status='draft')
        db.session.add_all([learn, watch])
        activity = LasakActivity(
            topic_id=topic1.id, module_id=module1.id, kind='practice',
            title='Practice Ads', instructions='Answer',
            status='published', content_status='draft',
            seed_key='topic:intro-ads:practice')
        db.session.add(activity)
        db.session.flush()
        q0 = LasakActivityQuestion(
            activity_id=activity.id, type='mcq', prompt='What is CPC?',
            options=[{'id': 'a', 'label': 'Cost per click'},
                     {'id': 'b', 'label': 'Cost per cat'}],
            correct='a', explanation='Per click', points=10,
            order_index=0, content_status='draft')
        q1 = LasakActivityQuestion(
            activity_id=activity.id, type='mcq', prompt='What is CTR?',
            options=[{'id': 'a', 'label': 'Click through rate'}],
            correct='a', points=10, order_index=1,
            content_status='verified')
        assignment = LasakAssignment(
            module_id=module1.id, title='Ads Brief',
            instructions='Write a brief', status='published',
            content_status='draft',
            seed_key='module:01:assignment:ads-brief')
        db.session.add_all([q0, q1, assignment])

        student = Student(name='Stu Dent',
                          email='student@inc8.test')
        student.set_password('student-test-password')
        student2 = Student(name='Stu Two',
                           email='student2@inc8.test')
        student2.set_password('student-test-password')
        staff = Admin(username='plainstaff', email='staff@inc8.test',
                      role='staff', name='Plain Staff')
        staff.set_password('staff-test-password')
        staff.is_trainer = False
        trainer = Admin(username='trainer1',
                        email='trainer@inc8.test', role='staff',
                        name='Trainer One')
        trainer.set_password('trainer-test-password')
        trainer.is_trainer = True
        admin = Admin(username='inc8admin', email='admin@inc8.test',
                      role='superadmin', name='Admin')
        admin.set_password('admin-test-password')
        db.session.add_all([student, student2, staff, trainer, admin])
        db.session.commit()
        ids = {
            'module1_id': module1.id, 'module2_id': module2.id,
            'topic1_id': topic1.id, 'topic2_id': topic2.id,
            'learn_id': learn.id, 'watch_id': watch.id,
            'activity_id': activity.id, 'q0_id': q0.id,
            'q1_id': q1.id, 'assignment_id': assignment.id,
            'student_id': student.id, 'student2_id': student2.id,
            'staff_id': staff.id, 'trainer_id': trainer.id,
            'admin_id': admin.id,
            'student_token': generate_token(student.id, 'student'),
            'student2_token': generate_token(student2.id, 'student'),
            'staff_token': generate_token(staff.id, 'staff'),
            'trainer_token': generate_token(trainer.id, 'staff'),
            'admin_token': generate_token(admin.id, 'admin'),
        }
    return flask_app, ids


@pytest.fixture()
def client(inc8):
    return inc8[0].test_client()


@pytest.fixture()
def ids(inc8):
    return inc8[1]


def _fresh_lesson(inc8, content_status='draft', status='published'):
    """A new topic+lesson so state-machine tests stay independent."""
    from lasak_models import LasakLesson, LasakTopic
    from models import db
    n = next(_counter)
    app, ids = inc8
    with app.app_context():
        topic = LasakTopic(module_id=ids['module1_id'],
                           slug=f'fresh-topic-{n}',
                           title=f'Fresh Topic {n}',
                           order_index=n, status='published')
        db.session.add(topic)
        db.session.flush()
        lesson = LasakLesson(topic_id=topic.id, kind='learn',
                             title=f'Fresh Lesson {n}',
                             body_md='Fresh body', order_index=0,
                             status=status,
                             content_status=content_status)
        db.session.add(lesson)
        db.session.commit()
        return lesson.id


# ------------------------------------------------------------------ authz
def test_trainer_authz_matrix(client, ids):
    url = '/api/lasak/trainer/queue'
    assert client.get(url).status_code == 401
    assert client.get(url, headers=auth_header(
        ids['student_token'])).status_code == 403
    # Staff without the trainer flag: 403 with an explanatory error.
    resp = client.get(url, headers=auth_header(ids['staff_token']))
    assert resp.status_code == 403
    assert 'trainer' in resp.get_json()['error'].lower()
    assert client.get(url, headers=auth_header(
        ids['trainer_token'])).status_code == 200
    assert client.get(url, headers=auth_header(
        ids['admin_token'])).status_code == 200
    # Every trainer surface enforces the same rule.
    for method, path in [
            ('GET', '/api/lasak/trainer/progress'),
            ('GET', '/api/lasak/trainer/export'),
            ('POST', '/api/lasak/trainer/import'),
            ('GET', '/api/lasak/trainer/assignments'),
            ('PATCH', f"/api/lasak/trainer/items/lesson/"
                      f"{ids['learn_id']}"),
            ('PATCH', f"/api/lasak/trainer/lessons/"
                      f"{ids['watch_id']}/video")]:
        resp = client.open(path, method=method, json={},
                           headers=auth_header(ids['student_token']))
        assert resp.status_code == 403, (method, path)
        resp = client.open(path, method=method, json={},
                           headers=auth_header(ids['staff_token']))
        assert resp.status_code == 403, (method, path)


# ------------------------------------------------------------------ queue
def test_queue_filters_and_progress(client, ids):
    headers = auth_header(ids['trainer_token'])
    resp = client.get('/api/lasak/trainer/queue', headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['total'] >= 6  # 2 lessons, activity, 2 questions, assign.
    assert body['trainer']['isTrainer'] is True
    kinds = {item['type'] for item in body['items']}
    assert {'lesson', 'question', 'activity', 'assignment'} <= kinds
    item = body['items'][0]
    assert 'fields' in item and 'publishedSnapshot' in item
    assert 'hasUnpublishedChanges' in item and 'key' in item

    resp = client.get('/api/lasak/trainer/queue?type=question'
                      '&status=verified', headers=headers)
    items = resp.get_json()['items']
    assert items and all(i['type'] == 'question'
                         and i['contentStatus'] == 'verified'
                         for i in items)

    resp = client.get('/api/lasak/trainer/queue?q=CPC', headers=headers)
    assert any(i['id'] == ids['q0_id']
               for i in resp.get_json()['items'])

    resp = client.get(
        f"/api/lasak/trainer/queue?module_id={ids['module2_id']}",
        headers=headers)
    assert all(i['moduleId'] == ids['module2_id']
               for i in resp.get_json()['items'])

    resp = client.get('/api/lasak/trainer/queue?type=bogus',
                      headers=headers)
    assert resp.status_code == 400
    resp = client.get('/api/lasak/trainer/queue?status=bogus',
                      headers=headers)
    assert resp.status_code == 400

    resp = client.get('/api/lasak/trainer/progress', headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['totals']['total'] >= 6
    assert 'percentVerified' in body and 'remaining' in body
    module1 = next(m for m in body['modules']
                   if m['moduleId'] == ids['module1_id'])
    assert module1['counts']['total'] >= 6
    assert module1['byType']['lesson']['total'] >= 2


def test_trainer_assignments_and_mine_filter(client, ids):
    trainer_h = auth_header(ids['trainer_token'])
    admin_h = auth_header(ids['admin_token'])
    # mine=1 before assignment: empty queue for this trainer.
    resp = client.get('/api/lasak/trainer/queue?mine=1',
                      headers=trainer_h)
    assert resp.get_json()['total'] == 0
    # Only admins assign.
    resp = client.post('/api/lasak/trainer/assignments',
                       json={'trainerId': ids['trainer_id'],
                             'moduleId': ids['module1_id']},
                       headers=trainer_h)
    assert resp.status_code == 403
    # Non-trainer staff cannot be assigned.
    resp = client.post('/api/lasak/trainer/assignments',
                       json={'trainerId': ids['staff_id'],
                             'moduleId': ids['module1_id']},
                       headers=admin_h)
    assert resp.status_code == 400
    resp = client.post('/api/lasak/trainer/assignments',
                       json={'trainerId': ids['trainer_id'],
                             'moduleId': ids['module1_id']},
                       headers=admin_h)
    assert resp.status_code == 201
    assignment_id = resp.get_json()['assignment']['id']
    # Idempotent re-assign.
    resp = client.post('/api/lasak/trainer/assignments',
                       json={'trainerId': ids['trainer_id'],
                             'moduleId': ids['module1_id']},
                       headers=admin_h)
    assert resp.status_code == 200
    # Trainer sees own; mine=1 now returns module 1 content only.
    resp = client.get('/api/lasak/trainer/assignments',
                      headers=trainer_h)
    assert [a['moduleId'] for a in resp.get_json()['assignments']] == \
        [ids['module1_id']]
    resp = client.get('/api/lasak/trainer/queue?mine=1&perPage=100',
                      headers=trainer_h)
    assert resp.get_json()['total'] >= 6
    assert all(i['moduleId'] == ids['module1_id']
               for i in resp.get_json()['items'])
    # Admin sees all; delete works and is admin-only.
    resp = client.delete(f'/api/lasak/trainer/assignments/'
                         f'{assignment_id}', headers=trainer_h)
    assert resp.status_code == 403
    resp = client.delete(f'/api/lasak/trainer/assignments/'
                         f'{assignment_id}', headers=admin_h)
    assert resp.status_code == 200
    resp = client.get('/api/lasak/trainer/assignments',
                      headers=trainer_h)
    assert resp.get_json()['assignments'] == []


# ------------------------------------------------------- state machine/edit
def test_verify_publish_reject_state_machine(client, ids, inc8):
    headers = auth_header(ids['trainer_token'])
    lesson_id = _fresh_lesson(inc8)
    base = f'/api/lasak/trainer/items/lesson/{lesson_id}/action'
    # publish from draft is invalid.
    resp = client.post(base, json={'action': 'publish'},
                       headers=headers)
    assert resp.status_code == 409
    assert resp.get_json()['allowedActions'] == ['verify']
    resp = client.post(base, json={'action': 'verify'},
                       headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['contentStatus'] == 'verified'
    assert resp.get_json()['versionNo'] >= 2  # baseline + change
    # reject needs a note.
    resp = client.post(base, json={'action': 'reject'},
                       headers=headers)
    assert resp.status_code == 400
    resp = client.post(base, json={'action': 'publish'},
                       headers=headers)
    assert resp.get_json()['contentStatus'] == 'published'
    assert resp.get_json()['status'] == 'published'
    resp = client.post(base, json={'action': 'unpublish'},
                       headers=headers)
    assert resp.get_json()['contentStatus'] == 'verified'
    assert resp.get_json()['status'] == 'draft'
    resp = client.post(base, json={'action': 'reject',
                                   'note': 'Needs sources'},
                       headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['contentStatus'] == 'draft'
    assert resp.get_json()['item']['verifiedBy'] is None
    assert resp.get_json()['item']['verificationNote'] == \
        'Needs sources'
    # Unknown type / missing item / bad action.
    assert client.post('/api/lasak/trainer/items/bogus/1/action',
                       json={'action': 'verify'},
                       headers=headers).status_code == 400
    assert client.post('/api/lasak/trainer/items/lesson/999999/action',
                       json={'action': 'verify'},
                       headers=headers).status_code == 404
    assert client.post(base, json={'action': 'explode'},
                       headers=headers).status_code == 400


def test_inline_edit_creates_version_and_diff(client, ids, inc8):
    headers = auth_header(ids['trainer_token'])
    lesson_id = _fresh_lesson(inc8, content_status='verified')
    url = f'/api/lasak/trainer/items/lesson/{lesson_id}'
    resp = client.patch(url, json={'notAField': 'x'}, headers=headers)
    assert resp.status_code == 400
    resp = client.patch(url, json={'title': ''}, headers=headers)
    assert resp.status_code == 400
    resp = client.patch(url, json={'title': 'Edited Title',
                                   'keyPoints': ['One', 'Two']},
                        headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['changedFields'] == ['key_points', 'title']
    # Edited verified content returns to draft for re-verification.
    assert body['contentStatus'] == 'draft'
    resp = client.get(f'{url}/versions', headers=headers)
    assert resp.status_code == 200
    versions = resp.get_json()['versions']
    assert len(versions) == 2  # baseline + edit
    latest = versions[0]
    changed = {c['field']: c for c in latest['changedFields']}
    assert changed['title']['to'] == 'Edited Title'
    assert changed['title']['from'].startswith('Fresh Lesson')
    assert versions[1]['changeNote'] == 'pre-change baseline'
    # No-op edit records no new version.
    resp = client.patch(url, json={'title': 'Edited Title'},
                        headers=headers)
    assert resp.get_json()['changedFields'] == []
    resp = client.get(f'{url}/versions', headers=headers)
    assert resp.get_json()['total'] == 2


# ------------------------------------------------------------ export/import
def test_export_import_round_trip(client, ids, inc8):
    headers = auth_header(ids['trainer_token'])
    resp = client.get(
        f"/api/lasak/trainer/export?module_id={ids['module1_id']}",
        headers=headers)
    assert resp.status_code == 200
    assert 'attachment' in resp.headers['Content-Disposition']
    pack = json.loads(resp.get_data(as_text=True))
    assert pack['format'] == 'lasak-content-pack'
    keys = {(i['type'], i['key']) for i in pack['items']}
    assert ('activity', 'topic:intro-ads:practice') in keys
    lesson_item = next(i for i in pack['items']
                       if i['type'] == 'lesson'
                       and i['fields'].get('kind') == 'learn'
                       and i['topicSlug'] == 'intro-ads')
    original_title = lesson_item['fields']['title']
    lesson_item['fields']['title'] = 'Imported Title'
    # Pack claims published; import must not escalate.
    lesson_item['contentStatus'] = 'published'
    lesson_item['status'] = 'published'

    resp = client.post('/api/lasak/trainer/import',
                       json={'pack': pack, 'dryRun': True},
                       headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['dryRun'] is True
    assert resp.get_json()['counts']['updated'] >= 1
    # Dry run wrote nothing.
    resp = client.get('/api/lasak/trainer/queue?type=lesson&q='
                      'Imported%20Title', headers=headers)
    assert resp.get_json()['total'] == 0

    resp = client.post('/api/lasak/trainer/import',
                       json={'pack': pack}, headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['counts']['updated'] >= 1
    resp = client.get('/api/lasak/trainer/queue?type=lesson&q='
                      'Imported%20Title', headers=headers)
    item = resp.get_json()['items'][0]
    assert item['contentStatus'] == 'draft'  # no escalation
    # Idempotent re-import: unchanged.
    resp = client.post('/api/lasak/trainer/import',
                       json={'pack': pack}, headers=headers)
    assert resp.get_json()['counts']['updated'] == 0
    assert resp.get_json()['counts']['created'] == 0
    # Explicit verifyImported lands verified, never published.
    lesson_item['fields']['title'] = 'Verified Import Title'
    resp = client.post('/api/lasak/trainer/import',
                       json={'pack': pack, 'verifyImported': True},
                       headers=headers)
    assert resp.status_code == 200
    resp = client.get('/api/lasak/trainer/queue?type=lesson&q='
                      'Verified%20Import', headers=headers)
    assert resp.get_json()['items'][0]['contentStatus'] == 'verified'
    # Restore original title for other tests.
    lesson_item['fields']['title'] = original_title
    client.post('/api/lasak/trainer/import', json={'pack': pack},
                headers=headers)

    # CSV export shape.
    resp = client.get('/api/lasak/trainer/export?format=csv',
                      headers=headers)
    assert resp.status_code == 200
    assert resp.mimetype == 'text/csv'
    assert resp.get_data(as_text=True).splitlines()[0].startswith(
        'type,key,module_number')
    assert client.get('/api/lasak/trainer/export?format=xml',
                      headers=headers).status_code == 400


def test_import_validation_rejects_bad_packs(client, ids):
    headers = auth_header(ids['trainer_token'])
    bad_packs = [
        {'format': 'lasak-content-pack', 'items': [
            {'type': 'lesson', 'key': 'x', 'moduleNumber': 1,
             'topicSlug': 'intro-ads', 'surprise': 1,
             'fields': {'kind': 'learn', 'title': 'T'}}]},
        {'format': 'lasak-content-pack', 'items': [
            {'type': 'lesson', 'key': 'x', 'moduleNumber': 1,
             'topicSlug': 'intro-ads',
             'fields': {'kind': 'learn', 'title': 'T',
                        'is_admin': True}}]},
        {'format': 'lasak-content-pack', 'items': [
            {'type': 'lesson', 'key': 'x', 'moduleNumber': 99,
             'topicSlug': 'intro-ads',
             'fields': {'kind': 'learn', 'title': 'T'}}]},
        {'format': 'other', 'items': [
            {'type': 'lesson', 'key': 'x', 'fields': {}}]},
        {'format': 'lasak-content-pack', 'items': []},
    ]
    for pack in bad_packs:
        resp = client.post('/api/lasak/trainer/import',
                           json={'pack': pack}, headers=headers)
        assert resp.status_code == 400, pack
    # CSV questions import: dry-run then apply, idempotent by key.
    csv_text = (
        'key,activity_key,prompt,type,options,correct,points,'
        'order_index\n'
        'topic:intro-ads:practice/question:7,'
        'topic:intro-ads:practice,What is ROAS?,mcq,'
        '"[{""id"": ""a"", ""label"": ""Return on ad spend""}]",'
        '"""a""",10,7\n')
    resp = client.post('/api/lasak/trainer/import',
                       json={'format': 'csv', 'csv': csv_text,
                             'dryRun': True}, headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['counts']['created'] == 1
    resp = client.post('/api/lasak/trainer/import',
                       json={'format': 'csv', 'csv': csv_text},
                       headers=headers)
    assert resp.get_json()['counts']['created'] == 1
    resp = client.post('/api/lasak/trainer/import',
                       json={'format': 'csv', 'csv': csv_text},
                       headers=headers)
    assert resp.get_json()['counts']['unchanged'] == 1
    resp = client.post('/api/lasak/trainer/import',
                       json={'format': 'csv',
                             'csv': 'key,evil\nx,y\n'},
                       headers=headers)
    assert resp.status_code == 400


# ------------------------------------------------------------------ video
def test_video_patch_allowlist_and_chapters(client, ids):
    headers = auth_header(ids['trainer_token'])
    url = f"/api/lasak/trainer/lessons/{ids['watch_id']}/video"
    for bad in ('javascript:alert(1)',
                'http://www.youtube.com/watch?v=abcdefghijk',
                'https://evil.example.com/embed/abc',
                'https://www.youtube.com/watch?v=',
                'data:text/html;base64,AAAA'):
        resp = client.patch(url, json={'url': bad}, headers=headers)
        assert resp.status_code == 400, bad
    resp = client.patch(url, json={
        'url': 'https://www.youtube.com/watch?v=abcdefghijk',
        'durationSeconds': 600,
        'chapters': [{'startSeconds': 0, 'title': 'Intro'},
                     {'startSeconds': 120, 'title': 'Deep dive'}],
        'transcript': 'Hello transcript',
        'captionsUrl': 'https://cdn.example.com/caps.vtt',
    }, headers=headers)
    assert resp.status_code == 200
    video = resp.get_json()['video']
    assert video['provider'] == 'youtube'
    assert video['embedUrl'] == \
        'https://www.youtube-nocookie.com/embed/abcdefghijk'
    assert video['chapters'][1]['title'] == 'Deep dive'
    # Chapters must be sorted and within duration.
    resp = client.patch(url, json={'chapters': [
        {'startSeconds': 100, 'title': 'B'},
        {'startSeconds': 50, 'title': 'A'}]}, headers=headers)
    assert resp.status_code == 400
    resp = client.patch(url, json={'chapters': [
        {'startSeconds': 9999, 'title': 'Too far'}]}, headers=headers)
    assert resp.status_code == 400
    resp = client.patch(url, json={'transcript': 'x' * 100001},
                        headers=headers)
    assert resp.status_code == 400
    resp = client.patch(url, json={'captionsUrl': 'http://x.test/c.vtt'},
                        headers=headers)
    assert resp.status_code == 400
    # Direct mp4 on any https host is allowed (on the learn lesson).
    resp = client.patch(
        f"/api/lasak/trainer/lessons/{ids['learn_id']}/video",
        json={'url': 'https://media.example.edu/intro.mp4',
              'durationSeconds': 300}, headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['video']['provider'] == 'direct'


def test_student_video_and_progress(client, ids, inc8):
    student_h = auth_header(ids['student_token'])
    url = f"/api/lasak/lessons/{ids['watch_id']}/video"
    resp = client.get(url, headers=student_h)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['hasVideo'] is True
    assert body['video']['transcript'] == 'Hello transcript'
    assert body['progress'] is None
    # Honest empty state: fresh published lesson with no video is in
    # module 1 (unlocked topic order may vary, so use trainer view
    # for the empty check and student view for a 404/empty either
    # way is not asserted).
    resp = client.post(f'{url}/progress',
                       json={'positionSeconds': 60,
                             'durationSeconds': 600},
                       headers=student_h)
    assert resp.status_code == 200
    assert resp.get_json()['percent'] == 10.0
    assert resp.get_json()['completed'] is False
    # Monotonic: seeking back does not regress resume position.
    resp = client.post(f'{url}/progress',
                       json={'positionSeconds': 10,
                             'durationSeconds': 600},
                       headers=student_h)
    assert resp.get_json()['positionSeconds'] == 60
    # Clamp beyond duration + complete at >=90%.
    resp = client.post(f'{url}/progress',
                       json={'positionSeconds': 99999,
                             'durationSeconds': 600},
                       headers=student_h)
    body = resp.get_json()
    assert body['positionSeconds'] == 600
    assert body['percent'] == 100.0
    assert body['completed'] is True
    # Resume position resets after completion; progress persists.
    resp = client.get(url, headers=student_h)
    progress = resp.get_json()['progress']
    assert progress['completed'] is True
    assert progress['resumePositionSeconds'] == 0
    assert progress['positionSeconds'] == 600
    # Analytics events were recorded for worker D's table.
    from lasak_increment8_models import LasakAnalyticsEvent
    app, _ids = inc8
    with app.app_context():
        events = LasakAnalyticsEvent.query.filter_by(
            entity_type='lasak_lesson',
            entity_id=ids['watch_id']).all()
        types = {e.event_type for e in events}
        assert 'video.completed' in types
        assert all(e.student_id == ids['student_id'] for e in events)
    # Staff non-trainer cannot use student progress; anonymous 401.
    assert client.post(f'{url}/progress',
                       json={'positionSeconds': 1},
                       headers=auth_header(
                           ids['staff_token'])).status_code == 403
    assert client.get(url).status_code == 401


def test_watch_step_integration(client, ids, inc8):
    """Completing the watch video completes the ordered watch step
    once 'learn' is done (XP via the existing ledger)."""
    from lasak_models import LasakTopicProgress
    from models import db
    app, _ids = inc8
    with app.app_context():
        prog = LasakTopicProgress(
            student_id=ids['student2_id'], topic_id=ids['topic1_id'],
            state='in_progress', steps_completed=['learn'])
        db.session.add(prog)
        db.session.commit()
    headers = auth_header(ids['student2_token'])
    resp = client.post(
        f"/api/lasak/lessons/{ids['watch_id']}/video/progress",
        json={'positionSeconds': 570, 'durationSeconds': 600},
        headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['completed'] is True
    assert body['watchStep']['attempted'] is True
    assert body['watchStep']['completed'] is True
    with app.app_context():
        prog = LasakTopicProgress.query.filter_by(
            student_id=ids['student2_id'],
            topic_id=ids['topic1_id']).first()
        assert 'watch' in (prog.steps_completed or [])
