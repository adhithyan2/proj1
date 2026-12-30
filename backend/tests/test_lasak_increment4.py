"""LASAK Increment 4 tests: AI tutor (mocked provider), workflow
builder, prompt library, admin console + audit, skill-score formula,
staff submission file download."""
import itertools
import os
import uuid

import pytest

from conftest import auth_header

_counter = itertools.count(5000)


@pytest.fixture(scope='session')
def inc4_seeded(app):
    from lasak_service import seed_lasak
    with app.app_context():
        return seed_lasak()


def make_student(app, name='Inc4 Student'):
    from models import Student, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        student = Student(
            name=name,
            email=f'inc4-{n}-{uuid.uuid4().hex[:6]}@example.test',
            role='student')
        student.set_password('inc4-test-password')
        db.session.add(student)
        db.session.commit()
        return student.id, generate_token(student.id, 'student')


def make_staff(app, role='staff', is_active=True):
    from models import Admin, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        admin = Admin(username=f'inc4staff{n}',
                      email=f'inc4staff{n}@example.test',
                      role=role, name=f'Inc4 Staff {n}',
                      is_active=is_active)
        admin.set_password('staff-test-password')
        db.session.add(admin)
        db.session.commit()
        return admin.id, generate_token(
            admin.id, 'admin' if role in ('admin', 'superadmin')
            else role)


def first_topic_id(app):
    from lasak_models import LasakModule
    with app.app_context():
        module = LasakModule.query.filter_by(number=1).first()
        return module.id, module.topics[0].id


def make_conversation(client, token, **kwargs):
    resp = client.post('/api/lasak/tutor/conversations', json=kwargs,
                       headers=auth_header(token))
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()['conversation']['id']


def post_message(client, token, conversation_id, **kwargs):
    return client.post(
        f'/api/lasak/tutor/conversations/{conversation_id}/messages',
        json=kwargs, headers=auth_header(token))


