"""Increment 8 worker D: pilot analytics, demo cohort, backup/restore,
Sentry-off-by-default.

Builds its OWN app/temp DB and registers lasak_pilot_bp locally so the
tests pass before the coordinator wires app.py. The analytics_events
table (migration 0009, worker A) is created by DDL here to the agreed
spec, and dropped in one test to prove graceful 503 degradation.
"""
import importlib.util
import io
import json
import os
import sys
import tarfile

import pytest
from sqlalchemy import text

_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_script(name):
    path = os.path.join(_BACKEND, 'scripts', f'{name}.py')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CREATE_ANALYTICS = (
    'CREATE TABLE IF NOT EXISTS lasak_analytics_events ('
    'id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, '
    'event_type VARCHAR(60), entity_type VARCHAR(40), '
    'entity_id INTEGER, "metadata" JSON, created_at DATETIME)')


@pytest.fixture(scope='module')
def pilot(tmp_path_factory):
    from app import create_app
    from models import Admin, Student, db
    from routes.auth import generate_token
    from routes.lasak_pilot import lasak_pilot_bp

    db_path = tmp_path_factory.mktemp('pilot') / 'pilot.db'
    app = create_app({'TESTING': True,
                      'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
                      'AUTH_RATE_LIMIT_ENABLED': False})
    if 'lasak_pilot' not in app.blueprints:
        app.register_blueprint(lasak_pilot_bp, url_prefix='/api/lasak')
    with app.app_context():
        alice = Student(name='Alice Pilot', email='alice@pilot.test')
        alice.set_password('alice-pilot-password')
        bob = Student(name='Bob Pilot', email='bob@pilot.test')
        bob.set_password('bob-pilot-password')
        admin = Admin(username='pilotadmin', email='admin@pilot.test',
                      role='superadmin')
        admin.set_password('admin-pilot-password')
        db.session.add_all([alice, bob, admin])
        db.session.commit()
        with db.engine.begin() as conn:
            conn.execute(text(CREATE_ANALYTICS))
        ids = {'alice': alice.id, 'bob': bob.id, 'admin': admin.id}
    tokens = {name: generate_token(ids[name], role) for name, role in
              [('alice', 'student'), ('bob', 'student'),
               ('admin', 'admin')]}
    tokens['staff'] = generate_token(ids['admin'], 'staff')
    return {'app': app, 'client': app.test_client(), 'ids': ids,
            'tokens': tokens}


def _auth(token):
    return {'Authorization': f'Bearer {token}'}


def _clear_events(pilot):
    from models import db
    with pilot['app'].app_context(), db.engine.begin() as conn:
        conn.execute(text(CREATE_ANALYTICS))
        conn.execute(text('DELETE FROM lasak_analytics_events'))


# --- analytics helper ---------------------------------------------------

def test_record_event_allowlist_and_pii_strip(pilot):
    from lasak_analytics import record_event, sanitize_metadata
    from models import db

    cleaned = sanitize_metadata({
        'module_id': 6, 'email': 'a@b.test', 'student_name': 'Alice',
        'nested': {'phone': '123', 'score': 90},
        'note': 'reach me at a@b.test please'})
    assert cleaned == {'module_id': 6, 'nested': {'score': 90}}

    _clear_events(pilot)
    with pilot['app'].app_context():
        assert record_event(pilot['ids']['alice'], 'not_a_real_event',
                            'lesson', 1) is False
        assert record_event(pilot['ids']['alice'], 'lesson_completed',
                            'lesson', 1,
                            {'module_id': 6, 'email': 'a@b.test'}) is True
        with db.engine.connect() as conn:
            rows = conn.execute(text(
                'SELECT event_type, "metadata" FROM '
                'lasak_analytics_events')).fetchall()
    assert len(rows) == 1
    assert json.loads(rows[0][1]) == {'module_id': 6}


