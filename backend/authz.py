"""JWT authentication / authorization helpers.

Token format (issued by routes/auth.py ``generate_token``): HS256 JWT
signed with ``JWT_SECRET_KEY``, claims ``user_id``, ``role``, ``exp``
and -- since Increment 6 -- ``jti`` + ``iat``. Roles in use:
``student``; ``admin`` (legacy superadmin, also stored as
``superadmin``); ``college_admin``; ``faculty``; ``staff``.

Revocation: ``POST /api/auth/logout`` records the token's ``jti`` in
the ``revoked_tokens`` denylist (model below; migration
``0006_hardening``); :func:`decode_token` rejects denylisted jtis.
Backward compatibility: tokens issued before Increment 6 have no
``jti`` and therefore cannot be individually revoked -- they remain
valid until ``exp`` (max 30 days for remember-me). Rotating
``JWT_SECRET_KEY`` invalidates them immediately. All *new* tokens
carry a jti and are revocable.

Identity rule (Increment 6): a student id is taken from the verified
JWT only. A client-supplied ``student_id`` (body/query) is honoured
*only* for platform admins acting on a student's behalf; it is never
a fallback for missing/invalid tokens (401) or other roles (403).

Errors use the existing API shape: ``{'error': ...}`` with 401 for
missing/invalid/expired/revoked tokens and 403 for an authenticated
caller without the required role/ownership. CORS preflight (OPTIONS)
is never blocked here; Flask-CORS answers it.
"""
from datetime import datetime
from functools import wraps

import jwt
from flask import current_app, g, has_app_context, jsonify, request

from models import db

# 'admin' is the token role for legacy/superadmin accounts (see
# routes/auth.py admin_login); 'superadmin' is accepted as an alias.
# College-scoped roles (college_admin, faculty) deliberately do NOT
# count as platform admins: the admin blueprint can list/delete every
# student and edit all content. College routes have their own
# college-scoped checks in routes/college.py.
ADMIN_ROLES = frozenset({'admin', 'superadmin'})
# LASAK staff/mentor roles (college faculty counts as staff for LASAK
# read/review surfaces in later phases; not platform admins).
STAFF_ROLES = frozenset({'staff', 'faculty', 'college_admin', 'trainer'})


class RevokedToken(db.Model):
    """JWT denylist row, keyed by the token's ``jti`` claim.

    Defined here (not models.py) so the revocation concern stays with
    the auth helpers; app.create_app imports this module before
    ``db.create_all()`` and migration 0006_hardening creates the table
    in managed deployments. Rows may be pruned once ``expires_at``
    passes (the token is invalid by expiry anyway).
    """
    __tablename__ = 'revoked_tokens'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, index=True)
    role = db.Column(db.String(20))
    expires_at = db.Column(db.DateTime, index=True)
    revoked_at = db.Column(db.DateTime, default=datetime.utcnow,
                           nullable=False)


class AuthorizationError(Exception):
    """Raised by require_student_id(); app.py renders {'error': ...}."""

    def __init__(self, message, status=401):
        super().__init__(message)
        self.message = message
        self.status = status


def _jwt_secret():
    try:
        secret = current_app.config.get('JWT_SECRET_KEY')
    except RuntimeError:  # no app context
        secret = None
    if secret:
        return secret
    from config import Config
    return Config.JWT_SECRET_KEY


def is_revoked(jti):
    """True if ``jti`` is denylisted. Fails closed on DB errors when
    an app context exists (a revoked token must not slip through
    because the denylist table is missing/unreachable -- run
    migration 0006_hardening). Outside an app context (tooling) the
    check cannot run and returns False."""
    if not jti:
        return False  # legacy token without jti: see module docstring
    if not has_app_context():
        return False
    try:
        return RevokedToken.query.filter_by(jti=str(jti)).first() is not None
    except Exception:
        try:
            db.session.rollback()
        except Exception:
            pass
        return True


def revoke_token(payload):
    """Denylist the jti in ``payload``. Returns True if a jti was
    revoked, False for legacy tokens without one."""
    jti = (payload or {}).get('jti')
    if not jti:
        return False
    if RevokedToken.query.filter_by(jti=str(jti)).first() is None:
        exp = payload.get('exp')
        expires_at = None
        if isinstance(exp, (int, float)):
            expires_at = datetime.utcfromtimestamp(exp)
        try:
            user_id = int(payload.get('user_id'))
        except (TypeError, ValueError):
            user_id = None
        db.session.add(RevokedToken(
            jti=str(jti), user_id=user_id,
            role=payload.get('role'), expires_at=expires_at))
        db.session.commit()
    return True


def decode_token(token):
    """Decode/verify a JWT; return its payload dict or None.

    Rejects expired/bad-signature tokens and denylisted jtis.
    """
    if not token:
        return None
    try:
        payload = jwt.decode(token, _jwt_secret(), algorithms=['HS256'])
    except Exception:
        return None
    if not isinstance(payload, dict) or payload.get('user_id') is None:
        return None
    if is_revoked(payload.get('jti')):
        return None
    return payload


