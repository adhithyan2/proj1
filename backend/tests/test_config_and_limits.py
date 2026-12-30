"""Config fail-fast, CORS allowlist, auth rate limiting, seed admin."""
import pytest


def test_production_missing_secret_raises():
    from config import resolve_secret

    with pytest.raises(RuntimeError):
        resolve_secret('SECRET_KEY', environ={'FLASK_ENV': 'production'})
    with pytest.raises(RuntimeError):
        resolve_secret('JWT_SECRET_KEY', environ={'APP_ENV': 'production'})
    with pytest.raises(RuntimeError):
        resolve_secret('SECRET_KEY',
                       environ={'FLASK_ENV': 'production', 'SECRET_KEY': '  '})


def test_production_uses_env_secret():
    from config import resolve_secret

    env = {'FLASK_ENV': 'production', 'SECRET_KEY': 'from-env'}
    assert resolve_secret('SECRET_KEY', environ=env) == 'from-env'


def test_dev_ephemeral_secret_is_random_and_not_known_fallback():
    from config import resolve_secret

    with pytest.warns(RuntimeWarning):
        first = resolve_secret('SECRET_KEY', environ={})
    with pytest.warns(RuntimeWarning):
        second = resolve_secret('JWT_SECRET_KEY', environ={})
    # Random per call, long, and not a human-chosen constant (the old
    # hardcoded fallbacks were short dictionary-style strings).
    assert len(first) >= 32
    assert len(second) >= 32
    assert first != second
    assert 'secret' not in first and '2024' not in first


def test_cors_allowlist(client):
    allowed = client.get('/api/health',
                         headers={'Origin': 'http://localhost:5173'})
    assert allowed.headers.get('Access-Control-Allow-Origin') == \
        'http://localhost:5173'

    denied = client.get('/api/health',
                        headers={'Origin': 'https://evil.example'})
    assert denied.headers.get('Access-Control-Allow-Origin') is None


def test_auth_rate_limit_returns_429(app, client):
    from ratelimit import reset_rate_limits

    reset_rate_limits()
    app.config['AUTH_RATE_LIMIT_ENABLED'] = True
    app.config['AUTH_RATE_LIMIT_PER_MINUTE'] = 3
    try:
        statuses = [
            client.post('/api/auth/login', json={
                'email': 'nobody@example.test', 'password': 'wrong-pass',
            }).status_code
            for _ in range(4)
        ]
    finally:
        app.config['AUTH_RATE_LIMIT_ENABLED'] = False
        app.config['AUTH_RATE_LIMIT_PER_MINUTE'] = 10
        reset_rate_limits()
    assert statuses[:3] == [401, 401, 401]
    assert statuses[3] == 429


def test_seed_admin_refuses_without_env():
    import seed_admin

    assert seed_admin.main(environ={}) == 2
    assert seed_admin.main(
        environ={'ADMIN_EMAIL': 'a@example.test'}) == 2
    assert seed_admin.main(environ={
        'ADMIN_EMAIL': 'a@example.test', 'ADMIN_PASSWORD': 'short',
    }) == 2


def test_seed_admin_main_end_to_end(tmp_path):
    import seed_admin

    uri = f"sqlite:///{tmp_path / 'seed.db'}"
    env = {'ADMIN_EMAIL': 'cli@example.test',
           'ADMIN_PASSWORD': 'a-long-enough-password'}
    assert seed_admin.main(environ=env, database_uri=uri) == 0
    # Idempotent: second run updates instead of duplicating/failing.
    assert seed_admin.main(environ=env, database_uri=uri) == 0


def test_seed_admin_upsert_is_idempotent(app):
    from models import Admin
    from seed_admin import upsert_admin

    with app.app_context():
        admin, created = upsert_admin(
            'seeded@example.test', 'a-long-enough-password')
        assert created is True
        again, created_again = upsert_admin(
            'seeded@example.test', 'a-different-long-password')
        assert created_again is False
        assert again.id == admin.id
        assert again.check_password('a-different-long-password')
        assert Admin.query.filter_by(
            email='seeded@example.test').count() == 1