def test_post_event_frontend_subset_and_own_only(pilot):
    _clear_events(pilot)
    client, tokens = pilot['client'], pilot['tokens']
    ok = client.post('/api/lasak/analytics/events',
                     json={'eventType': 'video_completed',
                           'entityType': 'video', 'entityId': 7,
                           'metadata': {'module_id': 6,
                                        'name': 'Alice'}},
                     headers=_auth(tokens['alice']))
    assert ok.status_code == 201 and ok.get_json()['recorded'] is True

    server_only = client.post(
        '/api/lasak/analytics/events',
        json={'eventType': 'module_completed', 'entityId': 6},
        headers=_auth(tokens['alice']))
    assert server_only.status_code == 403

    unknown = client.post('/api/lasak/analytics/events',
                          json={'eventType': 'hacked'},
                          headers=_auth(tokens['alice']))
    assert unknown.status_code == 400

    other = client.post(
        '/api/lasak/analytics/events',
        json={'eventType': 'tutor_used',
              'studentId': pilot['ids']['bob']},
        headers=_auth(tokens['alice']))
    assert other.status_code == 403

    anon = client.post('/api/lasak/analytics/events',
                       json={'eventType': 'tutor_used'})
    assert anon.status_code == 401
    staff = client.post('/api/lasak/analytics/events',
                        json={'eventType': 'tutor_used'},
                        headers=_auth(tokens['staff']))
    assert staff.status_code == 403


def test_post_event_rate_limit(pilot):
    from models import Student, db
    from routes.auth import generate_token
    _clear_events(pilot)
    with pilot['app'].app_context():
        eager = Student(name='Eager Pilot', email='eager@pilot.test')
        eager.set_password('eager-pilot-password')
        db.session.add(eager)
        db.session.commit()
        token = generate_token(eager.id, 'student')
    pilot['app'].config['ANALYTICS_RATE_LIMIT_PER_MINUTE'] = 2
    try:
        codes = [pilot['client'].post(
            '/api/lasak/analytics/events',
            json={'eventType': 'tutor_used'},
            headers=_auth(token)).status_code for _ in range(3)]
    finally:
        pilot['app'].config['ANALYTICS_RATE_LIMIT_PER_MINUTE'] = 60
    assert codes == [201, 201, 429]


def test_funnel_admin_only_and_counts(pilot):
    from lasak_analytics import record_event
    _clear_events(pilot)
    alice, bob = pilot['ids']['alice'], pilot['ids']['bob']
    with pilot['app'].app_context():
        for sid, event in [(alice, 'lesson_completed'),
                           (bob, 'lesson_completed'),
                           (alice, 'activity_completed'),
                           (alice, 'module_completed')]:
            assert record_event(sid, event, 'module', 6,
                                {'module_id': 6})
    client, tokens = pilot['client'], pilot['tokens']
    assert client.get('/api/lasak/admin/analytics/funnel').status_code \
        == 401
    for role in ('alice', 'staff'):
        resp = client.get('/api/lasak/admin/analytics/funnel',
                          headers=_auth(tokens[role]))
        assert resp.status_code == 403
    resp = client.get('/api/lasak/admin/analytics/funnel',
                      headers=_auth(tokens['admin']))
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['analyticsAvailable'] is True
    assert data['eventCounts']['lesson_completed'] == 2
    assert data['eventCounts']['module_completed'] == 1
    assert data['eventCounts']['certificate_issued'] == 0
    assert data['activeStudents7d'] == 2
    assert data['activeStudents28d'] == 2
    assert data['conversion']['lessonToActivity'] == {
        'fromStudents': 2, 'convertedStudents': 1, 'rate': 0.5}
    assert data['moduleFunnel'] == [{
        'moduleId': '6', 'lessonCompleted': 2, 'activityCompleted': 1,
        'moduleCompleted': 1, 'distinctStudents': 2}]
    bad = client.get('/api/lasak/admin/analytics/funnel?from=nope',
                     headers=_auth(tokens['admin']))
    assert bad.status_code == 400
    empty = client.get(
        '/api/lasak/admin/analytics/funnel?from=2999-01-01&to=2999-01-31',
        headers=_auth(tokens['admin'])).get_json()
    assert empty['eventCounts']['lesson_completed'] == 0


