"""LASAK pilot APIs (Increment 8): analytics events + admin funnel.

Coordinator registration (app.py):
    from routes.lasak_pilot import lasak_pilot_bp
    app.register_blueprint(lasak_pilot_bp, url_prefix='/api/lasak')

Contracts:
- POST /analytics/events {eventType|event_type, entityType, entityId,
  metadata} — student only, always recorded for the JWT student (a
  body student_id that disagrees is 403). Only FRONTEND_EVENT_TYPES
  (video_completed, tutor_used) are client-emittable; completions are
  server-authoritative. 201 {recorded: true}; 503 when the
  lasak_analytics_events table is absent (pre-migration-0009); 429 past
  ANALYTICS_RATE_LIMIT_PER_MINUTE (default 60, per student, in-memory
  — pilot scale; move to Redis limiter if multi-instance).
- GET /admin/analytics/funnel?from=YYYY-MM-DD&to=YYYY-MM-DD — platform
  admin only. 503 {analyticsAvailable: false} pre-0009 rather than
  fabricated zeros.
"""
import threading
import time
from collections import defaultdict, deque

from flask import Blueprint, current_app, jsonify, request

from authz import current_identity, current_role, current_user_id, \
    is_admin_role
from lasak_analytics import (
    ALLOWED_EVENT_TYPES, FRONTEND_EVENT_TYPES, AnalyticsUnavailable,
    funnel_stats, record_event,
)
from models import Student

lasak_pilot_bp = Blueprint('lasak_pilot', __name__)

_hits = defaultdict(deque)
_hits_lock = threading.Lock()


def _error(message, status=400, **extra):
    payload = {'error': message}
    payload.update(extra)
    return jsonify(payload), status


def _rate_limited(student_id):
    limit = int(current_app.config.get(
        'ANALYTICS_RATE_LIMIT_PER_MINUTE', 60) or 60)
    now = time.monotonic()
    with _hits_lock:
        bucket = _hits[student_id]
        while bucket and bucket[0] <= now - 60:
            bucket.popleft()
        if len(bucket) >= limit:
            return True
        bucket.append(now)
        return False


@lasak_pilot_bp.route('/analytics/events', methods=['POST'])
def post_analytics_event():
    if current_identity() is None:
        return _error('Authentication required', 401)
    if current_role() != 'student':
        return _error('Student account required', 403)
    student = Student.query.get(current_user_id())
    if not student or (student.role or 'student') != 'student':
        return _error('Student not found', 404)
    if (student.status or 'active') != 'active':
        return _error('Account is inactive', 403)
    data = request.get_json(silent=True) or {}
    claimed = data.get('student_id', data.get('studentId'))
    if claimed is not None:
        try:
            claimed = int(claimed)
        except (TypeError, ValueError):
            return _error('Invalid student_id', 400)
        if claimed != student.id:
            return _error('Students may only record their own events', 403)
    event_type = data.get('eventType') or data.get('event_type')
    if event_type not in ALLOWED_EVENT_TYPES:
        return _error('Unknown event type', 400,
                      allowed=sorted(FRONTEND_EVENT_TYPES))
    if event_type not in FRONTEND_EVENT_TYPES:
        return _error('Event type is server-recorded only', 403,
                      allowed=sorted(FRONTEND_EVENT_TYPES))
    if _rate_limited(student.id):
        return _error('Too many analytics events; slow down', 429)
    recorded = record_event(
        student.id, event_type,
        entity_type=data.get('entityType') or data.get('entity_type'),
        entity_id=data.get('entityId', data.get('entity_id')),
        metadata=data.get('metadata') or {})
    if not recorded:
        return _error('Analytics storage unavailable', 503,
                      analyticsAvailable=False, recorded=False)
    return jsonify({'recorded': True, 'eventType': event_type}), 201


@lasak_pilot_bp.route('/admin/analytics/funnel', methods=['GET'])
def admin_analytics_funnel():
    if current_identity() is None:
        return _error('Authentication required', 401)
    if not is_admin_role(current_role()):
        return _error('Admin account required', 403)
    try:
        stats = funnel_stats(date_from=request.args.get('from'),
                             date_to=request.args.get('to'))
    except ValueError as exc:
        return _error(f'Invalid date range: {exc}', 400)
    except AnalyticsUnavailable as exc:
        return _error(str(exc), 503, analyticsAvailable=False)
    return jsonify(stats), 200
