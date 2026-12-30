"""Increment 6 hardening: identity, ownership, execution gate, JWT
revocation, Redis rate limiting, storage, headers/health/logging."""
import io
import json
import logging
import os

import jwt as pyjwt
import pytest

from conftest import auth_header


@pytest.fixture(autouse=True)
def _reset_limits(app):
    from ratelimit import reset_rate_limits, set_redis_client
    reset_rate_limits()
    yield
    reset_rate_limits()
    set_redis_client(None)
    app.config.pop('RATE_LIMIT_REDIS_CLIENT', None)
    app.config['AUTH_RATE_LIMIT_ENABLED'] = False
    app.config['AI_RATE_LIMIT_ENABLED'] = True
    app.config['AI_RATE_LIMIT_PER_MINUTE'] = 60
    app.config['CODE_EXECUTION_ENABLED'] = True


def _token(app, user_id, role='student'):
    from routes.auth import generate_token
    with app.app_context():
        return generate_token(user_id, role)


# --- 1. No body/query student_id fallback --------------------------------

def test_body_query_student_id_fallback_rejected(client, seeded):
    alice = seeded['alice_id']
    assert client.post('/api/quiz/1/begin',
                       json={'student_id': alice}).status_code == 401
    assert client.get(f'/api/studyverse/plans?student_id={alice}'
                      ).status_code == 401
    assert client.get(f'/api/codearena/stats?student_id={alice}'
                      ).status_code == 401
    assert client.get(f'/api/communication-coach/history?student_id={alice}'
                      ).status_code == 401
    assert client.get(f'/api/student/chats?student_id={alice}'
                      ).status_code == 401
    assert client.post('/api/student/chats',
                       json={'student_id': alice}).status_code == 401
    assert client.get('/api/student/video-history',
                      json={'student_id': alice}).status_code == 401
    assert client.get(f'/api/student/tutor-images?student_id={alice}'
                      ).status_code == 401
    assert client.get(f'/api/student/tutor-projects?student_id={alice}'
                      ).status_code == 401
    assert client.get(f'/api/student/tutor-library?student_id={alice}'
                      ).status_code == 401


def test_wrong_role_is_403_not_fallback(client, seeded):
    headers = auth_header(seeded['faculty_token'])
    assert client.post('/api/quiz/1/begin', json={},
                       headers=headers).status_code == 403
    assert client.get('/api/student/chats',
                      headers=headers).status_code == 403
    assert client.get('/api/codearena/stats',
                      headers=headers).status_code == 403


def test_student_token_ignores_other_student_id(client, seeded, app):
    headers = auth_header(seeded['alice_token'])
    resp = client.post('/api/student/chats', headers=headers, json={
        'student_id': seeded['bob_id'], 'title': 'alice chat inc6'})
    assert resp.status_code == 201
    with app.app_context():
        from models import ChatSession
        row = ChatSession.query.get(resp.get_json()['id'])
        assert row.student_id == seeded['alice_id']


def test_admin_must_name_student_explicitly(client, seeded):
    headers = auth_header(seeded['admin_token'])
    assert client.get('/api/student/chats',
                      headers=headers).status_code == 403
    resp = client.get(
        f"/api/student/chats?student_id={seeded['alice_id']}",
        headers=headers)
    assert resp.status_code == 200


# --- 1b. Chat / notification / project / library ownership ----------------

def _make_session(app, student_id, title='inc6 session'):
    with app.app_context():
        from models import ChatMessage, ChatSession, db
        session = ChatSession(student_id=student_id, title=title)
        db.session.add(session)
        db.session.flush()
        msg = ChatMessage(session_id=session.id, role='user',
                          content='hello')
        db.session.add(msg)
        db.session.commit()
        return session.id, msg.id