def test_missing_analytics_table_degrades_to_503(pilot):
    from lasak_analytics import record_event
    from models import db
    with pilot['app'].app_context():
        with db.engine.begin() as conn:
            conn.execute(text('DROP TABLE IF EXISTS lasak_analytics_events'))
        # Helper never raises, caller unaffected.
        assert record_event(pilot['ids']['alice'],
                            'lesson_completed', 'lesson', 1) is False
    # Client calls OUTSIDE a pushed app context (identity is cached
    # on flask.g per context; nesting would leak alice's identity).
    try:
        post = pilot['client'].post(
            '/api/lasak/analytics/events',
            json={'eventType': 'tutor_used'},
            headers=_auth(pilot['tokens']['alice']))
        assert post.status_code == 503
        assert post.get_json()['analyticsAvailable'] is False
        funnel = pilot['client'].get(
            '/api/lasak/admin/analytics/funnel',
            headers=_auth(pilot['tokens']['admin']))
        assert funnel.status_code == 503, funnel.get_data(as_text=True)
        assert funnel.get_json()['analyticsAvailable'] is False
    finally:
        with pilot['app'].app_context(), db.engine.begin() as conn:
            conn.execute(text(CREATE_ANALYTICS))


# --- demo cohort --------------------------------------------------------

def test_demo_seed_guard():
    demo = _load_script('seed_demo_cohort')
    with pytest.raises(demo.DemoSeedRefused):
        demo.assert_demo_allowed(environ={})
    with pytest.raises(demo.DemoSeedRefused):
        demo.assert_demo_allowed(flag=True,
                                 environ={'FLASK_ENV': 'production'})
    demo.assert_demo_allowed(flag=True, environ={})
    demo.assert_demo_allowed(environ={'LASAK_DEMO_SEED': '1'})


def test_demo_seed_idempotent_with_progress(pilot):
    demo = _load_script('seed_demo_cohort')
    from lasak_models import (LasakCourse, LasakEnrolment, LasakModule,
                              LasakModuleProgress, LasakPhase, LasakTopic)
    from models import Admin, Student, db

    with pilot['app'].app_context():
        course = LasakCourse(slug='demo-course', title='Demo Course')
        db.session.add(course)
        db.session.flush()
        phase = LasakPhase(course_id=course.id, title='Phase 1',
                           order_index=0)
        db.session.add(phase)
        db.session.flush()
        module = LasakModule(phase_id=phase.id, number=1, code='01',
                             title='Module 1', order_index=0)
        db.session.add(module)
        db.session.flush()
        db.session.add(LasakTopic(module_id=module.id, slug='t1',
                                  title='Topic 1', order_index=0))
        db.session.commit()

        lines = []
        summary = demo.seed_demo_cohort(students=3, environ={},
                                        out=lines.append)
        assert len(summary['created']) == 5  # 3 students+staff+trainer
        # Generated passwords printed once, and they actually work.
        cred_lines = [l for l in lines
                      if l.strip().startswith('demo-')
                      and ('(generated)' in l
                           or '(LASAK_DEMO_PASSWORD)' in l)]
        assert len(cred_lines) == 5
        email, password = cred_lines[0].split()[:2]
        student = Student.query.filter_by(email=email).first()
        assert student.check_password(password)

        lines2 = []
        again = demo.seed_demo_cohort(students=3, environ={},
                                      out=lines2.append)
        assert again['created'] == []
        assert not [l for l in lines2 if '@demo.lasak.local' in l]
        assert Student.query.filter(
            Student.email.like('demo-%@demo.lasak.local')).count() == 3
        roles = {a.email: a.role for a in Admin.query.filter(
            Admin.email.like('demo-%@demo.lasak.local')).all()}
        assert roles == {'demo-staff@demo.lasak.local': 'staff',
                         'demo-trainer@demo.lasak.local': 'trainer'}
        assert LasakEnrolment.query.count() == 3
        assert LasakModuleProgress.query.count() >= 3


# --- backup / restore ---------------------------------------------------

def _make_source(tmp_path):
    db_path = tmp_path / 'app.db'
    db_path.write_bytes(b'sqlite-bytes-v1')
    uploads = tmp_path / 'uploads'
    (uploads / 'sub').mkdir(parents=True)
    (uploads / 'a.txt').write_text('hello')
    (uploads / 'sub' / 'b.txt').write_text('world')
    return db_path, uploads


