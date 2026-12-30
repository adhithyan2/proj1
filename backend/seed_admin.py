"""Explicitly create/update the platform admin account.

There is no default admin anymore (the old startup code created one
with a hardcoded weak password). Run this deliberately, with
credentials supplied via the environment -- never hardcoded, never
printed:

    cd backend
    ADMIN_EMAIL=you@example.com ADMIN_PASSWORD='a-long-passphrase' \
        python seed_admin.py

Also runnable from the repo root as ``python -m backend.seed_admin``.
Optional: ``ADMIN_USERNAME`` (defaults to the email local-part).

Idempotent: if an admin with ADMIN_EMAIL exists, its password (and
role) are updated; otherwise a new superadmin is created. Refuses to
run (exit code 2) when ADMIN_EMAIL / ADMIN_PASSWORD are unset or the
password is shorter than 12 characters.

This builds a minimal Flask app (config + DB only) instead of
importing the full application, so seeding does not require AI/ML
dependencies or API keys to be configured.
"""
import os
import sys

# Flat imports (config/models) match the rest of backend/; make them
# work whether launched as a script or as ``-m backend.seed_admin``.
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

MIN_ADMIN_PASSWORD_LENGTH = 12


def upsert_admin(email, password, username=None):
    """Create or update the admin for ``email``. Needs an app context.

    Returns (admin, created_bool). Raises ValueError on a username
    already taken by a different account.
    """
    from models import Admin, db

    email = (email or '').strip().lower()
    username = (username or '').strip() or email.split('@')[0]
    admin = Admin.query.filter_by(email=email).first()
    created = admin is None
    if created:
        clash = Admin.query.filter_by(username=username).first()
        if clash is not None:
            raise ValueError(
                f'username {username!r} is already used by another '
                'admin account; set ADMIN_USERNAME to something else.')
        admin = Admin(username=username, email=email)
        db.session.add(admin)
    admin.role = 'superadmin'
    admin.set_password(password)
    db.session.commit()
    return admin, created


def _build_minimal_app(database_uri=None):
    from flask import Flask

    from config import Config
    from models import bcrypt, db

    app = Flask(__name__,
                instance_path=os.path.join(_BACKEND_DIR, 'instance'))
    app.config.from_object(Config)
    if database_uri:
        app.config['SQLALCHEMY_DATABASE_URI'] = database_uri
    db.init_app(app)
    bcrypt.init_app(app)
    return app


def main(environ=None, database_uri=None):
    env = os.environ if environ is None else environ
    email = (env.get('ADMIN_EMAIL') or '').strip().lower()
    password = env.get('ADMIN_PASSWORD') or ''
    username = (env.get('ADMIN_USERNAME') or '').strip() or None

    if not email or not password:
        print('Refusing to seed admin: set ADMIN_EMAIL and '
              'ADMIN_PASSWORD in the environment (no defaults exist).',
              file=sys.stderr)
        return 2
    if '@' not in email:
        print(f'Refusing to seed admin: ADMIN_EMAIL {email!r} does not '
              'look like an email address.', file=sys.stderr)
        return 2
    if len(password) < MIN_ADMIN_PASSWORD_LENGTH:
        print(f'Refusing to seed admin: ADMIN_PASSWORD must be at '
              f'least {MIN_ADMIN_PASSWORD_LENGTH} characters.',
              file=sys.stderr)
        return 2

    from models import db

    app = _build_minimal_app(database_uri=database_uri)
    with app.app_context():
        db.create_all()
        try:
            admin, created = upsert_admin(email, password, username)
        except ValueError as exc:
            print(f'Refusing to seed admin: {exc}', file=sys.stderr)
            return 2
        # Capture display fields inside the context: after commit +
        # context exit the instance is expired/detached.
        summary = (admin.email, admin.username, admin.role)
    action = 'created' if created else 'updated'
    # Never print the password.
    print(f'Admin {action}: {summary[0]} (username={summary[1]}, '
          f'role={summary[2]})')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