def test_chat_session_ownership(client, seeded, app):
    session_id, msg_id = _make_session(app, seeded['alice_id'])
    bob = auth_header(seeded['bob_token'])
    alice = auth_header(seeded['alice_token'])
    assert client.get(f'/api/student/chats/{session_id}',
                      headers=bob).status_code == 404
    assert client.put(f'/api/student/chats/{session_id}', headers=bob,
                      json={'title': 'hijack'}).status_code == 404
    assert client.post(f'/api/student/chats/{session_id}/messages',
                       headers=bob,
                       json={'message': 'hi'}).status_code == 404
    assert client.delete(
        f'/api/student/chats/{session_id}/messages/{msg_id}',
        headers=bob).status_code == 404
    assert client.delete(f'/api/student/chats/{session_id}',
                         headers=bob).status_code == 404
    assert client.get(f'/api/student/chats/{session_id}',
                      headers=alice).status_code == 200
    assert client.get(f'/api/student/chats/{session_id}').status_code == 401


def test_notification_mark_read_ownership(client, seeded, app):
    with app.app_context():
        from models import Notification, db
        note = Notification(student_id=seeded['alice_id'], title='t',
                            message='m', is_read=False)
        db.session.add(note)
        db.session.commit()
        note_id = note.id
    bob = auth_header(seeded['bob_token'])
    alice = auth_header(seeded['alice_token'])
    assert client.put(f'/api/student/notifications/mark-read/{note_id}',
                      headers=bob).status_code == 404
    assert client.put(f'/api/student/notifications/mark-read/{note_id}'
                      ).status_code == 401
    with app.app_context():
        from models import Notification
        assert Notification.query.get(note_id).is_read is False
    assert client.put(f'/api/student/notifications/mark-read/{note_id}',
                      headers=alice).status_code == 200


def test_project_and_library_ownership(client, seeded, app):
    alice = auth_header(seeded['alice_token'])
    bob = auth_header(seeded['bob_token'])
    resp = client.post('/api/student/tutor-projects', headers=alice,
                       json={'name': 'alice project inc6'})
    assert resp.status_code == 201
    project_id = resp.get_json()['id']
    assert client.delete(f'/api/student/tutor-projects/{project_id}',
                         headers=bob).status_code == 404
    # Filing a chat under someone else's project is rejected.
    assert client.post('/api/student/chats', headers=bob, json={
        'title': 'x', 'project_id': project_id}).status_code == 404


def test_tutor_image_auth_ownership_and_traversal(client, seeded, app):
    with app.app_context():
        from models import GeneratedImage, db
        filename = f"img_{seeded['alice_id']}_inc6test.jpg"
        if not GeneratedImage.query.filter_by(filename=filename).first():
            db.session.add(GeneratedImage(
                student_id=seeded['alice_id'], prompt='p',
                filename=filename))
            db.session.commit()
        images_dir = os.path.join(app.instance_path, 'generated_images')
        os.makedirs(images_dir, exist_ok=True)
        with open(os.path.join(images_dir, filename), 'wb') as fh:
            fh.write(b'\xff\xd8\xff fake jpeg')
        upload_name = f"up_{seeded['alice_id']}_abcdef.jpg"
        with open(os.path.join(images_dir, upload_name), 'wb') as fh:
            fh.write(b'\xff\xd8\xff upload')
    url = f'/api/student/tutor-images/{filename}'
    assert client.get(url).status_code == 401
    assert client.get(url, headers=auth_header(
        seeded['bob_token'])).status_code == 404
    resp = client.get(url, headers=auth_header(seeded['alice_token']))
    assert resp.status_code == 200
    assert resp.headers['X-Content-Type-Options'] == 'nosniff'
    assert resp.mimetype == 'image/jpeg'
    # Upload-pattern image: owner only.
    up_url = f'/api/student/tutor-images/{upload_name}'
    assert client.get(up_url, headers=auth_header(
        seeded['alice_token'])).status_code == 200
    assert client.get(up_url, headers=auth_header(
        seeded['bob_token'])).status_code == 404
    # Traversal / disallowed extension / unknown owner.
    alice = auth_header(seeded['alice_token'])
    assert client.get('/api/student/tutor-images/..%2f..%2fconfig.py',
                      headers=alice).status_code == 404
    assert client.get('/api/student/tutor-images/evil.txt',
                      headers=alice).status_code == 404
    assert client.get('/api/student/tutor-images/img_999999_x.jpg',
                      headers=alice).status_code == 404


