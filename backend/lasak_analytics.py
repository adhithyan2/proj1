"""LASAK pilot analytics + optional Sentry error tracking (Increment 8).

Analytics storage is owned by migration 0009 (worker A):
``lasak_analytics_events(student_id, event_type, entity_type, entity_id,
metadata JSON, created_at)``. This module deliberately uses raw SQL
against that table instead of an ORM model so it can ship before/without
the migration: when the table is absent (or any DB error occurs)
:func:`record_event` returns ``False`` and never raises into the caller,
and :func:`funnel_stats` raises :class:`AnalyticsUnavailable` so the API
can answer an honest 503 instead of fabricating zeros.

Privacy: event types are allowlisted, metadata keys that look like PII
(email/name/phone/password/token/...) are stripped recursively, string
values are truncated, and no request bodies/headers are ever recorded.

Coordinator wiring (app.py, not done here):
    from lasak_analytics import init_error_tracking, record_event
    init_error_tracking(app)          # after configure_logging(app)
    # at completion points, AFTER the main transaction commits:
    record_event(student.id, 'lesson_completed', 'lesson', lesson.id,
                 {'module_id': module.id, 'topic_id': topic.id})
"""
import json
import logging
import os
import re
from collections import defaultdict
from datetime import datetime, timedelta

from sqlalchemy import inspect, text

from models import db

logger = logging.getLogger(__name__)

ALLOWED_EVENT_TYPES = frozenset({
    'lesson_completed', 'activity_completed', 'simulation_completed',
    'assignment_submitted', 'assignment_approved', 'module_completed',
    'capstone_submitted', 'certificate_issued', 'video_completed',
    'tutor_used',
})
# Only these may be emitted by the frontend; everything else is
# server-authoritative (a client must not be able to fake a completion
# that feeds certificates/funnel decisions).
FRONTEND_EVENT_TYPES = frozenset({'video_completed', 'tutor_used'})

_PII_KEY_PARTS = (
    'email', 'name', 'phone', 'password', 'passwd', 'token', 'secret',
    'address', 'dob', 'birth', 'aadhaar', 'pan_', 'ssn', 'ip_address',
    'user_agent', 'authorization', 'cookie',
)
_EMAIL_RE = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')
_MAX_METADATA_BYTES = 4096
_MAX_STRING = 200


class AnalyticsUnavailable(Exception):
    """Analytics table missing/unreachable (pre-0009 deploys)."""


def sanitize_metadata(metadata):
    """Return a PII-stripped, size-capped copy of ``metadata`` (dict)."""
    if not isinstance(metadata, dict):
        return {}

    def clean(value, depth=0):
        if depth > 3:
            return None
        if isinstance(value, dict):
            out = {}
            for key, item in list(value.items())[:50]:
                key = str(key)[:64]
                if any(part in key.lower() for part in _PII_KEY_PARTS):
                    continue
                cleaned = clean(item, depth + 1)
                if cleaned is not None:
                    out[key] = cleaned
            return out
        if isinstance(value, (list, tuple)):
            return [c for c in (clean(v, depth + 1)
                                for v in value[:50]) if c is not None]
        if isinstance(value, bool) or value is None:
            return value
        if isinstance(value, (int, float)):
            return value
        if isinstance(value, str):
            if _EMAIL_RE.search(value):
                return None  # drop values that embed an email address
            return value[:_MAX_STRING]
        return None

    cleaned = clean(metadata) or {}
    # Hard size cap: drop keys (largest first is overkill; insertion
    # order is fine for pilot-scale metadata) until it fits.
    while cleaned and len(json.dumps(cleaned).encode()) > _MAX_METADATA_BYTES:
        cleaned.pop(next(iter(cleaned)))
    return cleaned


# Worker A's model/migration 0009 names the table
# lasak_analytics_events; analytics_events is accepted as a fallback
# alias so reporting works whichever name a deployment created.
_TABLE_CANDIDATES = ('lasak_analytics_events', 'analytics_events')


def _resolve_table(bind=None):
    try:
        inspector = inspect(bind or db.engine)
        for name in _TABLE_CANDIDATES:
            if inspector.has_table(name):
                return name
    except Exception:
        pass
    return None


def analytics_table_exists(bind=None):
    return _resolve_table(bind) is not None


