"""LASAK Increment 2 tests: seed, map/dashboard, progression, authz."""
import itertools

import pytest

from conftest import auth_header

_counter = itertools.count(1)


@pytest.fixture(scope='session')
def lasak_seeded(app):
    from lasak_service import seed_lasak
    with app.app_context():
        return seed_lasak()


def make_student(app, name='Lasak Student'):
    from models import Student, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        student = Student(name=name, email=f'lasak{n}@example.test',
                          role='student')
        student.set_password('lasak-test-password')
        db.session.add(student)
        db.session.commit()
        return student.id, generate_token(student.id, 'student')


def first_module_topics(client, token):
    resp = client.get('/api/lasak/course/map', headers=auth_header(token))
    assert resp.status_code == 200
    data = resp.get_json()
    modules = [m for p in data['phases'] for m in p['modules']]
    return data, modules


def test_seed_idempotent_and_counts(app, lasak_seeded):
    from lasak_models import LasakModule, LasakPhase, LasakSkill, LasakTopic
    from lasak_service import seed_lasak
    assert lasak_seeded['phases'] == 4
    assert lasak_seeded['modules'] == 18
    assert lasak_seeded['skills'] == 7
    assert lasak_seeded['topics'] >= 54
    with app.app_context():
        again = seed_lasak()
        assert again['modules'] == 18
        assert LasakPhase.query.count() == 4
        assert LasakModule.query.count() >= 18
        assert LasakSkill.query.count() == 7
        titles = [m.title for m in LasakModule.query.order_by(
            LasakModule.number).all() if m.number <= 18]
        assert titles[2] == 'Search Engine Optimization (SEO)'
        assert titles[5] == 'Google Ads & Paid Search'
        assert titles[17].startswith('Final Capstone')
        assert LasakTopic.query.count() >= 54


def test_map_node_states_and_dashboard_zero_xp(app, client, lasak_seeded):
    _, token = make_student(app)
    data, modules = first_module_topics(client, token)
    assert data['simulated'] is False
    assert len(data['phases']) == 4
    assert modules[0]['state'] == 'current'
    assert modules[1]['state'] == 'locked'
    boss = [m for m in modules if m['isBoss']]
    assert boss and all(m['state'] == 'locked' for m in boss)
    assert modules[0]['topics'][0]['state'] == 'current'
    assert modules[0]['topics'][1]['state'] == 'locked'

    resp = client.get('/api/lasak/student/dashboard',
                      headers=auth_header(token))
    assert resp.status_code == 200
    dash = resp.get_json()
    assert dash['student']['xp'] == 0
    assert dash['courseProgress']['completedModules'] == 0
    assert dash['courseProgress']['totalModules'] == 18
    assert all(s['score'] == 0 and s['evidenceCount'] == 0
               for s in dash['skills'])
    assert dash['continueLearning']['moduleCode'] == '01'


def test_step_order_idempotency_and_unlock(app, client, lasak_seeded):
    student_id, token = make_student(app)
    _, modules = first_module_topics(client, token)
    topic = modules[0]['topics'][0]
    headers = auth_header(token)

    # Out of order is rejected.
    resp = client.post(f"/api/lasak/topics/{topic['id']}/steps/watch/complete",
                       json={}, headers=headers)
    assert resp.status_code == 400

    # Body student_id is ignored (JWT identity only).
    resp = client.post(f"/api/lasak/topics/{topic['id']}/steps/learn/complete",
                       json={'student_id': 999999}, headers=headers)
    assert resp.status_code == 200
    first = resp.get_json()
    assert first['xpAwarded'] > 0
    assert first['alreadyCompleted'] is False

    # Double submit awards XP once.
    resp = client.post(f"/api/lasak/topics/{topic['id']}/steps/learn/complete",
                       json={}, headers=headers)
    assert resp.status_code == 200
    second = resp.get_json()
    assert second['xpAwarded'] == 0
    assert second['alreadyCompleted'] is True
    assert second['xpTotal'] == first['xpTotal']

    # Finish the topic; next topic unlocks.
    for step in ('watch', 'explore', 'practice', 'challenge', 'results'):
        resp = client.post(
            f"/api/lasak/topics/{topic['id']}/steps/{step}/complete",
            json={}, headers=headers)
        assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['topicState'] == 'completed'
    assert resp.get_json()['unlockedTopicId'] == modules[0]['topics'][1]['id']
    assert 'first_steps' in resp.get_json()['badgesAwarded']

    _, modules_after = first_module_topics(client, token)
    assert modules_after[0]['topics'][0]['state'] == 'completed'
    assert modules_after[0]['topics'][1]['state'] == 'current'

    dash = client.get('/api/lasak/student/dashboard',
                      headers=headers).get_json()
    # Increment 7: First Steps badge now awards 50 XP.
    assert dash['student']['xp'] == topic['xpReward'] + 50
    assert any(b['earned'] for b in dash['badges'])