# ---------------------------------------------------------------- tutor
def test_tutor_status_demo_mode_without_key(app, client, inc4_seeded,
                                            monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    _sid, token = make_student(app)
    resp = client.get('/api/lasak/tutor/status',
                      headers=auth_header(token))
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['providerConfigured'] is False
    assert data['mode'] == 'demo_lesson'
    assert 'not AI' in data['label']
    assert data['dailyLimit'] >= 1
    assert data['remaining'] == data['dailyLimit'] - data['usedToday']
    # No token / staff token rejected.
    assert client.get('/api/lasak/tutor/status').status_code == 401
    _staff_id, staff_token = make_staff(app)
    assert client.get('/api/lasak/tutor/status',
                      headers=auth_header(staff_token)).status_code == 403


def test_tutor_demo_lesson_and_unavailable(app, client, inc4_seeded,
                                           monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    _sid, token = make_student(app)
    module_id, topic_id = first_topic_id(app)
    conv = make_conversation(client, token, topic_id=topic_id)
    resp = post_message(client, token, conv,
                        message='Explain this topic simply')
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data['source'] == 'demo_lesson'
    assert data['simulated'] is True
    assert 'not AI' in data['reply']
    # Demo replies do not consume quota.
    assert data['quota']['usedToday'] == 0

    bare = make_conversation(client, token)
    resp = post_message(client, token, bare,
                        message='Explain quantum marketing funnels')
    assert resp.status_code == 503
    assert resp.get_json()['source'] == 'unavailable'


def test_tutor_guardrail_refuses_answers_without_quota(
        app, client, inc4_seeded, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'test-key')
    monkeypatch.setenv('LASAK_TUTOR_DAILY_LIMIT', '1')
    calls = []

    def fake_provider(messages, model=None, timeout=30):
        calls.append(messages)
        return {'text': 'Here is the concept explained.',
                'model': 'fake-model', 'tokens': 42}

    monkeypatch.setattr('lasak_tutor.call_provider', fake_provider)
    _sid, token = make_student(app)
    conv = make_conversation(client, token)
    for phrase in ('Give me the answer to this challenge question',
                   'Which option is correct?',
                   'Tell me the correct answer please'):
        resp = post_message(client, token, conv, message=phrase)
        assert resp.status_code == 200, resp.get_json()
        data = resp.get_json()
        assert data['source'] == 'guardrail'
        assert data['quota']['remaining'] == 1  # not consumed
    assert calls == []  # provider never called for refusals

    # The one real AI answer still fits in the quota of 1.
    resp = post_message(client, token, conv,
                        message='Explain what a funnel is')
    assert resp.status_code == 200
    assert resp.get_json()['source'] == 'ai'
    assert len(calls) == 1


def test_tutor_ai_mock_grounding_modes_and_quota(
        app, client, inc4_seeded, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'test-key')
    monkeypatch.setenv('LASAK_TUTOR_DAILY_LIMIT', '2')
    captured = {}

    def fake_provider(messages, model=None, timeout=30):
        captured['messages'] = messages
        return {'text': 'Mocked tutor explanation.',
                'model': 'fake-model', 'tokens': 123}

    monkeypatch.setattr('lasak_tutor.call_provider', fake_provider)
    _sid, token = make_student(app)
    module_id, topic_id = first_topic_id(app)
    conv = make_conversation(client, token, module_id=module_id,
                             topic_id=topic_id, mode='tamil')
    resp = post_message(client, token, conv,
                        message='Idhai explain pannunga', mode='tamil')
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data['source'] == 'ai'
    assert data['reply'] == 'Mocked tutor explanation.'
    assert data['quota'] == {'dailyLimit': 2, 'usedToday': 1,
                             'remaining': 1}
    system = captured['messages'][0]['content']
    assert 'Tamil' in system
    assert 'LESSON CONTEXT' in system
    assert 'never' in system.lower()  # no direct assessment answers

    resp = post_message(client, token, conv,
                        message='Explain it again', mode='simple')
    assert resp.get_json()['quota']['remaining'] == 0
    assert 'simple English' in captured['messages'][0]['content']

    resp = post_message(client, token, conv,
                        message='One more explanation please')
    assert resp.status_code == 429
    assert resp.get_json()['quota']['remaining'] == 0


def test_tutor_provider_failure_falls_back_honestly(
        app, client, inc4_seeded, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'test-key')

    def failing_provider(messages, model=None, timeout=30):
        raise RuntimeError('provider down')

    monkeypatch.setattr('lasak_tutor.call_provider', failing_provider)
    _sid, token = make_student(app)
    _module_id, topic_id = first_topic_id(app)
    conv = make_conversation(client, token, topic_id=topic_id)
    resp = post_message(client, token, conv,
                        message='Explain this topic')
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['source'] == 'demo_lesson'  # never faked as AI
    assert data['quota']['usedToday'] == 0


def test_tutor_attempt_evidence_and_ownership(
        app, client, inc4_seeded, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'test-key')
    captured = {}

    def fake_provider(messages, model=None, timeout=30):
        captured['messages'] = messages
        return {'text': 'Why those answers missed the concept.',
                'model': 'fake-model', 'tokens': 10}

    monkeypatch.setattr('lasak_tutor.call_provider', fake_provider)
    student_id, token = make_student(app)
    _other_id, other_token = make_student(app)
    from lasak_activity_models import (
        LasakActivity, LasakActivityAttempt,
    )
    from models import db
    with app.app_context():
        activity = LasakActivity.query.filter_by(kind='practice') \
            .first()
        question = activity.questions[0]
        attempt = LasakActivityAttempt(
            student_id=student_id, activity_id=activity.id,
            answers={}, score_percent=40, passed=False,
            feedback=[{'questionId': question.id, 'correct': False,
                       'explanation': question.explanation,
                       'pointsEarned': 0, 'points': question.points}])
        db.session.add(attempt)
        db.session.commit()
        attempt_id, explanation = attempt.id, question.explanation

    conv = make_conversation(client, token)
    resp = post_message(client, token, conv,
                        message='Why did I get that wrong?',
                        attempt_id=attempt_id)
    assert resp.status_code == 200, resp.get_json()
    system = captured['messages'][0]['content']
    assert '40%' in system
    assert explanation[:40] in system

    # Another student cannot use this attempt or conversation.
    other_conv = make_conversation(client, other_token)
    resp = post_message(client, other_token, other_conv,
                        message='Explain my attempt',
                        attempt_id=attempt_id)
    assert resp.status_code == 404
    assert client.get(f'/api/lasak/tutor/conversations/{conv}',
                      headers=auth_header(other_token)
                      ).status_code == 404
    assert post_message(client, other_token, conv,
                        message='hi').status_code == 404
    # Own conversation list/detail work.
    resp = client.get('/api/lasak/tutor/conversations',
                      headers=auth_header(token))
    assert any(c['id'] == conv
               for c in resp.get_json()['conversations'])
    resp = client.get(f'/api/lasak/tutor/conversations/{conv}',
                      headers=auth_header(token))
    assert len(resp.get_json()['conversation']['messages']) == 2


def test_tutor_rate_limit_pattern(app, client, inc4_seeded,
                                  monkeypatch):
    from ratelimit import reset_rate_limits
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    _sid, token = make_student(app)
    _module_id, topic_id = first_topic_id(app)
    conv = make_conversation(client, token, topic_id=topic_id)
    reset_rate_limits()
    app.config['AUTH_RATE_LIMIT_ENABLED'] = True
    app.config['AUTH_RATE_LIMIT_PER_MINUTE'] = 2
    try:
        assert post_message(client, token, conv,
                            message='Explain').status_code == 200
        assert post_message(client, token, conv,
                            message='Explain more').status_code == 200
        resp = post_message(client, token, conv, message='And more')
        assert resp.status_code == 429
    finally:
        app.config['AUTH_RATE_LIMIT_ENABLED'] = False
        reset_rate_limits()


# ------------------------------------------------------------- workflows
def sample_graph(external=True, approval=True):
    nodes = [
        {'id': 'n1', 'type': 'trigger', 'label': 'New lead',
         'config': {}, 'x': 0, 'y': 0},
        {'id': 'n2', 'type': 'ai', 'label': 'Draft reply',
         'config': {}, 'x': 1, 'y': 0},
    ]
    edges = [{'id': 'e1', 'source': 'n1', 'target': 'n2'}]
    if approval:
        nodes.append({'id': 'n3', 'type': 'approval',
                      'label': 'Human approves', 'config': {},
                      'x': 2, 'y': 0})
        edges.append({'id': 'e2', 'source': 'n2', 'target': 'n3'})
        action_from = 'n3'
    else:
        action_from = 'n2'
    nodes.append({'id': 'n4', 'type': 'action', 'label': 'Send email',
                  'config': {'external': external}, 'x': 3, 'y': 0})
    nodes.append({'id': 'n5', 'type': 'output', 'label': 'Done',
                  'config': {}, 'x': 4, 'y': 0})
    edges.append({'id': 'e3', 'source': action_from, 'target': 'n4'})
    edges.append({'id': 'e4', 'source': 'n4', 'target': 'n5'})
    return {'nodes': nodes, 'edges': edges}


def create_workflow(client, token, graph=None, title='My workflow'):
    resp = client.post('/api/lasak/workflows',
                       json={'title': title,
                             'graph': graph or sample_graph()},
                       headers=auth_header(token))
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()['workflow']['id']


def test_workflow_crud_validation_and_ownership(app, client,
                                                inc4_seeded):
    _sid, token = make_student(app)
    _oid, other_token = make_student(app)
    workflow_id = create_workflow(client, token)

    resp = client.post(f'/api/lasak/workflows/{workflow_id}/validate',
                       json={}, headers=auth_header(token))
    assert resp.get_json()['valid'] is True

    # Other students cannot see/edit/delete it.
    assert client.get(f'/api/lasak/workflows/{workflow_id}',
                      headers=auth_header(other_token)
                      ).status_code == 404
    assert client.put(f'/api/lasak/workflows/{workflow_id}',
                      json={'title': 'Hijack'},
                      headers=auth_header(other_token)
                      ).status_code == 404
    assert client.delete(f'/api/lasak/workflows/{workflow_id}',
                         headers=auth_header(other_token)
                         ).status_code == 404

    resp = client.put(f'/api/lasak/workflows/{workflow_id}',
                      json={'title': 'Renamed workflow'},
                      headers=auth_header(token))
    assert resp.get_json()['workflow']['title'] == 'Renamed workflow'
    resp = client.get('/api/lasak/workflows',
                      headers=auth_header(token))
    assert any(w['id'] == workflow_id
               for w in resp.get_json()['workflows'])
    assert client.delete(f'/api/lasak/workflows/{workflow_id}',
                         headers=auth_header(token)).status_code == 200
    assert client.get(f'/api/lasak/workflows/{workflow_id}',
                      headers=auth_header(token)).status_code == 404


def test_workflow_validation_errors(app, client, inc4_seeded):
    _sid, token = make_student(app)

    # External action without approval ancestor.
    workflow_id = create_workflow(
        client, token, graph=sample_graph(approval=False))
    resp = client.post(f'/api/lasak/workflows/{workflow_id}/validate',
                       json={}, headers=auth_header(token))
    data = resp.get_json()
    assert data['valid'] is False
    assert any('approval' in e for e in data['errors'])
    resp = client.post(f'/api/lasak/workflows/{workflow_id}/simulate',
                       json={}, headers=auth_header(token))
    assert resp.status_code == 400

    # Internal action needs no approval.
    workflow_id = create_workflow(
        client, token, graph=sample_graph(external=False,
                                          approval=False))
    resp = client.post(f'/api/lasak/workflows/{workflow_id}/validate',
                       json={}, headers=auth_header(token))
    assert resp.get_json()['valid'] is True

    # Cycle.
    cyclic = sample_graph()
    cyclic['edges'].append({'id': 'e9', 'source': 'n5',
                            'target': 'n1'})
    workflow_id = create_workflow(client, token, graph=cyclic)
    resp = client.post(f'/api/lasak/workflows/{workflow_id}/validate',
                       json={}, headers=auth_header(token))
    assert resp.get_json()['valid'] is False
    assert any('Cycle' in e for e in resp.get_json()['errors'])

    # No trigger, duplicate ids, bad edge, disconnected + no output.
    broken = {'nodes': [
        {'id': 'a', 'type': 'ai', 'label': 'A', 'config': {}},
        {'id': 'a', 'type': 'ai', 'label': 'A again', 'config': {}},
        {'id': 'b', 'type': 'input', 'label': 'Lonely', 'config': {}},
    ], 'edges': [{'id': 'e1', 'source': 'a', 'target': 'missing'}]}
    workflow_id = create_workflow(client, token, graph=broken)
    resp = client.post(f'/api/lasak/workflows/{workflow_id}/validate',
                       json={}, headers=auth_header(token))
    data = resp.get_json()
    assert data['valid'] is False
    joined = ' '.join(data['errors'])
    assert 'Duplicate' in joined and 'trigger' in joined
    assert any('output' in w for w in data['warnings'])


def test_workflow_simulate_approval_pause_resume_reject(
        app, client, inc4_seeded):
    _sid, token = make_student(app)
    _oid, other_token = make_student(app)
    workflow_id = create_workflow(client, token)

    resp = client.post(f'/api/lasak/workflows/{workflow_id}/simulate',
                       json={}, headers=auth_header(token))
    assert resp.status_code == 201, resp.get_json()
    run = resp.get_json()['run']
    assert run['status'] == 'awaiting_approval'
    assert run['simulated'] is True
    step_types = [s['type'] for s in run['steps']]
    assert step_types == ['trigger', 'ai', 'approval']
    assert all('[simulated]' in s['output'] for s in run['steps'])

    # Only the owner can resume.
    assert client.post(f"/api/lasak/workflow-runs/{run['id']}/resume",
                       json={'approved': True},
                       headers=auth_header(other_token)
                       ).status_code == 404
    resp = client.post(f"/api/lasak/workflow-runs/{run['id']}/resume",
                       json={'approved': True},
                       headers=auth_header(token))
    run = resp.get_json()['run']
    assert run['status'] == 'completed'
    assert [s['type'] for s in run['steps']] == [
        'trigger', 'ai', 'approval', 'action', 'output']
    assert all(s['status'] == 'completed' for s in run['steps'])
    # Resuming a finished run conflicts.
    assert client.post(f"/api/lasak/workflow-runs/{run['id']}/resume",
                       json={'approved': True},
                       headers=auth_header(token)).status_code == 409

    # Rejection stops before the external action.
    resp = client.post(f'/api/lasak/workflows/{workflow_id}/simulate',
                       json={}, headers=auth_header(token))
    run2 = resp.get_json()['run']
    resp = client.post(f"/api/lasak/workflow-runs/{run2['id']}/resume",
                       json={'approved': False},
                       headers=auth_header(token))
    run2 = resp.get_json()['run']
    assert run2['status'] == 'rejected'
    assert 'action' not in [s['type'] for s in run2['steps']]

    resp = client.get(f'/api/lasak/workflows/{workflow_id}/runs',
                      headers=auth_header(token))
    assert len(resp.get_json()['runs']) == 2


def test_workflow_examples_seeded_and_copyable(app, client,
                                               inc4_seeded):
    _sid, token = make_student(app)
    resp = client.get('/api/lasak/workflows/examples',
                      headers=auth_header(token))
    assert resp.status_code == 200
    examples = resp.get_json()['examples']
    assert len(examples) >= 3
    assert all(e['isSeed'] for e in examples)
    # Examples validate and simulate (pausing at approval).
    example_id = examples[0]['id']
    resp = client.post(f'/api/lasak/workflows/{example_id}/validate',
                       json={}, headers=auth_header(token))
    assert resp.get_json()['valid'] is True
    # Seed workflows are not editable in place.
    assert client.put(f'/api/lasak/workflows/{example_id}',
                      json={'title': 'Nope'},
                      headers=auth_header(token)).status_code == 404
    resp = client.post('/api/lasak/workflows',
                       json={'copyFromId': example_id},
                       headers=auth_header(token))
    assert resp.status_code == 201
    copied = resp.get_json()['workflow']
    assert copied['mine'] is True and not copied['isSeed']
    assert copied['graph']['nodes']


# ---------------------------------------------------------------- prompts
def test_prompt_library_crud_authz_search(app, client, inc4_seeded):
    _sid, token = make_student(app)
    _oid, other_token = make_student(app)

    resp = client.get('/api/lasak/prompts', headers=auth_header(token))
    prompts = resp.get_json()['prompts']
    seeds = [p for p in prompts if p['isSeed']]
    assert len(seeds) >= 8
    assert all(p['variables'] for p in seeds)

    resp = client.get('/api/lasak/prompts?q=fact-check',
                      headers=auth_header(token))
    assert any('Fact-Check' in p['title']
               for p in resp.get_json()['prompts'])
    resp = client.get('/api/lasak/prompts?category=seo',
                      headers=auth_header(token))
    assert resp.get_json()['prompts']
    assert all(p['category'] == 'seo'
               for p in resp.get_json()['prompts'])

    resp = client.post('/api/lasak/prompts', json={
        'title': 'My private prompt', 'category': 'ads',
        'tags': ['test'],
        'body': 'Write an ad for {{product}} in {{city}} and '
                'mention {{product}} again.'},
        headers=auth_header(token))
    assert resp.status_code == 201, resp.get_json()
    prompt = resp.get_json()['prompt']
    assert prompt['variables'] == ['product', 'city']
    assert prompt['shared'] is False
    # Private prompt invisible to others.
    assert client.get(f"/api/lasak/prompts/{prompt['id']}",
                      headers=auth_header(other_token)
                      ).status_code == 404

    # Share it: others can read but not edit/delete.
    resp = client.patch(f"/api/lasak/prompts/{prompt['id']}",
                        json={'shared': True},
                        headers=auth_header(token))
    assert resp.get_json()['prompt']['shared'] is True
    assert client.get(f"/api/lasak/prompts/{prompt['id']}",
                      headers=auth_header(other_token)
                      ).status_code == 200
    assert client.patch(f"/api/lasak/prompts/{prompt['id']}",
                        json={'title': 'Hijack'},
                        headers=auth_header(other_token)
                        ).status_code == 403
    assert client.delete(f"/api/lasak/prompts/{prompt['id']}",
                         headers=auth_header(other_token)
                         ).status_code == 403
    # Seed prompts are read-only too.
    assert client.patch(f"/api/lasak/prompts/{seeds[0]['id']}",
                        json={'title': 'Hijack'},
                        headers=auth_header(token)).status_code == 403

    resp = client.get('/api/lasak/prompts?shared=true',
                      headers=auth_header(other_token))
    assert any(p['id'] == prompt['id']
               for p in resp.get_json()['prompts'])
    assert client.delete(f"/api/lasak/prompts/{prompt['id']}",
                         headers=auth_header(token)).status_code == 200


def test_seed_increment4_idempotent(app, inc4_seeded):
    from lasak_increment4_models import LasakPrompt, LasakWorkflow
    from lasak_service import seed_lasak
    with app.app_context():
        before = (LasakPrompt.query.filter_by(is_seed=True).count(),
                  LasakWorkflow.query.filter_by(is_seed=True).count())
        result = seed_lasak()
        after = (LasakPrompt.query.filter_by(is_seed=True).count(),
                 LasakWorkflow.query.filter_by(is_seed=True).count())
    assert before == after
    assert result['starterPrompts'] == before[0]
    assert result['exampleWorkflows'] == before[1]


# ------------------------------------------------------------------ admin
def test_admin_authz_and_inactive(app, client, seeded, inc4_seeded):
    _sid, student_token = make_student(app)
    assert client.get('/api/lasak/admin/overview').status_code == 401
    assert client.get('/api/lasak/admin/overview',
                      headers=auth_header(student_token)
                      ).status_code == 403
    _staff_id, staff_token = make_staff(app)
    assert client.get('/api/lasak/admin/overview',
                      headers=auth_header(staff_token)
                      ).status_code == 403
    _inactive_id, inactive_token = make_staff(
        app, role='superadmin', is_active=False)
    assert client.get('/api/lasak/admin/overview',
                      headers=auth_header(inactive_token)
                      ).status_code == 403
    resp = client.get('/api/lasak/admin/overview',
                      headers=auth_header(seeded['admin_token']))
    assert resp.status_code == 200
    counts = resp.get_json()['counts']
    assert counts['modules'] >= 18 and counts['students'] >= 2


def test_admin_staff_create_assign_and_audit(app, client, seeded,
                                             inc4_seeded):
    admin_headers = auth_header(seeded['admin_token'])
    student_id, _token = make_student(app)
    n = next(_counter)
    email = f'mentor{n}@example.test'
    resp = client.post('/api/lasak/admin/staff', json={
        'name': 'Mentor One', 'email': email,
        'password': 'mentor-password', 'role': 'staff'},
        headers=admin_headers)
    assert resp.status_code == 201, resp.get_json()
    staff = resp.get_json()['staff']
    assert staff['isActive'] is True and staff['role'] == 'staff'
    assert 'password' not in staff
    from models import Admin
    with app.app_context():
        row = Admin.query.get(staff['id'])
        assert row.password != 'mentor-password'
        assert row.check_password('mentor-password')
    # Duplicate + weak password rejected.
    assert client.post('/api/lasak/admin/staff', json={
        'name': 'Dupe', 'email': email,
        'password': 'mentor-password'},
        headers=admin_headers).status_code == 409
    assert client.post('/api/lasak/admin/staff', json={
        'name': 'Weak', 'email': f'weak{n}@example.test',
        'password': 'short'},
        headers=admin_headers).status_code == 400

    resp = client.get('/api/lasak/admin/staff', headers=admin_headers)
    assert any(s['id'] == staff['id']
               for s in resp.get_json()['staff'])
    resp = client.get('/api/lasak/admin/students',
                      headers=admin_headers)
    assert any(s['id'] == student_id
               for s in resp.get_json()['students'])

    resp = client.post('/api/lasak/admin/staff-assignments', json={
        'staff_id': staff['id'], 'student_id': student_id},
        headers=admin_headers)
    assert resp.status_code == 201, resp.get_json()
    resp = client.post('/api/lasak/admin/staff-assignments', json={
        'staffId': staff['id'], 'studentId': student_id},
        headers=admin_headers)
    assert resp.status_code == 200
    assert resp.get_json()['alreadyAssigned'] is True

    resp = client.get('/api/lasak/admin/audit-log',
                      headers=admin_headers)
    actions = [e['action'] for e in resp.get_json()['auditLog']]
    assert 'staff.create' in actions
    assert 'staff.assign' in actions
    resp = client.get('/api/lasak/admin/audit-log?action=staff.create',
                      headers=admin_headers)
    assert resp.get_json()['auditLog']
    assert all(e['action'] == 'staff.create'
               for e in resp.get_json()['auditLog'])


def test_admin_curriculum_badges_settings_reports(
        app, client, seeded, inc4_seeded, monkeypatch):
    admin_headers = auth_header(seeded['admin_token'])
    resp = client.get('/api/lasak/admin/curriculum',
                      headers=admin_headers)
    assert resp.status_code == 200
    phases = resp.get_json()['phases']
    modules = [m for p in phases for m in p['modules']]
    assert len(phases) == 4 and len(modules) >= 18
    # Seeded modules 1-18 all have topics (an earlier test may add a
    # topic-less draft module 99).
    assert all(m['topics'] for m in modules if m['number'] <= 18)

    module = next(m for m in modules if m['number'] == 1)
    original_xp, original_passing = module['xpReward'], \
        module['passingScore']
    resp = client.patch(f"/api/lasak/admin/modules/{module['id']}",
                        json={'xp_reward': original_xp + 5,
                              'passing_score': 75},
                        headers=admin_headers)
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['xpReward'] == original_xp + 5
    assert resp.get_json()['passingScore'] == 75
    topic = module['topics'][0]
    resp = client.patch(f"/api/lasak/admin/topics/{topic['id']}",
                        json={'xp_reward': topic['xpReward'] + 5},
                        headers=admin_headers)
    assert resp.get_json()['xpReward'] == topic['xpReward'] + 5
    # Restore so later tests see seeded values.
    client.patch(f"/api/lasak/admin/modules/{module['id']}",
                 json={'xp_reward': original_xp,
                       'passing_score': original_passing},
                 headers=admin_headers)
    client.patch(f"/api/lasak/admin/topics/{topic['id']}",
                 json={'xp_reward': topic['xpReward']},
                 headers=admin_headers)

    resp = client.get('/api/lasak/admin/badges', headers=admin_headers)
    badges = resp.get_json()['badges']
    assert badges
    badge = badges[0]
    resp = client.patch(f"/api/lasak/admin/badges/{badge['id']}",
                        json={'xp_reward': 25}, headers=admin_headers)
    assert resp.get_json()['badge']['xpReward'] == 25
    client.patch(f"/api/lasak/admin/badges/{badge['id']}",
                 json={'xp_reward': badge['xpReward']},
                 headers=admin_headers)

    resp = client.get('/api/lasak/admin/settings',
                      headers=admin_headers)
    assert resp.status_code == 200
    assert 'tutor_daily_limit' in resp.get_json()['settings']
    resp = client.patch('/api/lasak/admin/settings',
                        json={'tutor_daily_limit': 7,
                              'level_xp': 500},
                        headers=admin_headers)
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['effective']['tutor_daily_limit'] == 7
    # The override drives the tutor status endpoint.
    monkeypatch.delenv('LASAK_TUTOR_DAILY_LIMIT', raising=False)
    _sid, token = make_student(app)
    resp = client.get('/api/lasak/tutor/status',
                      headers=auth_header(token))
    assert resp.get_json()['dailyLimit'] == 7
    resp = client.patch('/api/lasak/admin/settings',
                        json={'tutor_daily_limit': None},
                        headers=admin_headers)
    assert resp.status_code == 200
    assert client.patch('/api/lasak/admin/settings',
                        json={'nonsense_key': 1},
                        headers=admin_headers).status_code == 400
    assert client.patch('/api/lasak/admin/settings',
                        json={'level_xp': -5},
                        headers=admin_headers).status_code == 400

    resp = client.get('/api/lasak/admin/reports/summary',
                      headers=admin_headers)
    assert resp.status_code == 200
    report = resp.get_json()
    assert report['students'] >= 2
    assert 'activityAttempts' in report and 'modules' in report

    resp = client.get('/api/lasak/admin/audit-log?limit=100',
                      headers=admin_headers)
    actions = {e['action'] for e in resp.get_json()['auditLog']}
    assert {'module.update', 'topic.update', 'badge.update',
            'settings.update'} <= actions


def test_review_decision_is_audited(app, client, seeded, inc4_seeded):
    admin_headers = auth_header(seeded['admin_token'])
    student_id, _token = make_student(app)
    staff_id, staff_token = make_staff(app)
    resp = client.post('/api/lasak/admin/staff-assignments', json={
        'staff_id': staff_id, 'student_id': student_id},
        headers=admin_headers)
    assert resp.status_code in (200, 201)
    from lasak_activity_models import (
        LasakAssignment, LasakAssignmentSubmission,
    )
    from models import db
    with app.app_context():
        assignment = LasakAssignment.query.order_by(
            LasakAssignment.id).first()
        submission = LasakAssignmentSubmission(
            assignment_id=assignment.id, student_id=student_id,
            text='My assignment work', status='submitted')
        db.session.add(submission)
        db.session.commit()
        submission_id = submission.id
    resp = client.post(
        f'/api/lasak/submissions/{submission_id}/review',
        json={'decision': 'approve', 'marks': 88,
              'feedback': 'Good work'},
        headers=auth_header(staff_token))
    assert resp.status_code == 200, resp.get_json()
    resp = client.get(
        '/api/lasak/admin/audit-log?action=submission.review',
        headers=admin_headers)
    entries = resp.get_json()['auditLog']
    assert any(e['entityId'] == submission_id
               and e['details']['decision'] == 'approve'
               for e in entries)


# ------------------------------------------------------------ skill scores
def test_skill_scores_evidence_weighted(app, inc4_seeded):
    from lasak_activity_models import (
        LasakActivity, LasakActivityAttempt, LasakAssignment,
        LasakAssignmentSubmission, LasakSimulationAttempt,
    )
    from lasak_models import (
        TOPIC_STEPS, LasakModule, LasakSkill, LasakTopicProgress,
        LasakTopicSkill,
    )
    from lasak_service import compute_skill_scores
    from models import Student, db

    student_id, _token = make_student(app)
    with app.app_context():
        student = Student.query.get(student_id)
        # No evidence anywhere -> all zero.
        scores = compute_skill_scores(student)
        assert all(s['score'] == 0 and s['evidenceCount'] == 0
                   and not s['weak'] for s in scores)

        module6 = LasakModule.query.filter_by(number=6).first()
        activity = LasakActivity.query.filter_by(
            module_id=module6.id, kind='practice').first()
        assert activity.questions[0].skill_code == 'google_ads'
        db.session.add(LasakActivityAttempt(
            student_id=student_id, activity_id=activity.id,
            answers={}, score_percent=80, passed=True))
        # A worse retry must not drag the best-per-activity score.
        db.session.add(LasakActivityAttempt(
            student_id=student_id, activity_id=activity.id,
            answers={}, score_percent=30, passed=False))
        db.session.add(LasakSimulationAttempt(
            student_id=student_id, simulation='google_ads',
            status='submitted', score=60.0))
        assignment = LasakAssignment.query.filter_by(
            module_id=module6.id).first()
        db.session.add(LasakAssignmentSubmission(
            assignment_id=assignment.id, student_id=student_id,
            text='plan', status='approved', marks=100))
        topic = module6.topics[0]
        db.session.add(LasakTopicProgress(
            student_id=student_id, topic_id=topic.id,
            state='completed', steps_completed=list(TOPIC_STEPS)))
        db.session.commit()

        skill = LasakSkill.query.filter_by(code='google_ads').first()
        tagged = LasakTopicSkill.query.filter_by(
            skill_id=skill.id).count()
        completion = round(100 / tagged, 1)
        expected = round(
            (80 * 0.45 + 60 * 0.20 + 100 * 0.20
             + completion * 0.15) / 1.0)

        scores = {s['key']: s
                  for s in compute_skill_scores(student)}
        ads = scores['google_ads']
        assert ads['score'] == expected
        assert ads['evidenceCount'] == 4
        assert set(ads['components']) == {
            'activities', 'simulation', 'assignments', 'completion'}
        assert ads['components']['activities']['score'] == 80
        assert ads['weak'] is False
        assert scores['seo']['score'] == 0

    # Weak flag: evidence exists but score < 60.
    weak_id, _t = make_student(app)
    with app.app_context():
        activity = LasakActivity.query.filter_by(
            kind='practice').first()
        code = activity.questions[0].skill_code
        db.session.add(LasakActivityAttempt(
            student_id=weak_id, activity_id=activity.id, answers={},
            score_percent=20, passed=False))
        db.session.commit()
        scores = {s['key']: s for s in compute_skill_scores(
            Student.query.get(weak_id))}
        assert scores[code]['score'] == 20
        assert scores[code]['weak'] is True


# --------------------------------------------------------- staff file dl
def test_staff_submission_file_download(app, client, seeded,
                                        inc4_seeded, tmp_path):
    admin_headers = auth_header(seeded['admin_token'])
    student_id, student_token = make_student(app)
    staff_id, staff_token = make_staff(app)
    _other_staff_id, other_staff_token = make_staff(app)
    client.post('/api/lasak/admin/staff-assignments', json={
        'staff_id': staff_id, 'student_id': student_id},
        headers=admin_headers)

    folder = tmp_path / str(student_id)
    folder.mkdir(parents=True)
    (folder / 'stored123.txt').write_text('assignment file body')
    from lasak_activity_models import (
        LasakAssignment, LasakAssignmentSubmission,
    )
    from models import db
    with app.app_context():
        assignment = LasakAssignment.query.order_by(
            LasakAssignment.id).first()
        good = LasakAssignmentSubmission(
            assignment_id=assignment.id, student_id=student_id,
            status='submitted',
            file_path=f'lasak/{student_id}/stored123.txt',
            file_name='My Work.txt', file_size=20)
        traversal = LasakAssignmentSubmission(
            assignment_id=assignment.id, student_id=student_id,
            status='submitted', file_path='../../etc/passwd',
            file_name='passwd')
        missing = LasakAssignmentSubmission(
            assignment_id=assignment.id, student_id=student_id,
            status='submitted',
            file_path=f'lasak/{student_id}/gone.txt',
            file_name='gone.txt')
        no_file = LasakAssignmentSubmission(
            assignment_id=assignment.id, student_id=student_id,
            status='submitted', text='text only')
        db.session.add_all([good, traversal, missing, no_file])
        db.session.commit()
        ids = (good.id, traversal.id, missing.id, no_file.id)

    previous = app.config.get('LASAK_UPLOAD_DIR')
    app.config['LASAK_UPLOAD_DIR'] = str(tmp_path)
    try:
        resp = client.get(
            f'/api/lasak/staff/submissions/{ids[0]}/file',
            headers=auth_header(staff_token))
        assert resp.status_code == 200
        assert resp.data == b'assignment file body'
        assert 'My Work.txt' in resp.headers.get(
            'Content-Disposition', '')
        assert resp.mimetype == 'text/plain'
        # Admin alias works for platform admin.
        resp = client.get(
            f'/api/lasak/admin/submissions/{ids[0]}/file',
            headers=admin_headers)
        assert resp.status_code == 200
        # Unassigned staff and students are refused.
        assert client.get(
            f'/api/lasak/staff/submissions/{ids[0]}/file',
            headers=auth_header(other_staff_token)
        ).status_code == 403
        assert client.get(
            f'/api/lasak/staff/submissions/{ids[0]}/file',
            headers=auth_header(student_token)).status_code == 403
        assert client.get(
            f'/api/lasak/staff/submissions/{ids[0]}/file'
        ).status_code == 401
        # Traversal / missing / no-file are 404, never served.
        for bad_id in ids[1:]:
            assert client.get(
                f'/api/lasak/staff/submissions/{bad_id}/file',
                headers=auth_header(staff_token)).status_code == 404
    finally:
        if previous is None:
            app.config.pop('LASAK_UPLOAD_DIR', None)
        else:
            app.config['LASAK_UPLOAD_DIR'] = previous