def record_event(student_id, event_type, entity_type=None, entity_id=None,
                 metadata=None):
    """Best-effort insert of one analytics event. Returns True/False.

    Never raises and never touches the caller's ORM session/transaction
    (uses its own engine connection), so a missing table or DB hiccup
    cannot break lesson/activity completion. Call AFTER the main
    transaction commits so foreign keys resolve. Unknown event types
    are rejected (False), not stored.
    """
    if event_type not in ALLOWED_EVENT_TYPES:
        logger.warning('analytics: rejected unknown event_type %r',
                       event_type)
        return False
    try:
        sid = int(student_id)
    except (TypeError, ValueError):
        return False
    try:
        eid = int(entity_id) if entity_id is not None else None
    except (TypeError, ValueError):
        eid = None
    try:
        table = _resolve_table()
        if table is None:
            return False
        with db.engine.begin() as conn:
            conn.execute(
                text(f'INSERT INTO {table} '
                     '(student_id, event_type, entity_type, entity_id, '
                     '"metadata", created_at) VALUES '
                     '(:sid, :etype, :ent_type, :ent_id, :meta, :ts)'),
                {'sid': sid, 'etype': event_type,
                 'ent_type': (str(entity_type)[:40]
                              if entity_type else None),
                 'ent_id': eid,
                 'meta': json.dumps(sanitize_metadata(metadata)),
                 'ts': datetime.utcnow()})
        return True
    except Exception:
        logger.exception('analytics: record_event failed (ignored)')
        return False


def _parse_dt(value, *, end_of_day=False):
    """Parse ISO date/datetime param; None when absent. ValueError if bad."""
    if value is None or str(value).strip() == '':
        return None
    raw = str(value).strip().replace('Z', '+00:00')
    parsed = datetime.fromisoformat(raw)
    if parsed.tzinfo is not None:
        parsed = parsed.replace(tzinfo=None)
    if end_of_day and len(raw) == 10:  # date-only 'to' is inclusive
        parsed += timedelta(days=1) - timedelta(microseconds=1)
    return parsed


def _module_key(entity_type, entity_id, metadata):
    if isinstance(metadata, dict):
        for key in ('module_id', 'moduleId', 'module_number',
                    'moduleNumber'):
            if metadata.get(key) is not None:
                return str(metadata[key])
    if entity_type == 'module' and entity_id is not None:
        return str(entity_id)
    return None


def funnel_stats(date_from=None, date_to=None, now=None):
    """Aggregate funnel for the admin pilot dashboard.

    Raises AnalyticsUnavailable when the table is absent. Date bounds
    are ISO strings (or datetimes); ``to`` date-only is inclusive.
    Active-student windows are trailing 7/28 days ending at ``to``
    (or now), independent of ``from``.
    """
    start = (_parse_dt(date_from) if not isinstance(date_from, datetime)
             else date_from)
    end = (_parse_dt(date_to, end_of_day=True)
           if not isinstance(date_to, datetime) else date_to)
    if start and end and start > end:
        raise ValueError('from must be on or before to')
    anchor = end or now or datetime.utcnow()
    table = _resolve_table()
    if table is None:
        raise AnalyticsUnavailable(
            'lasak_analytics_events table not present; '
            'run migration 0009')
    clauses, params = [], {}
    if start:
        clauses.append('created_at >= :start')
        params['start'] = start
    if end:
        clauses.append('created_at <= :end')
        params['end'] = end
    where = (' WHERE ' + ' AND '.join(clauses)) if clauses else ''
    try:
        with db.engine.connect() as conn:
            rows = conn.execute(text(
                'SELECT student_id, event_type, entity_type, entity_id, '
                f'"metadata", created_at FROM {table}' + where),
                params).fetchall()
            active = {}
            for days in (7, 28):
                active[days] = conn.execute(text(
                    'SELECT COUNT(DISTINCT student_id) FROM '
                    f'{table} WHERE created_at > :since '
                    'AND created_at <= :anchor'),
                    {'since': anchor - timedelta(days=days),
                     'anchor': anchor}).scalar() or 0
    except AnalyticsUnavailable:
        raise
    except Exception as exc:
        raise AnalyticsUnavailable(str(exc)) from exc

    counts = {event: 0 for event in sorted(ALLOWED_EVENT_TYPES)}
    students_by_event = defaultdict(set)
    modules = {}
    for sid, event_type, entity_type, entity_id, meta, _ts in rows:
        if event_type in counts:
            counts[event_type] += 1
            students_by_event[event_type].add(sid)
        module_key = _module_key(entity_type, entity_id,
                                 meta if isinstance(meta, dict)
                                 else _loads(meta))
        if module_key is not None and event_type in (
                'lesson_completed', 'activity_completed',
                'module_completed'):
            bucket = modules.setdefault(module_key, {
                'moduleId': module_key, 'lessonCompleted': 0,
                'activityCompleted': 0, 'moduleCompleted': 0,
                '_students': set()})
            field = {'lesson_completed': 'lessonCompleted',
                     'activity_completed': 'activityCompleted',
                     'module_completed': 'moduleCompleted'}[event_type]
            bucket[field] += 1
            bucket['_students'].add(sid)
    module_funnel = []
    for key in sorted(modules, key=lambda k: (len(k), k)):
        bucket = modules[key]
        students = bucket.pop('_students')
        bucket['distinctStudents'] = len(students)
        module_funnel.append(bucket)

    def conversion(src, dst):
        src_n = len(students_by_event.get(src, ()))
        both = len(students_by_event.get(src, set())
                   & students_by_event.get(dst, set()))
        return {'fromStudents': src_n, 'convertedStudents': both,
                'rate': round(both / src_n, 4) if src_n else None}

    return {
        'analyticsAvailable': True,
        'range': {'from': start.isoformat() if start else None,
                  'to': end.isoformat() if end else None},
        'eventCounts': counts,
        'distinctStudentsByEvent': {
            k: len(v) for k, v in sorted(students_by_event.items())},
        'activeStudents7d': active[7],
        'activeStudents28d': active[28],
        'moduleFunnel': module_funnel,
        'conversion': {
            'lessonToActivity': conversion('lesson_completed',
                                           'activity_completed'),
            'activityToModule': conversion('activity_completed',
                                           'module_completed'),
            'lessonToModule': conversion('lesson_completed',
                                         'module_completed'),
        },
    }


