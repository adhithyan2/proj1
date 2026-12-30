"""Application configuration.

Secrets come from the environment only. There are deliberately NO
hardcoded fallback secret values in source: anyone with repo access
could otherwise forge JWTs against a deployment that forgot to set
its env vars.

- Production (``FLASK_ENV=production`` or ``APP_ENV=production``):
  startup fails fast if ``SECRET_KEY`` / ``JWT_SECRET_KEY`` are unset.
- Development/testing: an ephemeral random secret is generated per
  process and a warning is printed. Tokens/sessions therefore do not
  survive a restart in dev unless real env vars are set -- that is
  intentional, and still safer than a known constant.
"""
import os
import secrets
import sys
import warnings

from dotenv import load_dotenv

# Load backend/.env by absolute path so configuration (incl. DATABASE_URL)
# is identical no matter which directory the server is launched from.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))

_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
# Absolute SQLite path anchored to backend/instance, so the SAME database
# file is used no matter which directory the server is launched from.
# (A relative URI resolves against Flask's instance folder, which for a
# __main__ launch follows the caller's cwd - silently switching databases.)
_DEFAULT_DB = 'sqlite:///' + os.path.join(
    _BACKEND_DIR, 'instance', 'cognitive_analyzer.db').replace(os.sep, '/')

_PRODUCTION_VALUES = {'production', 'prod'}

# Local dev origins (Vite dev server + common alternates). Only used as
# the CORS default outside production; production must set CORS_ORIGINS
# explicitly (empty default = same-origin only, no CORS headers).
_DEV_CORS_ORIGINS = [
    'http://localhost:5173',
    'http://127.0.0.1:5173',
    'http://localhost:3000',
    'http://127.0.0.1:3000',
]


def is_production(environ=None):
    """True when FLASK_ENV or APP_ENV marks this as production."""
    env = os.environ if environ is None else environ
    for name in ('FLASK_ENV', 'APP_ENV'):
        if (env.get(name) or '').strip().lower() in _PRODUCTION_VALUES:
            return True
    return False


def resolve_secret(name, environ=None):
    """Return secret ``name`` from the environment.

    Raises RuntimeError in production when unset/empty. Outside
    production, generates an ephemeral per-process random value and
    warns -- never a known constant.
    """
    env = os.environ if environ is None else environ
    value = (env.get(name) or '').strip()
    if value:
        return value
    if is_production(env):
        raise RuntimeError(
            f'{name} must be set in production '
            '(FLASK_ENV=production / APP_ENV=production). '
            'Refusing to start with a missing or fallback secret.'
        )
    warnings.warn(
        f'{name} is not set; using an ephemeral random secret for this '
        'process only. Set it in backend/.env for stable dev sessions. '
        'Never rely on this outside local development.',
        RuntimeWarning,
        stacklevel=2,
    )
    print(f'[config] WARNING: {name} not set; using ephemeral dev secret.',
          file=sys.stderr)
    return secrets.token_urlsafe(48)


def _database_url(environ=None):
    env = os.environ if environ is None else environ
    url = env.get('DATABASE_URL') or _DEFAULT_DB
    if url.startswith('postgres://'):
        url = 'postgresql+psycopg2://' + url[len('postgres://'):]
    elif url.startswith('postgresql://'):
        url = 'postgresql+psycopg2://' + url[len('postgresql://'):]
    return url


def _cors_origins(environ=None):
    env = os.environ if environ is None else environ
    raw = (env.get('CORS_ORIGINS') or '').strip()
    if raw:
        return [origin.strip() for origin in raw.split(',') if origin.strip()]
    if is_production(env):
        return []
    return list(_DEV_CORS_ORIGINS)


def _env_bool(name, default, environ=None):
    env = os.environ if environ is None else environ
    raw = env.get(name)
    if raw is None or str(raw).strip() == '':
        return default
    return str(raw).strip().lower() in ('1', 'true', 'yes', 'on')


