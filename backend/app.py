import re
import time
import uuid

from flask import Flask, g, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.utils import safe_join

from config import Config
from models import db, bcrypt, Admin, Student
import authz  # noqa: F401  (registers revoked_tokens denylist table)
import lasak_models  # noqa: F401  (registers lasak_* tables)
import lasak_activity_models  # noqa: F401  (Increment 3 tables)
import lasak_increment4_models  # noqa: F401  (Increment 4 tables)
import lasak_increment5_models  # noqa: F401  (Increment 5 tables)
import lasak_increment7_models  # noqa: F401  (Increment 7 tables)
import lasak_increment8_models  # noqa: F401  (Increment 8 tables)
import os
from dotenv import load_dotenv
from sqlalchemy import text
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'), override=True)

EXPECTED_MIGRATION_HEAD = '0010_unique_constraints'
_REQUEST_ID_RE = re.compile(r'^[A-Za-z0-9._-]{1,64}$')

_SECURITY_HEADERS = {
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'camera=(), geolocation=(), microphone=(self)',
    'Content-Security-Policy': (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' 'unsafe-inline' https:; "
        "img-src 'self' data: blob: https:; "
        "font-src 'self' data: https:; connect-src 'self' https:; "
        "media-src 'self' blob: https:; object-src 'none'; "
        "frame-src https://www.youtube-nocookie.com "
        "https://player.vimeo.com; "
        "base-uri 'self'; frame-ancestors 'none'; form-action 'self'"),
    'Cross-Origin-Opener-Policy': 'same-origin',
}


def _migration_status():
    """'ok' at expected Alembic head, else a degraded label.

    Dev/test DBs built with create_all have no alembic_version row:
    reported as 'not_applied' (degraded), not an error.
    """
    try:
        row = db.session.execute(
            text('SELECT version_num FROM alembic_version')).first()
    except Exception:
        db.session.rollback()
        return 'not_applied'
    if not row:
        return 'not_applied'
    # 'ok' at or beyond the expected head (later increments add
    # migrations, e.g. 0007_content_verification); bump
    # EXPECTED_MIGRATION_HEAD when a migration becomes required.
    def _num(rev):
        head = str(rev).split('_', 1)[0]
        return int(head) if head.isdigit() else -1
    return 'ok' if _num(row[0]) >= _num(EXPECTED_MIGRATION_HEAD) \
        else 'outdated'


def _install_request_hooks(app):
    """Request id, security headers, structured access log.

    Access logs contain method/path/status/duration/request_id only:
    no query string, headers, body or credentials.
    """
    @app.before_request
    def _begin_request():
        incoming = request.headers.get('X-Request-ID', '')
        g.request_id = incoming if _REQUEST_ID_RE.match(incoming) \
            else uuid.uuid4().hex
        g.request_started = time.monotonic()

    @app.after_request
    def _finish_request(response):
        request_id = getattr(g, 'request_id', None) or uuid.uuid4().hex
        response.headers['X-Request-ID'] = request_id
        for name, value in _SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        from config import is_production
        if is_production() or request.headers.get(
                'X-Forwarded-Proto', '').lower() == 'https':
            response.headers.setdefault(
                'Strict-Transport-Security',
                'max-age=31536000; includeSubDomains')
        started = getattr(g, 'request_started', None)
        duration_ms = round((time.monotonic() - started) * 1000, 1) \
            if started else None
        app.logger.info(
            'request', extra={
                'request_id': request_id, 'method': request.method,
                'path': request.path, 'status': response.status_code,
                'duration_ms': duration_ms})
        return response