def _loads(value):
    if isinstance(value, dict):
        return value
    try:
        parsed = json.loads(value) if value else {}
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


# --- Optional Sentry error tracking ------------------------------------
# Off by default. Enabled only when SENTRY_DSN is set AND sentry_sdk is
# installed (it is NOT a hard dependency / not in requirements.txt).
# Coordinator: call init_error_tracking(app) in create_app() after
# configure_logging(app). Install sentry-sdk in the deployment image
# only if/when the pilot wants it.

def _scrub_sentry_event(event, _hint=None):
    """before_send hook: strip PII/secrets from a Sentry event dict."""
    if not isinstance(event, dict):
        return event
    event.pop('user', None)
    request = event.get('request')
    if isinstance(request, dict):
        for key in ('headers', 'cookies', 'data', 'query_string', 'env'):
            request.pop(key, None)
    extra = event.get('extra')
    if isinstance(extra, dict):
        event['extra'] = sanitize_metadata(extra)
    if isinstance(event.get('message'), str):
        event['message'] = _EMAIL_RE.sub('[email]', event['message'])
    return event


def init_error_tracking(app=None, environ=None):
    """Initialise Sentry iff SENTRY_DSN set and sentry_sdk installed.

    Returns True when initialised, False otherwise (the default).
    Never raises: error tracking must not take the app down.
    Environment/release come from SENTRY_ENVIRONMENT (fallback
    APP_ENV/FLASK_ENV) and SENTRY_RELEASE / GIT_SHA.
    """
    env = os.environ if environ is None else environ
    dsn = (env.get('SENTRY_DSN') or '').strip()
    if app is not None and not dsn:
        dsn = str(app.config.get('SENTRY_DSN') or '').strip()
    if not dsn:
        return False
    try:
        import sentry_sdk
    except ImportError:
        logger.warning('SENTRY_DSN set but sentry_sdk not installed; '
                       'error tracking disabled')
        return False
    try:
        sentry_sdk.init(
            dsn=dsn,
            environment=(env.get('SENTRY_ENVIRONMENT')
                         or env.get('APP_ENV') or env.get('FLASK_ENV')
                         or 'development'),
            release=(env.get('SENTRY_RELEASE') or env.get('GIT_SHA')
                     or None),
            send_default_pii=False,
            before_send=_scrub_sentry_event,
            traces_sample_rate=float(
                env.get('SENTRY_TRACES_SAMPLE_RATE') or 0),
        )
    except Exception:
        logger.exception('Sentry init failed; continuing without it')
        return False
    logger.info('Sentry error tracking enabled')
    return True