def _env_int(name, default, environ=None):
    env = os.environ if environ is None else environ
    try:
        return int(env.get(name) or default)
    except (TypeError, ValueError):
        return default


class Config:
    # Attribute names preserved from the original config: other modules
    # read Config.SECRET_KEY / Config.JWT_SECRET_KEY /
    # Config.JWT_ACCESS_TOKEN_EXPIRES / Config.SQLALCHEMY_DATABASE_URI.
    SECRET_KEY = resolve_secret('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = resolve_secret('JWT_SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES = _env_int('JWT_ACCESS_TOKEN_EXPIRES', 86400)

    APP_ENV = (os.getenv('APP_ENV') or os.getenv('FLASK_ENV')
               or 'development')
    # Allowlist for Flask-CORS (see app.create_app). Comma-separated
    # origins via CORS_ORIGINS; localhost defaults in dev only.
    CORS_ORIGINS = _cors_origins()

    # Rate limiting (see ratelimit.py): Redis when REDIS_URL is set
    # (shared across instances), in-memory fallback otherwise.
    AUTH_RATE_LIMIT_ENABLED = _env_bool('AUTH_RATE_LIMIT_ENABLED', True)
    AUTH_RATE_LIMIT_PER_MINUTE = _env_int('AUTH_RATE_LIMIT_PER_MINUTE', 10)
    AI_RATE_LIMIT_ENABLED = _env_bool('AI_RATE_LIMIT_ENABLED', True)
    AI_RATE_LIMIT_PER_MINUTE = _env_int('AI_RATE_LIMIT_PER_MINUTE', 60)
    REDIS_URL = os.getenv('REDIS_URL') or None

    # Code execution (CodeArena run/submit). Disabled by default in
    # production: set CODE_EXECUTION_ENABLED=true only when a real
    # sandboxed executor (Judge0/Piston) is configured. The local
    # subprocess executor (LOCAL_EXECUTOR=1) is dev-only and is
    # ignored in production regardless.
    CODE_EXECUTION_ENABLED = _env_bool(
        'CODE_EXECUTION_ENABLED', not is_production())

    # Object storage (see storage.py): local by default, S3-compatible
    # when STORAGE_BACKEND=s3 / S3_BUCKET set (boto3 optional).
    STORAGE_BACKEND = (os.getenv('STORAGE_BACKEND') or 'local').lower()
    LOCAL_STORAGE_DIR = os.getenv('LOCAL_STORAGE_DIR') or None
    S3_BUCKET = os.getenv('S3_BUCKET') or None
    S3_ENDPOINT_URL = os.getenv('S3_ENDPOINT_URL') or None
    S3_REGION = os.getenv('S3_REGION') or os.getenv('AWS_REGION') or None

    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    # Cap request bodies (largest legit payload: 25 MB tutor audio).
    MAX_CONTENT_LENGTH = _env_int('MAX_CONTENT_LENGTH', 32 * 1024 * 1024)

    # Dev/test convenience only: create tables at startup. Production
    # must run Alembic migrations explicitly (DB_AUTO_CREATE=false).
    DB_AUTO_CREATE = _env_bool('DB_AUTO_CREATE', not is_production())

    # Pilot analytics + optional Sentry error tracking (Increment 8,
    # see lasak_analytics.py). Sentry is OFF unless SENTRY_DSN is set
    # and sentry_sdk is installed in the deployment image (not a hard
    # dependency). DSN is read from env only, never hardcoded.
    SENTRY_DSN = os.getenv('SENTRY_DSN') or None
    SENTRY_ENVIRONMENT = (os.getenv('SENTRY_ENVIRONMENT')
                          or os.getenv('APP_ENV')
                          or os.getenv('FLASK_ENV') or 'development')
    SENTRY_RELEASE = os.getenv('SENTRY_RELEASE') or os.getenv('GIT_SHA') \
        or None
    ANALYTICS_RATE_LIMIT_PER_MINUTE = _env_int(
        'ANALYTICS_RATE_LIMIT_PER_MINUTE', 60)