def test_ai_endpoints_require_auth(client, seeded):
    assert client.post('/api/student/tutor/generate-image',
                       json={'prompt': 'cat'}).status_code == 401
    assert client.post('/api/student/tutor-transcribe',
                       data={}).status_code == 401
    assert client.post('/api/student/tutor-extract',
                       data={}).status_code == 401
    assert client.post('/api/student/youtube-search',
                       json={'query': 'python'}).status_code == 401
    assert client.get('/api/student/youtube-defaults').status_code == 401
    assert client.post('/api/studyverse/notes',
                       json={'topic': 'x'}).status_code == 401
    assert client.post('/api/communication-coach/personality-chat',
                       json={'message': 'hi'}).status_code == 401


def test_ai_rate_limit_returns_429(client, seeded, app):
    from ratelimit import reset_rate_limits
    reset_rate_limits()
    app.config['AI_RATE_LIMIT_ENABLED'] = True
    app.config['AI_RATE_LIMIT_PER_MINUTE'] = 2
    headers = auth_header(seeded['alice_token'])
    statuses = [client.post('/api/student/youtube-search', headers=headers,
                            json={'query': 'python'}).status_code
                for _ in range(3)]
    assert statuses[2] == 429


def test_forgot_password_rate_limited(client, app):
    from ratelimit import reset_rate_limits
    reset_rate_limits()
    app.config['AUTH_RATE_LIMIT_ENABLED'] = True
    app.config['AUTH_RATE_LIMIT_PER_MINUTE'] = 2
    statuses = [client.post('/api/auth/forgot-password', json={
        'email': 'nobody@example.test'}).status_code for _ in range(3)]
    assert statuses[:2] == [200, 200]
    assert statuses[2] == 429


# --- 2. Code execution gate ------------------------------------------------

def test_code_execution_disabled_returns_403(client, seeded, app):
    app.config['CODE_EXECUTION_ENABLED'] = False
    headers = auth_header(seeded['alice_token'])
    resp = client.post('/api/codearena/run', headers=headers, json={
        'language': 'python', 'code': 'print(1)'})
    assert resp.status_code == 403
    resp = client.post('/api/codearena/submit', headers=headers, json={
        'language': 'python', 'code': 'print(1)',
        'problem_slug': 'no-such-problem-inc6'})
    assert resp.status_code == 403
    with app.app_context():
        from routes.codearena import execute_code
        with pytest.raises(PermissionError):
            execute_code('python', 'print(1)', '')


def test_code_execution_enabled_uses_executor(client, seeded, app,
                                              monkeypatch):
    app.config['CODE_EXECUTION_ENABLED'] = True
    import routes.codearena as codearena
    monkeypatch.setattr(codearena, 'execute_code', lambda *a: {
        'status': 'success', 'stdout': '1\n', 'stderr': '',
        'compile_output': '', 'exit_code': 0, 'time': 0, 'memory': None})
    resp = client.post('/api/codearena/run',
                       headers=auth_header(seeded['alice_token']),
                       json={'language': 'python', 'code': 'print(1)'})
    assert resp.status_code == 200
    assert resp.get_json()['stdout'] == '1\n'


def test_code_execution_production_default_off(app, monkeypatch):
    import routes.codearena as codearena
    monkeypatch.setenv('FLASK_ENV', 'production')
    monkeypatch.delenv('CODE_EXECUTION_ENABLED', raising=False)
    with app.app_context():
        app.config['CODE_EXECUTION_ENABLED'] = None
        try:
            assert codearena.code_execution_enabled() is False
        finally:
            app.config['CODE_EXECUTION_ENABLED'] = True


# --- 3. JWT jti + logout revocation ----------------------------------------

