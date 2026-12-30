"""Rate limiting for auth and AI endpoints (Increment 6).

Sliding window (60s), keyed by (scope, endpoint, identity) where
identity is the verified JWT user id when present, else client IP
(``request.remote_addr``; ``X-Forwarded-For`` is deliberately not
trusted -- spoofable without a known proxy).

Backends:
- Redis when ``REDIS_URL`` is configured (``redis`` package is an
  optional, lazily-imported dependency) or a client is injected via
  ``app.config['RATE_LIMIT_REDIS_CLIENT']`` / :func:`set_redis_client`
  (tests use a fake). Shared across workers/instances.
- In-memory fallback otherwise, and also if Redis is configured but
  unreachable/missing -- degraded, logged, never a hard failure of
  the request path. Per-process only: effective limit multiplies by
  instance count and resets on restart.

Config: ``AUTH_RATE_LIMIT_ENABLED`` / ``AUTH_RATE_LIMIT_PER_MINUTE``
(default 10) for login/register/forgot/reset/admin-login;
``AI_RATE_LIMIT_ENABLED`` / ``AI_RATE_LIMIT_PER_MINUTE`` (default 60)
for AI-cost endpoints (chat, image, transcribe, extract, StudyVerse,
coach, code run/submit, YouTube proxy).
"""
import logging
import os
import threading
import time
import uuid
from collections import defaultdict, deque
from functools import wraps

from flask import current_app, has_app_context, jsonify, request

logger = logging.getLogger(__name__)

_WINDOW_SECONDS = 60.0
_lock = threading.Lock()
_hits = defaultdict(deque)
_injected_client = None
_redis_client = None
_redis_url_seen = None
_redis_failed = False


def reset_rate_limits():
    """Clear in-memory counters (used by tests)."""
    with _lock:
        _hits.clear()


def set_redis_client(client):
    """Inject a redis-py-compatible client (tests); None clears."""
    global _injected_client
    _injected_client = client


def _config_value(name, default=None):
    if has_app_context():
        value = current_app.config.get(name)
        if value not in (None, ''):
            return value
    return os.environ.get(name) or default


def redis_client():
    """Configured/injected Redis client, or None (in-memory mode)."""
    global _redis_client, _redis_url_seen, _redis_failed
    if _injected_client is not None:
        return _injected_client
    if has_app_context():
        injected = current_app.config.get('RATE_LIMIT_REDIS_CLIENT')
        if injected is not None:
            return injected
    url = _config_value('REDIS_URL')
    if not url:
        return None
    if _redis_client is not None and _redis_url_seen == url:
        return _redis_client
    if _redis_failed and _redis_url_seen == url:
        return None
    try:
        import redis  # optional dependency
        client = redis.Redis.from_url(url, socket_connect_timeout=2,
                                      socket_timeout=2)
        client.ping()
    except Exception as exc:  # missing package / unreachable
        logger.warning('Redis rate limiter unavailable (%s); '
                       'falling back to in-memory limits',
                       type(exc).__name__)
        _redis_failed = True
        _redis_url_seen = url
        _redis_client = None
        return None
    _redis_client = client
    _redis_url_seen = url
    _redis_failed = False
    return client


def redis_health():
    """{'configured': bool, 'status': ok|degraded|not_configured}."""
    url = _config_value('REDIS_URL')
    injected = _injected_client is not None or (
        has_app_context()
        and current_app.config.get('RATE_LIMIT_REDIS_CLIENT') is not None)
    if not url and not injected:
        return {'configured': False, 'status': 'not_configured'}
    client = redis_client()
    if client is None:
        return {'configured': True, 'status': 'degraded'}
    try:
        client.ping()
        return {'configured': True, 'status': 'ok'}
    except Exception:
        return {'configured': True, 'status': 'degraded'}


def _allow_memory(key, limit, now=None):
    now = time.monotonic() if now is None else now
    with _lock:
        bucket = _hits[key]
        cutoff = now - _WINDOW_SECONDS
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            retry_after = max(1, int(bucket[0] + _WINDOW_SECONDS - now) + 1)
            return False, retry_after
        bucket.append(now)
        return True, 0


def _allow_redis(client, key, limit, now=None):
    """Sliding window via a sorted set. Individual commands (not a
    Lua script) so a minimal fake client can stand in for tests; the
    small race under concurrency can admit a few extra requests,
    acceptable for abuse limiting."""
    now = time.time() if now is None else now
    redis_key = 'ratelimit:' + ':'.join(str(part) for part in key)
    client.zremrangebyscore(redis_key, 0, now - _WINDOW_SECONDS)
    count = client.zcard(redis_key)
    if count >= limit:
        oldest = client.zrange(redis_key, 0, 0, withscores=True)
        retry_after = 60
        if oldest:
            retry_after = max(1, int(oldest[0][1] + _WINDOW_SECONDS - now) + 1)
        return False, retry_after
    client.zadd(redis_key, {uuid.uuid4().hex: now})
    client.expire(redis_key, int(_WINDOW_SECONDS) + 1)
    return True, 0


def allow(key, limit, now=None):
    """Check+record one hit. Redis if available, else in-memory;
    Redis errors degrade to in-memory rather than failing requests."""
    client = redis_client()
    if client is not None:
        try:
            return _allow_redis(client, key, limit, now=now)
        except Exception as exc:
            logger.warning('Redis rate limit check failed (%s); '
                           'using in-memory fallback', type(exc).__name__)
    return _allow_memory(key, limit, now=now)


# Backwards-compatible private name (older tests/imports).
_allow = allow


def _identity():
    try:
        from authz import current_identity
        identity = current_identity()
    except Exception:
        identity = None
    if identity and identity.get('user_id') is not None:
        return f"user:{identity.get('role')}:{identity['user_id']}"
    return f"ip:{request.remote_addr or 'unknown'}"


def rate_limit(scope, enabled_key, limit_key, default_limit):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            enabled = current_app.config.get(enabled_key, True)
            if enabled:
                try:
                    limit = int(current_app.config.get(limit_key,
                                                       default_limit))
                except (TypeError, ValueError):
                    limit = default_limit
                if limit > 0:
                    key = (scope, request.endpoint or request.path,
                           _identity())
                    allowed, retry_after = allow(key, limit)
                    if not allowed:
                        response = jsonify({
                            'error': 'Too many attempts. '
                                     'Please try again later.'})
                        response.status_code = 429
                        response.headers['Retry-After'] = str(retry_after)
                        return response
            return view(*args, **kwargs)
        return wrapped
    return decorator


def rate_limit_auth(view):
    """429 once the caller exceeds the auth per-minute limit."""
    return rate_limit('auth', 'AUTH_RATE_LIMIT_ENABLED',
                      'AUTH_RATE_LIMIT_PER_MINUTE', 10)(view)


def rate_limit_ai(view):
    """429 once the caller exceeds the AI per-minute limit."""
    return rate_limit('ai', 'AI_RATE_LIMIT_ENABLED',
                      'AI_RATE_LIMIT_PER_MINUTE', 60)(view)