def test_backup_restore_round_trip(tmp_path):
    backup = _load_script('backup_restore')
    db_path, uploads = _make_source(tmp_path)
    archive = backup.backup_sqlite(str(db_path), str(uploads),
                                   str(tmp_path / 'backups'))
    assert os.path.isfile(archive)
    manifest = backup.verify_archive(archive)
    assert {f['path'] for f in manifest['files']} == {
        'db.sqlite3', 'uploads/a.txt', 'uploads/sub/b.txt'}

    target_db = tmp_path / 'restored' / 'app.db'
    target_uploads = tmp_path / 'restored' / 'uploads'
    backup.restore_sqlite(archive, str(target_db), str(target_uploads))
    assert target_db.read_bytes() == b'sqlite-bytes-v1'
    assert (target_uploads / 'sub' / 'b.txt').read_text() == 'world'

    # Overwrite refusal, then explicit force.
    with pytest.raises(backup.BackupError):
        backup.restore_sqlite(archive, str(target_db),
                              str(target_uploads))
    target_db.write_bytes(b'corrupted')
    backup.restore_sqlite(archive, str(target_db), str(target_uploads),
                          force=True)
    assert target_db.read_bytes() == b'sqlite-bytes-v1'


def test_backup_tamper_fails_checksum(tmp_path):
    backup = _load_script('backup_restore')
    db_path, uploads = _make_source(tmp_path)
    archive = backup.backup_sqlite(str(db_path), str(uploads),
                                   str(tmp_path / 'backups'))
    tampered = tmp_path / 'tampered.tar.gz'
    with tarfile.open(archive, 'r:gz') as src, \
            tarfile.open(tampered, 'w:gz') as dst:
        for member in src.getmembers():
            data = src.extractfile(member).read()
            if member.name == 'db.sqlite3':
                data = b'evil-bytes'
                member.size = len(data)
            dst.addfile(member, io.BytesIO(data))
    with pytest.raises(backup.BackupError, match='checksum'):
        backup.verify_archive(str(tampered))
    with pytest.raises(backup.BackupError):
        backup.restore_sqlite(str(tampered), str(tmp_path / 'x.db'),
                              str(tmp_path / 'x-uploads'))
    assert not (tmp_path / 'x.db').exists()


def test_postgres_commands_dry_run_no_password_in_argv():
    backup = _load_script('backup_restore')
    url = 'postgresql://lasak:s3cret-value@db.example.test:5433/lasak'
    argv, env = backup.postgres_commands(url, '/tmp/x.dump', 'backup')
    assert argv[0] == 'pg_dump' and '-Fc' in argv
    assert 's3cret-value' not in ' '.join(argv)
    assert env['PGPASSWORD'] == 's3cret-value'
    argv, _env = backup.postgres_commands(url, '/tmp/x.dump', 'restore')
    assert argv[0] == 'pg_restore' and '--clean' in argv
    lines = []
    assert backup.run_postgres(url, '/tmp/x.dump', 'backup',
                               dry_run=True, out=lines.append) is None
    assert 'pg_dump' in lines[0] and 's3cret-value' not in lines[0]


# --- Sentry -------------------------------------------------------------

def test_sentry_off_by_default_and_scrub(monkeypatch):
    from lasak_analytics import _scrub_sentry_event, init_error_tracking
    assert init_error_tracking(environ={}) is False
    assert init_error_tracking(environ={'SENTRY_DSN': ''}) is False
    # DSN set but SDK absent -> still off, never raises.
    monkeypatch.setitem(sys.modules, 'sentry_sdk', None)
    assert init_error_tracking(
        environ={'SENTRY_DSN': 'https://x@example.test/1'}) is False

    event = {'user': {'email': 'a@b.test'},
             'request': {'headers': {'Authorization': 'Bearer x'},
                         'url': 'https://example.test/'},
             'extra': {'email': 'a@b.test', 'module_id': 6},
             'message': 'failed for a@b.test'}
    scrubbed = _scrub_sentry_event(event)
    assert 'user' not in scrubbed
    assert 'headers' not in scrubbed['request']
    assert scrubbed['extra'] == {'module_id': 6}
    assert 'a@b.test' not in scrubbed['message']