def test_locked_topic_and_module_completion_unlocks_next(
        app, client, lasak_seeded):
    _, token = make_student(app)
    headers = auth_header(token)
    _, modules = first_module_topics(client, token)
    locked_topic = modules[1]['topics'][0]
    resp = client.post(
        f"/api/lasak/topics/{locked_topic['id']}/steps/learn/complete",
        json={}, headers=headers)
    assert resp.status_code == 403
    resp = client.get(f"/api/lasak/modules/{modules[1]['id']}",
                      headers=headers)
    assert resp.status_code == 403

    # Complete every topic in module 1.
    for topic in modules[0]['topics']:
        for step in ('learn', 'watch', 'explore', 'practice',
                     'challenge', 'results'):
            resp = client.post(
                f"/api/lasak/topics/{topic['id']}/steps/{step}/complete",
                json={}, headers=headers)
            assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['moduleState'] == 'completed'
    assert resp.get_json()['unlockedModuleId'] == modules[1]['id']

    _, after = first_module_topics(client, token)
    assert after[0]['state'] == 'completed'
    assert after[0]['stars'] == 3
    assert after[1]['state'] == 'current'

    dash = client.get('/api/lasak/student/dashboard',
                      headers=headers).get_json()
    # +50 First Steps badge XP (Increment 7 badge rewards).
    expected = (sum(t['xpReward'] for t in modules[0]['topics'])
                + modules[0]['xpReward'] + 50)
    assert dash['student']['xp'] == expected
    assert dash['courseProgress']['completedModules'] == 1


def test_authz_roles(app, client, seeded, lasak_seeded):
    assert client.get('/api/lasak/course/map').status_code == 401
    # Staff/admin tokens cannot use student progress endpoints.
    from routes.auth import generate_token
    with app.app_context():
        staff_token = generate_token(seeded['admin_id'], 'staff')
    assert client.get('/api/lasak/course/map',
                      headers=auth_header(staff_token)).status_code == 403
    assert client.get('/api/lasak/student/dashboard',
                      headers=auth_header(seeded['admin_token'])
                      ).status_code == 403
    # Admin curriculum list: student forbidden, admin allowed.
    assert client.get('/api/lasak/admin/modules',
                      headers=auth_header(seeded['alice_token'])
                      ).status_code == 403
    resp = client.get('/api/lasak/admin/modules',
                      headers=auth_header(seeded['admin_token']))
    assert resp.status_code == 200
    assert len(resp.get_json()['modules']) >= 18
    # Admin create draft module (excluded from student map).
    phase_id = resp.get_json()['modules'][0]['phaseId']
    resp = client.post('/api/lasak/admin/modules',
                       json={'phase_id': phase_id, 'number': 99,
                             'title': 'Draft Extra Module'},
                       headers=auth_header(seeded['admin_token']))
    assert resp.status_code in (201, 409)


def test_registration_cannot_self_assign_admin(app, client, lasak_seeded):
    from models import College, Student
    with app.app_context():
        college = College.query.filter_by(code='LASAK').first()
        assert college is not None
        college_id = college.id
    n = next(_counter)
    resp = client.post('/api/auth/register', json={
        'first_name': 'Role', 'last_name': 'Tester',
        'email': f'role{n}@example.test', 'password': 'role-test-password',
        'college_id': college_id, 'department': 'Digital Marketing',
        'role': 'admin',
    })
    assert resp.status_code == 201, resp.get_json()
    with app.app_context():
        student = Student.query.filter_by(
            email=f'role{n}@example.test').first()
        assert student.role == 'student'


def test_leaderboard_opt_in_only(app, client, lasak_seeded):
    _, token_a = make_student(app, name='Opted In')
    _, token_b = make_student(app, name='Opted Out')
    resp = client.patch('/api/lasak/student/settings',
                        json={'leaderboard_opt_in': True},
                        headers=auth_header(token_a))
    assert resp.status_code == 200
    resp = client.get('/api/lasak/leaderboard',
                      headers=auth_header(token_a))
    assert resp.status_code == 200
    names = [r['name'] for r in resp.get_json()['leaderboard']]
    assert 'Opted In' in names
    assert 'Opted Out' not in names
    assert all(set(r.keys()) <= {'name', 'xp', 'isYou', 'rank'}
               for r in resp.get_json()['leaderboard'])


def test_migration_fresh_upgrade(tmp_path, monkeypatch):
    """Alembic upgrade head on a fresh DB creates legacy + LASAK tables."""
    import os
    from alembic import command
    from alembic.config import Config as AlembicConfig
    from sqlalchemy import create_engine, inspect

    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = tmp_path / 'fresh.db'
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{db_path}')
    cfg = AlembicConfig(os.path.join(backend_dir, 'alembic.ini'))
    command.upgrade(cfg, 'head')
    engine = create_engine(f'sqlite:///{db_path}')
    tables = set(inspect(engine).get_table_names())
    assert 'students' in tables and 'admin' in tables
    assert 'lasak_courses' in tables
    assert 'lasak_xp_transactions' in tables
    cols = {c['name'] for c in inspect(engine).get_columns('students')}
    assert {'role', 'avatar_url', 'leaderboard_opt_in'} <= cols
    # Downgrade one step removes LASAK tables, keeps legacy.
    command.downgrade(cfg, '0001_baseline')
    tables = set(inspect(engine).get_table_names())
    assert 'students' in tables
    assert 'lasak_courses' not in tables
    engine.dispose()