def create_app(config_overrides=None):
    """App factory. ``config_overrides`` (dict) is applied after the
    env-based Config -- used by tests for a temp database/secrets."""
    _base = os.path.dirname(os.path.abspath(__file__))
    app = Flask(__name__,
                instance_path=os.path.join(_base, 'instance'),
                static_folder=os.path.join(_base, '..', 'frontend', 'build'),
                static_url_path='')
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    # CORS allowlist only (CORS_ORIGINS env; localhost defaults in dev,
    # none in production unless configured). Never wide open.
    CORS(app, origins=app.config.get('CORS_ORIGINS') or [])
    db.init_app(app)
    bcrypt.init_app(app)

    from logging_config import configure_logging
    configure_logging(app)
    from lasak_analytics import init_error_tracking
    init_error_tracking(app)  # no-op unless SENTRY_DSN + sentry_sdk
    _install_request_hooks(app)

    from routes.auth import auth_bp
    from routes.student import student_bp
    from routes.admin import admin_bp
    from routes.quiz import quiz_bp
    from routes.report import report_bp
    from routes.studyverse import studyverse_bp
    from routes.communication_coach import communication_coach_bp
    from routes.codearena import codearena_bp
    from routes.college import college_bp
    from routes.lasak import lasak_bp
    from routes.lasak_activities import lasak_activities_bp
    from routes.lasak_increment4 import lasak_increment4_bp
    from routes.lasak_increment5 import lasak_increment5_bp
    from routes.lasak_increment7 import lasak_increment7_bp
    from routes.lasak_increment8 import lasak_increment8_bp
    from routes.lasak_pilot import lasak_pilot_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(student_bp, url_prefix='/api/student')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(quiz_bp, url_prefix='/api/quiz')
    app.register_blueprint(report_bp, url_prefix='/api/report')
    app.register_blueprint(studyverse_bp, url_prefix='/api/studyverse')
    app.register_blueprint(communication_coach_bp, url_prefix='/api/communication-coach')
    app.register_blueprint(codearena_bp, url_prefix='/api/codearena')
    app.register_blueprint(college_bp, url_prefix='/api/college')
    # Increment 4 first: its audited PATCH /admin/modules|topics and
    # POST /admin/staff-assignments supersede the earlier handlers of
    # the same paths (identical contracts + audit logging).
    app.register_blueprint(lasak_increment4_bp, url_prefix='/api/lasak')
    app.register_blueprint(lasak_bp, url_prefix='/api/lasak')
    app.register_blueprint(lasak_activities_bp, url_prefix='/api/lasak')
    app.register_blueprint(lasak_increment5_bp, url_prefix='/api/lasak')
    app.register_blueprint(lasak_increment7_bp, url_prefix='/api/lasak')
    app.register_blueprint(lasak_increment8_bp, url_prefix='/api/lasak')
    app.register_blueprint(lasak_pilot_bp, url_prefix='/api/lasak')

    # Schema is managed by Alembic migrations (backend/migrations).
    # create_all + legacy additive ALTERs run ONLY when DB_AUTO_CREATE
    # is enabled (dev/test default; never in production), so a fresh
    # test/dev DB works without migrations while production schema
    # changes go through `alembic upgrade head` as an explicit step.
    _auto_create = app.config.get('DB_AUTO_CREATE')
    if _auto_create is None:
        from config import is_production
        _auto_create = not is_production()
    if _auto_create:
        with app.app_context():
            db.create_all()
            # Additive column migration that must also run in production
            # (serverless imports never reach the __main__ block below).
            try:
                cols = {c['name'] for c in db.inspect(db.engine).get_columns('college_assessments')}
                if 'question_type' not in cols:
                    db.session.execute(text(
                        "ALTER TABLE college_assessments ADD COLUMN question_type VARCHAR(20) DEFAULT 'mcq'"))
                    db.session.commit()
            except Exception:
                db.session.rollback()
            try:
                pcols = {c['name'] for c in db.inspect(db.engine).get_columns('college_programming_questions')}
                if 'language' not in pcols:
                    db.session.execute(text(
                        "ALTER TABLE college_programming_questions ADD COLUMN language VARCHAR(30) DEFAULT ''"))
                if 'time_limit' not in pcols:
                    db.session.execute(text(
                        "ALTER TABLE college_programming_questions ADD COLUMN time_limit INTEGER"))
                db.session.commit()
            except Exception:
                db.session.rollback()
            # Per-column migrations: one dialect-incompatible ALTER must not
            # roll back the others (Postgres rejects BOOLEAN DEFAULT 0).
            try:
                acols = {c['name'] for c in db.inspect(db.engine).get_columns('college_assessment_attempts')}
            except Exception:
                acols = set()
            for _col, _ddl in (
                ('violation_count', "ALTER TABLE college_assessment_attempts ADD COLUMN violation_count INTEGER DEFAULT 0"),
                ('is_disqualified', "ALTER TABLE college_assessment_attempts ADD COLUMN is_disqualified BOOLEAN DEFAULT FALSE"),
                ('termination_reason', "ALTER TABLE college_assessment_attempts ADD COLUMN termination_reason VARCHAR(300)"),
                ('violation_details', "ALTER TABLE college_assessment_attempts ADD COLUMN violation_details JSON"),
            ):
                if _col not in acols:
                    try:
                        db.session.execute(text(_ddl))
                        db.session.commit()
                    except Exception:
                        db.session.rollback()

            try:
                ccols = {c['name'] for c in db.inspect(db.engine).get_columns('colleges')}
                if 'departments' not in ccols:
                    db.session.execute(text(
                        "ALTER TABLE colleges ADD COLUMN departments JSON"))
                    db.session.commit()
                    # Seed the standard department list only at column creation.
                    from models import College as _College, DEFAULT_DEPARTMENTS as _DEF_DEPTS
                    for _c in _College.query.all():
                        if not _c.departments:
                            _c.departments = list(_DEF_DEPTS)
                    db.session.commit()
            except Exception:
                db.session.rollback()

            try:
                scols = {c['name'] for c in db.inspect(db.engine).get_columns('students')}
                for _col, _ddl in (
                    ('college_name', "ALTER TABLE students ADD COLUMN college_name VARCHAR(200)"),
                    ('department_name', "ALTER TABLE students ADD COLUMN department_name VARCHAR(100)"),
                ):
                    if _col not in scols:
                        try:
                            db.session.execute(text(_ddl))
                            db.session.commit()
                        except Exception:
                            db.session.rollback()
                # Backfill display snapshots for existing college students.
                try:
                    from models import College as _College2, Student as _Student2
                    for _s in _Student2.query.filter(_Student2.college_id.isnot(None)).all():
                        _c = _College2.query.get(_s.college_id)
                        if _c and not _s.college_name:
                            _s.college_name = _c.name
                        if _s.department and not _s.department_name:
                            _s.department_name = _s.department
                    db.session.commit()
                except Exception:
                    db.session.rollback()
            except Exception:
                db.session.rollback()

            try:
                qcols = {c['name'] for c in db.inspect(db.engine).get_columns('quiz_attempts')}
                for _col, _ddl in (
                    ('difficulty', "ALTER TABLE quiz_attempts ADD COLUMN difficulty VARCHAR(20)"),
                    ('option_orders', "ALTER TABLE quiz_attempts ADD COLUMN option_orders JSON"),
                ):
                    if _col not in qcols:
                        try:
                            db.session.execute(text(_ddl))
                            db.session.commit()
                        except Exception:
                            db.session.rollback()
            except Exception:
                db.session.rollback()

    @app.route('/api/health')
    def health_check():
        """Liveness: process is up. No DB/dependency checks, so a
        dependency outage does not cause restart loops."""
        return jsonify({'status': 'healthy',
                        'message': 'PadiMate API is running'})

    @app.route('/api/ready')
    def readiness_check():
        """Readiness: DB ping + migration head + degraded-aware
        storage/redis status. 503 only when the DB is unreachable;
        optional dependencies report 'degraded'/'not_configured'
        without failing readiness. No URLs/secrets are exposed."""
        components = {}
        db_ok = True
        try:
            db.session.execute(text('SELECT 1'))
            components['database'] = 'ok'
        except Exception:
            db.session.rollback()
            components['database'] = 'error'
            db_ok = False
        components['migration'] = _migration_status()
        from storage import storage_health
        components['storage'] = storage_health(app.config)
        from ratelimit import redis_health
        components['redis'] = redis_health()
        degraded = (
            components['migration'] != 'ok'
            or components['storage'].get('status') != 'ok'
            or components['redis'].get('status') == 'degraded')
        status = 'ready' if db_ok and not degraded else (
            'degraded' if db_ok else 'not_ready')
        return jsonify({'status': status, 'components': components}), \
            (200 if db_ok else 503)

    @app.errorhandler(authz.AuthorizationError)
    def _authorization_error(err):
        return jsonify({'error': err.message}), err.status

    @app.errorhandler(413)
    def _too_large(err):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Request body too large'}), 413
        return err

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_react(path):
        # safe_join rejects traversal outside the build directory.
        candidate = safe_join(app.static_folder, path) if path else None
        if candidate and os.path.isfile(candidate):
            return send_from_directory(app.static_folder, path)
        return send_from_directory(app.static_folder, 'index.html')

    # Flask's built-in static route (static_url_path='') can claim page URLs
    # like /codearena and 404 instead of reaching serve_react. For GET page
    # routes (no file extension, not under /api) serve the SPA entry point;
    # genuine API 404s are untouched.
    @app.errorhandler(404)
    def spa_fallback(err):
        if (request.method == 'GET' and not request.path.startswith('/api/')
                and '.' not in os.path.basename(request.path)):
            index = os.path.join(app.static_folder, 'index.html')
            if os.path.isfile(index):
                return send_from_directory(app.static_folder, 'index.html')
        return err

    return app


# Lazily-created module-level app for WSGI/serverless entrypoints
# (``gunicorn app:app``, ``from app import app`` in api/index.py).
# Importing this module must not create the app / touch the database:
# tests import create_app() and build their own instance with a temp
# database, and tooling can import without side effects.
_app_instance = None


def __getattr__(name):
    global _app_instance
    if name == 'app':
        if _app_instance is None:
            _app_instance = create_app()
        return _app_instance
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')

if __name__ == '__main__':
    app = create_app()
    # Schema: run `alembic upgrade head` then `python seed_lasak.py`
    # (see README). Dev auto-create (DB_AUTO_CREATE) already ran in
    # create_app() outside production; no startup ALTERs here anymore.
    # Dev server only. Debug (interactive debugger!) is opt-in via
    # FLASK_DEBUG=1 and never on in production; bind localhost unless
    # HOST is set explicitly. Production should use gunicorn.
    from config import is_production
    _debug = (os.environ.get('FLASK_DEBUG', '').strip().lower()
              in ('1', 'true', 'yes') and not is_production())
    app.run(debug=_debug,
            host=os.environ.get('HOST', '127.0.0.1'),
            port=int(os.environ.get('PORT', 5000)))