def test_new_tokens_have_jti_and_logout_revokes(client, seeded, app):
    token = _token(app, seeded['alice_id'])
    payload = pyjwt.decode(token, options={'verify_signature': False})
    assert payload.get('jti')
    headers = auth_header(token)
    assert client.get('/api/student/chats', headers=headers).status_code == 200
    resp = client.post('/api/auth/logout', headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['revoked'] is True
    # Revoked token no longer authenticates anywhere authz is used.
    assert client.get('/api/student/chats', headers=headers).status_code == 401
    assert client.get('/api/admin/students', headers=headers).status_code == 401
    # A fresh token for the same user still works.
    fresh = _token(app, seeded['alice_id'])
    assert client.get('/api/student/chats',
                      headers=auth_header(fresh)).status_code == 200


def test_legacy_token_without_jti_still_works_but_cannot_revoke(
        client, seeded, app):
    from datetime import datetime, timedelta
    legacy = pyjwt.encode(
        {'user_id': seeded['alice_id'], 'role': 'student',
         'exp': datetime.utcnow() + timedelta(hours=1)},
        app.config['JWT_SECRET_KEY'], algorithm='HS256')
    headers = auth_header(legacy)
    assert client.get('/api/student/chats', headers=headers).status_code == 200
    resp = client.post('/api/auth/logout', headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['revoked'] is False


def test_logout_requires_auth(client):
    assert client.post('/api/auth/logout').status_code == 401


def test_migration_0006_shape():
    path = os.path.join(os.path.dirname(__file__), '..', 'migrations',
                        'versions', '0006_hardening.py')
    text = open(path).read()
    assert "revision = '0006_hardening'" in text
    assert "down_revision = '0005_lasak_increment5'" in text
    assert 'revoked_tokens' in text


# --- 4. Redis rate limiter (fake client) -----------------------------------

class FakeRedis:
    """Minimal redis-py stand-in for the sorted-set limiter."""

    def __init__(self):
        self.sets = {}
        self.expiries = {}

    def ping(self):
        return True

    def zremrangebyscore(self, key, lo, hi):
        members = self.sets.get(key, {})
        self.sets[key] = {m: s for m, s in members.items()
                          if not (lo <= s <= hi)}

    def zcard(self, key):
        return len(self.sets.get(key, {}))

    def zadd(self, key, mapping):
        self.sets.setdefault(key, {}).update(mapping)

    def expire(self, key, seconds):
        self.expiries[key] = seconds

    def zrange(self, key, start, stop, withscores=False):
        items = sorted(self.sets.get(key, {}).items(),
                       key=lambda kv: kv[1])
        sliced = items[start:stop + 1 if stop >= 0 else None]
        return sliced if withscores else [m for m, _ in sliced]


def test_redis_limiter_with_fake_client(app):
    from ratelimit import allow, redis_health, set_redis_client
    fake = FakeRedis()
    set_redis_client(fake)
    with app.app_context():
        assert redis_health()['status'] == 'ok'
        key = ('ai', 'test.endpoint', 'user:student:1')
        assert allow(key, 2, now=1000.0)[0] is True
        assert allow(key, 2, now=1001.0)[0] is True
        allowed, retry = allow(key, 2, now=1002.0)
        assert allowed is False and retry > 0
        # Window slides: old hits expire.
        assert allow(key, 2, now=1065.0)[0] is True
    assert any(k.startswith('ratelimit:') for k in fake.sets)


def test_redis_limiter_via_endpoint(client, seeded, app):
    fake = FakeRedis()
    app.config['RATE_LIMIT_REDIS_CLIENT'] = fake
    app.config['AI_RATE_LIMIT_ENABLED'] = True
    app.config['AI_RATE_LIMIT_PER_MINUTE'] = 1
    headers = auth_header(seeded['alice_token'])
    first = client.post('/api/student/youtube-search', headers=headers,
                        json={'query': 'python'})
    second = client.post('/api/student/youtube-search', headers=headers,
                         json={'query': 'python'})
    assert first.status_code == 200
    assert second.status_code == 429
    assert fake.sets  # hits recorded in Redis, not memory


# --- 5. Storage -------------------------------------------------------------

def test_local_storage_roundtrip_and_safe_keys(tmp_path):
    from storage import LocalStorage, safe_key
    store = LocalStorage(str(tmp_path))
    store.put('a/b.txt', b'hello', content_type='text/plain')
    assert store.get('a/b.txt') == b'hello'
    assert store.exists('a/b.txt')
    assert store.delete('a/b.txt') is True
    assert not store.exists('a/b.txt')
    for bad in ('../escape.txt', '/abs.txt', 'a\\b.txt', 'a//b.txt',
                'a/./b.txt', '', 'a b.txt'):
        with pytest.raises(ValueError):
            safe_key(bad)
        with pytest.raises(ValueError):
            store.put(bad, b'x')


class FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, Bucket, Key, Body, ContentType=None):
        self.objects[(Bucket, Key)] = Body

    def get_object(self, Bucket, Key):
        return {'Body': io.BytesIO(self.objects[(Bucket, Key)])}

    def head_object(self, Bucket, Key):
        if (Bucket, Key) not in self.objects:
            raise KeyError(Key)

    def head_bucket(self, Bucket):
        return {}

    def delete_object(self, Bucket, Key):
        self.objects.pop((Bucket, Key), None)


def test_s3_storage_with_mock_client():
    from storage import S3Storage, get_storage
    fake = FakeS3()
    store = S3Storage('bucket-x', client=fake, prefix='tutor-images')
    key = store.put('img_1_abc.jpg', b'jpeg', content_type='image/jpeg')
    assert key == 'tutor-images/img_1_abc.jpg'
    assert store.get('img_1_abc.jpg') == b'jpeg'
    assert store.exists('img_1_abc.jpg')
    assert store.health()['status'] == 'ok'
    assert store.delete('img_1_abc.jpg') is True
    built = get_storage({'STORAGE_BACKEND': 's3', 'S3_BUCKET': 'b2'},
                        client=fake)
    assert built.backend == 's3' and built.bucket == 'b2'
    local = get_storage({'STORAGE_BACKEND': 'local'}, local_base='/tmp')
    assert local.backend == 'local'


# --- 6. Headers, health/ready, logging -------------------------------------

def test_security_headers_and_request_id(client):
    resp = client.get('/api/health',
                      headers={'X-Request-ID': 'test-req-123'})
    assert resp.status_code == 200
    assert resp.headers['X-Request-ID'] == 'test-req-123'
    assert resp.headers['X-Content-Type-Options'] == 'nosniff'
    assert resp.headers['X-Frame-Options'] == 'DENY'
    assert 'default-src' in resp.headers['Content-Security-Policy']
    assert resp.headers['Referrer-Policy']
    # Invalid request ids are replaced, not reflected.
    resp = client.get('/api/health',
                      headers={'X-Request-ID': 'bad id with spaces!'})
    assert resp.headers['X-Request-ID'] != 'bad id with spaces!'


def test_ready_reports_components_without_secrets(client, app):
    resp = client.get('/api/ready')
    assert resp.status_code == 200
    body = resp.get_json()
    assert body['status'] in ('ready', 'degraded')
    components = body['components']
    assert components['database'] == 'ok'
    assert components['migration'] in ('ok', 'not_applied', 'outdated')
    assert components['storage']['status'] == 'ok'
    assert components['redis']['status'] in (
        'ok', 'degraded', 'not_configured')
    assert app.config['JWT_SECRET_KEY'] not in resp.get_data(as_text=True)


def test_json_logging_formatter():
    from logging_config import JsonFormatter
    record = logging.LogRecord(
        'test', logging.INFO, __file__, 1, 'request', (), None)
    record.request_id = 'abc'
    record.method = 'GET'
    record.path = '/api/health'
    record.status = 200
    record.duration_ms = 1.5
    payload = json.loads(JsonFormatter().format(record))
    assert payload['request_id'] == 'abc'
    assert payload['status'] == 200
    assert 'authorization' not in json.dumps(payload).lower()


def test_codearena_catalog_optional_identity(client, seeded):
    # Public catalog; a client-supplied student_id must not mark
    # another student's solved problems.
    resp = client.get(f"/api/codearena/problems?student_id={seeded['alice_id']}")
    assert resp.status_code == 200
    assert all(not p.get('solved') for p in resp.get_json()['problems'])
