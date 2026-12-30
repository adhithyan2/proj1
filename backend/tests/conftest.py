"""Pytest fixtures for the backend security baseline.

Environment is pinned BEFORE any backend module is imported:
- test-only secrets (config must never fall back to known constants,
  and token signing/verification must agree across modules);
- a dummy GROQ_API_KEY, because routes/student.py -> chat_tutor.py
  raises at import time when it is missing (no network call is made);
- FLASK_ENV=testing so production fail-fast does not trigger.

The app is built once per session against a temp SQLite file via
create_app(config_overrides=...); the real dev database is untouched.
Auth rate limiting is disabled by default here and enabled explicitly
in the rate-limit test.
"""
import os
import sys

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

os.environ.setdefault('FLASK_ENV', 'testing')
os.environ['SECRET_KEY'] = 'test-only-secret-key-not-for-production'
os.environ['JWT_SECRET_KEY'] = 'test-only-jwt-secret-not-for-production'
os.environ.setdefault('GROQ_API_KEY', 'test-dummy-groq-key-no-network')

import pytest  # noqa: E402


@pytest.fixture(scope='session')
def app(tmp_path_factory):
    from app import create_app

    db_path = tmp_path_factory.mktemp('db') / 'test.db'
    flask_app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'AUTH_RATE_LIMIT_ENABLED': False,
    })
    yield flask_app


@pytest.fixture(scope='session')
def seeded(app):
    """Two students + one platform admin; returns ids and JWTs."""
    from models import Admin, Student, db
    from routes.auth import generate_token

    with app.app_context():
        alice = Student(name='Alice Example', email='alice@example.test')
        alice.set_password('alice-test-password')
        bob = Student(name='Bob Example', email='bob@example.test')
        bob.set_password('bob-test-password')
        admin = Admin(username='rootadmin', email='admin@example.test',
                      role='superadmin')
        admin.set_password('admin-test-password')
        db.session.add_all([alice, bob, admin])
        db.session.commit()
        return {
            'alice_id': alice.id,
            'bob_id': bob.id,
            'admin_id': admin.id,
            'alice_token': generate_token(alice.id, 'student'),
            'bob_token': generate_token(bob.id, 'student'),
            'admin_token': generate_token(admin.id, 'admin'),
            'faculty_token': generate_token(admin.id, 'faculty'),
        }


@pytest.fixture()
def client(app, seeded):
    return app.test_client()


def auth_header(token):
    return {'Authorization': f'Bearer {token}'}