def current_identity():
    """Verified JWT payload for this request, or None. Cached on ``g``."""
    if hasattr(g, '_authz_identity'):
        return g._authz_identity
    identity = None
    auth = request.headers.get('Authorization', '')
    if auth.lower().startswith('bearer '):
        identity = decode_token(auth[7:].strip())
    g._authz_identity = identity
    return identity


def current_user_id():
    identity = current_identity()
    if not identity:
        return None
    try:
        return int(identity['user_id'])
    except (TypeError, ValueError):
        return None


def current_role():
    identity = current_identity()
    return identity.get('role') if identity else None


def is_admin_role(role):
    return role in ADMIN_ROLES


def is_staff_role(role):
    return role in STAFF_ROLES or is_admin_role(role)


def _unauthenticated():
    return jsonify({'error': 'Authentication required'}), 401


def _forbidden(message='You do not have permission for this action'):
    return jsonify({'error': message}), 403


def requested_student_id(data=None):
    """Client-supplied student_id (body then query), or None.

    ONLY used to let a platform admin name the student they act for;
    never trusted as identity by itself.
    """
    sid = ((data or {}).get('student_id')
           if isinstance(data, dict) else None)
    if sid is None:
        body = request.get_json(silent=True) or {}
        if isinstance(body, dict):
            sid = body.get('student_id')
    if sid is None:
        sid = request.args.get('student_id', type=int)
    try:
        return int(sid) if sid is not None else None
    except (TypeError, ValueError):
        return None


def require_student_id(data=None):
    """Authenticated student id for this request.

    - student JWT -> its own user_id (any client-supplied id ignored)
    - platform-admin JWT -> the explicitly requested student_id;
      403 if none was supplied (admin ids are not student ids)
    - no/invalid/revoked token -> AuthorizationError 401
    - any other role -> AuthorizationError 403
    """
    identity = current_identity()
    if identity is None:
        raise AuthorizationError('Authentication required', 401)
    role = identity.get('role')
    if role == 'student':
        sid = current_user_id()
        if sid is None:
            raise AuthorizationError('Authentication required', 401)
        return sid
    if is_admin_role(role):
        sid = requested_student_id(data)
        if sid is None:
            raise AuthorizationError(
                'Platform admin must specify student_id', 403)
        return sid
    raise AuthorizationError(
        'You do not have permission for this action', 403)


def optional_student_id(data=None):
    """Student id if a student/admin JWT is present, else None.

    For public catalog routes that merely annotate per-student state
    (e.g. CodeArena problem list ``solved`` flags). Never falls back
    to a client-supplied id for anonymous/other-role callers.
    """
    identity = current_identity()
    if identity is None:
        return None
    if identity.get('role') == 'student':
        return current_user_id()
    if is_admin_role(identity.get('role')):
        return requested_student_id(data)
    return None


def _role_allowed(role, allowed_roles):
    if role in allowed_roles:
        return True
    # require_role('admin') also accepts the 'superadmin' alias and
    # vice versa.
    if allowed_roles & ADMIN_ROLES and is_admin_role(role):
        return True
    return False


def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_identity() is None:
            return _unauthenticated()
        return view(*args, **kwargs)
    return wrapped


def require_role(*roles):
    allowed = frozenset(roles)

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if current_identity() is None:
                return _unauthenticated()
            if not _role_allowed(current_role(), allowed):
                return _forbidden()
            return view(*args, **kwargs)
        return wrapped
    return decorator


# --- Blueprint before_request guards -------------------------------------
# Each returns None to let the request through, or an error response.

def admin_guard():
    """Platform-admin only. Register on the admin blueprint."""
    if request.method == 'OPTIONS':
        return None
    if current_identity() is None:
        return _unauthenticated()
    if not is_admin_role(current_role()):
        return _forbidden()
    return None


def authenticated_guard():
    """Any valid JWT. For AI-cost blueprints (StudyVerse/coach)."""
    if request.method == 'OPTIONS':
        return None
    if current_identity() is None:
        return _unauthenticated()
    return None


def student_id_ownership_guard():
    """For routes carrying ``<int:student_id>`` in the path.

    A student may only access their own id; a platform admin may
    access any. Routes without a ``student_id`` view arg are left
    alone (they still need their own checks -- see SECURITY.md).
    Identity comes from the verified JWT, never from the URL/body.
    """
    if request.method == 'OPTIONS':
        return None
    view_args = request.view_args or {}
    if 'student_id' not in view_args:
        return None
    if current_identity() is None:
        return _unauthenticated()
    if is_admin_role(current_role()):
        return None
    if current_role() == 'student' and current_user_id() == view_args['student_id']:
        return None
    return _forbidden()


def report_guard():
    """Report PDF: authenticated owner (student) or platform admin."""
    return student_id_ownership_guard()
