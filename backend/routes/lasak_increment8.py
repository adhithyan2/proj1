"""LASAK Increment 8 APIs: trainer verification + lesson video.

Trainer permission: a platform admin (admin/superadmin token) OR a
staff/faculty/college_admin ``admin``-table row with
``is_trainer=True`` (column added by migration 0009 / attached in
``lasak_increment8_models``). Students and non-trainer staff get 403;
missing/invalid JWT gets 401. Identity comes from the JWT only.

Trainer module assignments organise workload and drive the queue's
``mine=1`` filter; they are not an extra permission gate (the
trainer flag is the permission), so a trainer can verify any module.

Content state machine is identical to Increment 6 admin verification
(routes/lasak_increment5.py), on ``content_status``:
  verify draft->verified, publish verified->published
  (visibility status:='published'), unpublish published->verified
  (status:='draft'), reject verified|published|archived->draft
  (status:='draft', verified_by/at cleared, note required).
Anything else is 409. Questions have no visibility status.

Every trainer mutation records a ``lasak_content_versions`` snapshot
(with a pre-change baseline version the first time an entity is
touched, so diffs are always computable) and an Increment 4 audit
row (``lasak_increment4_models.audit``). Inline edits and imports
that change fields reset ``content_status`` to 'draft' (visibility
unchanged): edited content is no longer the verified content, and
must be re-verified before it can be (re)published. Imports can
never publish: new/changed content lands as draft, or 'verified'
only when the request explicitly sets ``verifyImported: true``.

Video: trainer attaches an allowlisted https video to a lesson
(YouTube / Vimeo / direct .mp4|.webm file); students read embed
info + chapters/transcript and report progress into the existing
``lasak_video_progress`` table (monotonic max position = resume
position, completed at >=90%). Completing a 'watch' lesson video
attempts the ordered topic step via ``lasak_service.complete_step``
(XP ledger idempotency prevents double awards); if the step cannot
complete yet (e.g. 'learn' not done) progress still saves and the
response says why.

Registration (coordinator): blueprint carries
``url_prefix='/api/lasak'``; registering with an explicit
``url_prefix='/api/lasak'`` (existing convention) overrides with the
same value, so either form yields identical paths.
"""
import csv
import io
import json
import re
from datetime import datetime
from functools import wraps
from urllib.parse import parse_qs, urlparse

from flask import Blueprint, Response, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from authz import (
    ADMIN_ROLES, STAFF_ROLES, current_identity, current_role,
    current_user_id, is_admin_role,
)
from lasak_activity_models import (
    LasakActivity, LasakActivityQuestion, LasakAssignment,
    LasakVideoProgress,
)
from lasak_increment4_models import audit
from lasak_increment8_models import (  # noqa: F401  (registers tables/columns)
    LasakAnalyticsEvent, LasakContentVersion,
    LasakTrainerModuleAssignment, record_analytics_event,
    record_content_version,
)
from lasak_models import LasakLesson, LasakModule, LasakTopic
from models import Admin, Student, db

lasak_increment8_bp = Blueprint('lasak_increment8', __name__,
                                url_prefix='/api/lasak')

QUESTION_TYPES = ('mcq', 'scenario', 'matching', 'ordering')
ACTIVITY_KINDS = ('practice', 'challenge', 'boss')
DIFFICULTIES = ('easy', 'medium', 'hard')
VERIFICATION_STATUSES = ('draft', 'verified', 'published', 'archived')
MAX_IMPORT_BYTES = 2 * 1024 * 1024
MAX_IMPORT_ITEMS = 2000
MAX_TRANSCRIPT_CHARS = 100000
MAX_CHAPTERS = 100
MAX_VIDEO_DURATION_SECONDS = 24 * 60 * 60

# Same YouTube/Vimeo host allowlist as the Increment 5 lesson editor,
# extended with direct https .mp4/.webm files on any host.
YOUTUBE_HOSTS = frozenset({
    'youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be',
    'youtube-nocookie.com', 'www.youtube-nocookie.com',
})
VIMEO_HOSTS = frozenset({'vimeo.com', 'www.vimeo.com',
                         'player.vimeo.com'})

_VERIFY_TRANSITIONS = {
    'verify': ({'draft'}, 'verified'),
    'publish': ({'verified'}, 'published'),
    'unpublish': ({'published'}, 'verified'),
    'reject': ({'verified', 'published', 'archived'}, 'draft'),
}


def _error(message, status=400, **extra):
    payload = {'error': message}
    payload.update(extra)
    return jsonify(payload), status


def _iso(value):
    return value.isoformat() if value else None


# ------------------------------------------------------------------ auth
def _trainer_or_error():
    """(admin_row, is_platform_admin, error_response).

    Platform admins always pass (row may be None for legacy tokens,
    matching Increment 5). Staff roles pass only with is_trainer.
    """
    if current_identity() is None:
        return None, False, _error('Authentication required', 401)
    role = current_role()
    if is_admin_role(role):
        admin = Admin.query.get(current_user_id())
        if admin is not None and admin.is_active is False:
            return None, False, _error('Account is inactive', 403)
        return admin, True, None
    if role in STAFF_ROLES:
        admin = Admin.query.get(current_user_id())
        if not admin:
            return None, False, _error('Staff account not found', 403)
        if admin.is_active is False:
            return None, False, _error('Account is inactive', 403)
        if not getattr(admin, 'is_trainer', False):
            return None, False, _error(
                'Trainer access required: this staff account does '
                'not have the trainer permission', 403)
        return admin, False, None
    return None, False, _error('Trainer access required', 403)


def require_trainer(view):
    """Decorator form of _trainer_or_error; stashes the caller on g."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        admin, is_platform_admin, err = _trainer_or_error()
        if err:
            return err
        g.trainer_admin = admin
        g.trainer_is_platform_admin = is_platform_admin
        return view(*args, **kwargs)
    return wrapped


def _admin_or_error():
    if current_identity() is None:
        return None, _error('Authentication required', 401)
    if not is_admin_role(current_role()):
        return None, _error('Admin access required', 403)
    admin = Admin.query.get(current_user_id())
    if admin is not None and admin.is_active is False:
        return None, _error('Account is inactive', 403)
    return admin, None


def _student_or_error():
    if current_identity() is None:
        return None, _error('Authentication required', 401)
    if current_role() != 'student':
        return None, _error('Student account required', 403)
    student = Student.query.get(current_user_id())
    if not student or (student.role or 'student') != 'student':
        return None, _error('Student not found', 404)
    if (student.status or 'active') != 'active':
        return None, _error('Account is inactive', 403)
    return student, None


def _audit(admin, action, entity_type, entity_id, details=None):
    audit(admin.id if admin else current_user_id(), current_role(),
          action, entity_type, entity_id, details or {})


def _actor_id(admin):
    return admin.id if admin else current_user_id()


# ------------------------------------------------------- content registry
# Editable/importable fields per kind: snake_case attr -> validator tag.
# Validators are implemented in _validate_value.
_EDITABLE = {
    'lesson': {
        'title': 'title', 'body_md': 'longtext', 'concept': 'text',
        'key_points': 'strlist', 'example': 'text',
        'resources': 'jsonlist', 'order_index': 'order_index',
    },
    'question': {
        'type': 'question_type', 'prompt': 'longtext_required',
        'options': 'anyjson', 'correct': 'anyjson',
        'explanation': 'text', 'skill_code': 'shorttext',
        'difficulty': 'difficulty', 'points': 'points',
        'order_index': 'order_index',
    },
    'activity': {
        'title': 'title', 'instructions': 'longtext',
        'passing_score': 'percent', 'xp_reward': 'xp',
        'max_attempts': 'max_attempts',
    },
    'assignment': {
        'title': 'title', 'instructions': 'longtext',
        'rubric': 'rubric', 'xp_reward': 'xp',
        'requires_staff_approval': 'bool',
    },
}
# Extra fields accepted on import-create (identity of the new row).
_CREATE_FIELDS = {
    'lesson': {'kind': 'lesson_kind'},
    'question': {},
    'activity': {'kind': 'activity_kind'},
    'assignment': {},
}
_ALIASES = {
    'bodyMd': 'body_md', 'keyPoints': 'key_points',
    'orderIndex': 'order_index', 'skillCode': 'skill_code',
    'passingScore': 'passing_score', 'xpReward': 'xp_reward',
    'maxAttempts': 'max_attempts',
    'requiresStaffApproval': 'requires_staff_approval',
}

_KINDS = {
    'lesson': (LasakLesson, 'lasak_lesson'),
    'question': (LasakActivityQuestion, 'lasak_activity_question'),
    'activity': (LasakActivity, 'lasak_activity'),
    'assignment': (LasakAssignment, 'lasak_assignment'),
}
_KIND_ALIASES = {'lessons': 'lesson', 'questions': 'question',
                 'activities': 'activity', 'assignments': 'assignment'}


def _normalise_kind(kind):
    kind = _KIND_ALIASES.get(kind, kind)
    return kind if kind in _KINDS else None


def _slugify(text):
    slug = re.sub(r'[^a-z0-9]+', '-', (text or '').lower()).strip('-')
    return slug[:80] or 'untitled'


def _context(kind, row, topics=None, modules=None, activities=None):
    """(module, topic, activity) for a content row (optional caches)."""
    def _get(model, row_id, cache):
        if row_id is None:
            return None
        return cache.get(row_id) if cache is not None \
            else model.query.get(row_id)

    topic = activity = module = None
    if kind == 'lesson':
        topic = _get(LasakTopic, row.topic_id, topics)
        module = _get(LasakModule, topic.module_id if topic else None,
                      modules)
    elif kind == 'question':
        activity = _get(LasakActivity, row.activity_id, activities)
        if activity is not None:
            topic = _get(LasakTopic, activity.topic_id, topics)
            module = _get(LasakModule, activity.module_id, modules)
    elif kind == 'activity':
        activity = row
        topic = _get(LasakTopic, row.topic_id, topics)
        module = _get(LasakModule, row.module_id, modules)
    elif kind == 'assignment':
        module = _get(LasakModule, row.module_id, modules)
    return module, topic, activity


def _stable_key(kind, row, module=None, topic=None, activity=None):
    """Stable export/import key (survives re-import into a fresh DB)."""
    if kind in ('activity', 'assignment') and getattr(row, 'seed_key',
                                                      None):
        return row.seed_key
    number = f'{module.number:02d}' if module else '00'
    if kind == 'lesson':
        return (f'module:{number}/topic:{topic.slug if topic else "?"}'
                f'/lesson:{row.kind}')
    if kind == 'activity':
        where = topic.slug if topic else 'module'
        return f'module:{number}/activity:{row.kind}:{where}'
    if kind == 'assignment':
        return f'module:{number}/assignment:{_slugify(row.title)}'
    if kind == 'question':
        a_module, a_topic, _ = (module, topic, activity)
        parent = _stable_key('activity', activity, a_module, a_topic) \
            if activity else 'activity:?'
        return f'{parent}/question:{row.order_index}'
    return f'{kind}:{row.id}'


def _snapshot(kind, row):
    """Full serialisable field set stored in content_versions/export."""
    snap = {}
    for attr in _EDITABLE[kind]:
        snap[attr] = getattr(row, attr, None)
    snap['status'] = getattr(row, 'status', None)
    snap['content_status'] = row.content_status
    if kind == 'lesson':
        snap.update({
            'kind': row.kind, 'topic_id': row.topic_id,
            'video_url': row.video_url,
            'video_provider': getattr(row, 'video_provider', None),
            'video_duration_seconds': getattr(
                row, 'video_duration_seconds', None),
            'video_chapters': getattr(row, 'video_chapters', None) or [],
            'video_transcript': getattr(row, 'video_transcript', None),
            'captions_url': getattr(row, 'captions_url', None),
        })
    elif kind == 'question':
        snap['activity_id'] = row.activity_id
    elif kind == 'activity':
        snap.update({'kind': row.kind, 'module_id': row.module_id,
                     'topic_id': row.topic_id,
                     'seed_key': row.seed_key})
    elif kind == 'assignment':
        snap.update({'module_id': row.module_id,
                     'seed_key': row.seed_key,
                     'due_at': _iso(row.due_at)})
    # JSON round-trip: detach from ORM/JSON column identity and make
    # comparisons in diffs value-based.
    return json.loads(json.dumps(snap, default=str))


def _diff(before, after):
    """[{field, from, to}] for fields whose values differ."""
    changed = []
    for field in sorted(set(before) | set(after)):
        if before.get(field) != after.get(field):
            changed.append({'field': field, 'from': before.get(field),
                            'to': after.get(field)})
    return changed


def _record_version(kind, row, before_snapshot, actor_id, note):
    """Record post-change snapshot, with a baseline if none exists.

    ``before_snapshot`` is the snapshot taken before the mutation;
    it becomes version 1 ('pre-change baseline') when the entity has
    no history yet, so the first change still has a computable diff.
    Returns the new version_no. Caller commits.
    """
    entity_type = _KINDS[kind][1]
    existing = LasakContentVersion.query.filter_by(
        entity_type=entity_type, entity_id=row.id).first()
    pending = any(
        isinstance(r, LasakContentVersion)
        and r.entity_type == entity_type and r.entity_id == row.id
        for r in db.session.new)
    if existing is None and not pending and before_snapshot is not None:
        record_content_version(
            entity_type, row.id, before_snapshot, changed_by=actor_id,
            change_note='pre-change baseline')
    version = record_content_version(
        entity_type, row.id, _snapshot(kind, row),
        changed_by=actor_id, change_note=note)
    return version.version_no


def _allowed_actions(content_status):
    return sorted(action for action, (sources, _t)
                  in _VERIFY_TRANSITIONS.items()
                  if content_status in sources)


def _item_dict(kind, row, topics=None, modules=None, activities=None,
               published_snapshots=None, latest_versions=None):
    module, topic, activity = _context(kind, row, topics, modules,
                                       activities)
    snap = _snapshot(kind, row)
    fields = {k: v for k, v in snap.items()
              if k != 'video_transcript'}
    published = (published_snapshots or {}).get((kind, row.id))
    title = (row.prompt or '')[:200] if kind == 'question' else row.title
    item = {
        'type': kind, 'kind': kind, 'id': row.id,
        'key': _stable_key(kind, row, module, topic, activity),
        'title': title,
        'status': getattr(row, 'status', None) or (
            activity.status if activity else 'draft'),
        'contentStatus': row.content_status,
        'verificationStatus': row.content_status,
        'verifiedBy': row.verified_by,
        'verifiedAt': _iso(row.verified_at),
        'verificationNote': row.verification_note,
        'moduleId': module.id if module else None,
        'moduleNumber': module.number if module else None,
        'moduleCode': module.code if module else None,
        'moduleTitle': module.title if module else None,
        'topicId': topic.id if topic else None,
        'topicSlug': topic.slug if topic else None,
        'topicTitle': topic.title if topic else None,
        'activityId': activity.id if activity else None,
        'activityTitle': activity.title if activity else None,
        'allowedActions': _allowed_actions(row.content_status),
        'fields': fields,
        'snapshot': fields,
        'publishedSnapshot': published,
        # No published snapshot but content_status is published means
        # legacy content published before versioning existed: the
        # current fields ARE the published ones.
        'hasUnpublishedChanges': (
            (published is None and row.content_status != 'published')
            or (published is not None and _diff(
                {k: v for k, v in published.items()
                 if k != 'video_transcript'}, fields) != [])),
        'hasTranscript': bool(snap.get('video_transcript')),
        'latestVersion': (latest_versions or {}).get((kind, row.id)),
        'createdAt': _iso(getattr(row, 'created_at', None)),
        'updatedAt': _iso(getattr(row, 'updated_at', None)),
    }
    if kind == 'lesson':
        item['lessonKind'] = row.kind
    if kind == 'activity':
        item['activityKind'] = row.kind
    if kind == 'question':
        item['questionType'] = row.type
        item['prompt'] = row.prompt
    return item


def _version_maps(items):
    """{(kind,id): published_snapshot}, {(kind,id): latest_version_no}
    for a page of (kind, row) pairs, in one query."""
    if not items:
        return {}, {}
    entity_types = {_KINDS[kind][1] for kind, _row in items}
    ids = {row.id for _kind, row in items}
    rows = (LasakContentVersion.query
            .filter(LasakContentVersion.entity_type.in_(entity_types),
                    LasakContentVersion.entity_id.in_(ids))
            .order_by(LasakContentVersion.version_no).all())
    kind_by_entity = {v[1]: k for k, v in _KINDS.items()}
    published, latest = {}, {}
    wanted = {(kind, row.id) for kind, row in items}
    for version in rows:
        key = (kind_by_entity.get(version.entity_type),
               version.entity_id)
        if key not in wanted:
            continue
        latest[key] = version.version_no
        snap = version.snapshot_dict()
        if snap.get('content_status') == 'published':
            published[key] = snap
    return published, latest


def _assigned_module_ids(admin):
    if admin is None:
        return []
    return [row.module_id for row in
            LasakTrainerModuleAssignment.query
            .filter_by(trainer_id=admin.id).all()]


def _trainer_dict(admin, is_platform_admin):
    if admin is None:
        return {'id': current_user_id(), 'role': current_role(),
                'isTrainer': True, 'isPlatformAdmin': True,
                'assignedModuleIds': []}
    return {
        'id': admin.id, 'username': admin.username,
        'name': admin.name, 'role': admin.role,
        'isTrainer': bool(getattr(admin, 'is_trainer', False))
        or is_platform_admin,
        'isPlatformAdmin': is_platform_admin,
        'assignedModuleIds': _assigned_module_ids(admin),
    }


def _pagination():
    """(page, per_page, error_response)."""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get(
            'perPage', request.args.get(
                'per_page', request.args.get('limit', 20))))
    except (TypeError, ValueError):
        return None, None, _error('page/perPage must be integers', 400)
    if page < 1 or not 1 <= per_page <= 100:
        return None, None, _error('page must be >= 1 and perPage 1-100',
                                  400)
    return page, per_page, None


def _truthy(value):
    return str(value).lower() in ('1', 'true', 'yes') \
        if value is not None else False


# ------------------------------------------------------------ validation
def _validate_value(tag, value):
    """(cleaned, error_message_or_None) for one field value."""
    if tag == 'title':
        if not isinstance(value, str) or not value.strip():
            return None, 'must be non-empty text'
        if len(value) > 200:
            return None, 'must be at most 200 characters'
        return value.strip(), None
    if tag in ('text', 'longtext', 'longtext_required', 'shorttext'):
        if value is None:
            if tag == 'longtext_required':
                return None, 'is required'
            return None, None
        if not isinstance(value, str):
            return None, 'must be text'
        limit = {'text': 20000, 'longtext': 100000,
                 'longtext_required': 100000, 'shorttext': 40}[tag]
        if len(value) > limit:
            return None, f'must be at most {limit} characters'
        if tag == 'longtext_required' and not value.strip():
            return None, 'must be non-empty text'
        return value, None
    if tag in ('order_index', 'points', 'percent', 'xp', 'max_attempts'):
        if isinstance(value, bool) or not isinstance(value, int):
            return None, 'must be an integer'
        bounds = {'order_index': (0, 10000), 'points': (0, 1000),
                  'percent': (0, 100), 'xp': (0, 10000),
                  'max_attempts': (0, 100)}[tag]
        if not bounds[0] <= value <= bounds[1]:
            return None, f'must be between {bounds[0]} and {bounds[1]}'
        return value, None
    if tag == 'bool':
        if not isinstance(value, bool):
            return None, 'must be true or false'
        return value, None
    if tag == 'strlist':
        if value is None:
            return [], None
        if not isinstance(value, list) or len(value) > 100 or \
                any(not isinstance(v, str) or len(v) > 2000
                    for v in value):
            return None, 'must be a list of up to 100 text items'
        return value, None
    if tag == 'jsonlist':
        if value is None:
            return [], None
        if not isinstance(value, list) or len(value) > 100:
            return None, 'must be a list of up to 100 items'
        return value, None
    if tag == 'anyjson':
        try:
            json.dumps(value)
        except (TypeError, ValueError):
            return None, 'must be JSON-serialisable'
        if isinstance(value, str) and len(value) > 10000:
            return None, 'is too long'
        return value, None
    if tag == 'question_type':
        if value not in QUESTION_TYPES:
            return None, f'must be one of {list(QUESTION_TYPES)}'
        return value, None
    if tag == 'difficulty':
        if value not in DIFFICULTIES:
            return None, f'must be one of {list(DIFFICULTIES)}'
        return value, None
    if tag == 'lesson_kind':
        from lasak_models import TOPIC_STEPS
        if value not in TOPIC_STEPS:
            return None, f'must be one of {list(TOPIC_STEPS)}'
        return value, None
    if tag == 'activity_kind':
        if value not in ACTIVITY_KINDS:
            return None, f'must be one of {list(ACTIVITY_KINDS)}'
        return value, None
    if tag == 'rubric':
        if value is None:
            return [], None
        if not isinstance(value, list) or len(value) > 50:
            return None, 'must be a list of up to 50 criteria'
        total = 0
        cleaned = []
        for entry in value:
            if not isinstance(entry, dict) or \
                    set(entry) - {'criterion', 'points', 'description'}:
                return None, ('each criterion must be an object with '
                              'criterion/points/description')
            criterion = entry.get('criterion')
            points = entry.get('points')
            description = entry.get('description')
            if not isinstance(criterion, str) or not criterion.strip() \
                    or len(criterion) > 200:
                return None, 'criterion must be non-empty text (<=200)'
            if isinstance(points, bool) or not isinstance(points, int) \
                    or not 0 <= points <= 100:
                return None, 'criterion points must be an integer 0-100'
            if description is not None and (
                    not isinstance(description, str)
                    or len(description) > 2000):
                return None, 'description must be text (<=2000)'
            total += points
            cleaned.append({'criterion': criterion.strip(),
                            'points': points,
                            'description': description})
        if total > 100:
            return None, 'rubric points must sum to at most 100'
        return cleaned, None
    return None, f'unknown validator {tag}'


def _validate_fields(kind, data, creating=False):
    """Validate a field dict for ``kind``.

    Returns (cleaned_snake_case_dict, [error_strings]). Unknown
    fields are errors (strict; documented for import). CamelCase
    aliases are accepted and normalised.
    """
    allowed = dict(_EDITABLE[kind])
    if creating:
        allowed.update(_CREATE_FIELDS[kind])
    cleaned, errors = {}, []
    for field, value in (data or {}).items():
        attr = _ALIASES.get(field, field)
        if attr not in allowed:
            errors.append(
                f'{kind}: unknown field {field!r} '
                f'(allowed: {sorted(allowed)})')
            continue
        if attr in cleaned:
            errors.append(f'{kind}: field {attr} given twice')
            continue
        value_clean, err = _validate_value(allowed[attr], value)
        if err:
            errors.append(f'{kind}.{attr} {err}')
        else:
            cleaned[attr] = value_clean
    return cleaned, errors


def _get_item(kind, item_id):
    model = _KINDS[kind][0]
    return model.query.get(item_id)


# ------------------------------------------------------------- queue
@lasak_increment8_bp.route('/trainer/queue', methods=['GET'])
def trainer_queue():
    """Bulk verification queue across lessons/questions/activities/
    assignments.

    Query: type|kind=lesson|question|activity|assignment (omit=all),
    status=draft|verified|published|archived|all (default all;
    'unverified' aliases draft), module_id|moduleId, mine=1 (only
    modules assigned to the caller), q (title/prompt/body search),
    page, perPage (max 100).
    """
    admin, is_platform_admin, err = _trainer_or_error()
    if err:
        return err
    kind = request.args.get('type', request.args.get('kind'))
    if kind:
        kind = _normalise_kind(kind)
        if kind is None:
            return _error('type must be one of '
                          f'{sorted(_KINDS)}', 400)
    status = request.args.get('status', 'all')
    if status == 'unverified':
        status = 'draft'
    if status not in VERIFICATION_STATUSES + ('all',):
        return _error('status must be one of draft, verified, '
                      'published, archived, all', 400)
    try:
        module_id = request.args.get('module_id',
                                     request.args.get('moduleId'))
        module_id = int(module_id) if module_id else None
    except (TypeError, ValueError):
        return _error('module_id must be an integer', 400)
    page, per_page, err = _pagination()
    if err:
        return err
    mine = _truthy(request.args.get('mine'))
    assigned = set(_assigned_module_ids(admin)) if mine else None
    query_text = (request.args.get('q') or '').strip().lower()

    topics = {t.id: t for t in LasakTopic.query.all()}
    modules = {m.id: m for m in LasakModule.query.all()}
    activities = {a.id: a for a in LasakActivity.query.all()}
    kinds = [kind] if kind else list(_KINDS)
    pairs = []
    for one_kind in kinds:
        model = _KINDS[one_kind][0]
        query = model.query
        if status != 'all':
            query = query.filter(model.content_status == status)
        for row in query.order_by(model.id).all():
            module, _topic, _activity = _context(
                one_kind, row, topics, modules, activities)
            row_module_id = module.id if module else None
            if module_id is not None and row_module_id != module_id:
                continue
            if assigned is not None and row_module_id not in assigned:
                continue
            if query_text:
                haystacks = [getattr(row, 'title', None),
                             getattr(row, 'prompt', None),
                             getattr(row, 'body_md', None),
                             getattr(row, 'concept', None),
                             getattr(row, 'instructions', None)]
                if not any(h and query_text in h.lower()
                           for h in haystacks):
                    continue
            pairs.append((one_kind, row, module))
    kind_order = {name: i for i, name in enumerate(_KINDS)}
    pairs.sort(key=lambda p: (p[2].number if p[2] else 999,
                              kind_order[p[0]], p[1].id))
    total = len(pairs)
    start = (page - 1) * per_page
    page_pairs = [(k, r) for k, r, _m in pairs[start:start + per_page]]
    published, latest = _version_maps(page_pairs)
    items = [_item_dict(k, r, topics, modules, activities,
                        published, latest) for k, r in page_pairs]
    counts_by_type, counts_by_status = {}, {}
    for one_kind, row, _m in pairs:
        counts_by_type[one_kind] = counts_by_type.get(one_kind, 0) + 1
        counts_by_status[row.content_status] = \
            counts_by_status.get(row.content_status, 0) + 1
    return jsonify({
        'simulated': False,
        'trainer': _trainer_dict(admin, is_platform_admin),
        'items': items, 'total': total, 'page': page,
        'perPage': per_page,
        'totalPages': (total + per_page - 1) // per_page if total else 0,
        'countsByType': counts_by_type,
        'countsByStatus': counts_by_status,
        'filters': {'type': kind, 'status': status,
                    'moduleId': module_id, 'mine': mine,
                    'q': query_text or None},
    })


def _verification_counts(rows):
    counts = {'total': len(rows), 'draft': 0, 'verified': 0,
              'published': 0, 'archived': 0}
    for row in rows:
        state = row.content_status
        counts[state if state in counts else 'draft'] += 1
    verified_or_published = counts['verified'] + counts['published']
    counts['verifiedOrPublished'] = verified_or_published
    counts['remaining'] = counts['total'] - verified_or_published
    counts['percentVerified'] = (
        round(100.0 * verified_or_published / counts['total'], 1)
        if counts['total'] else 0.0)
    counts['percentPublished'] = (
        round(100.0 * counts['published'] / counts['total'], 1)
        if counts['total'] else 0.0)
    return counts


@lasak_increment8_bp.route('/trainer/progress', methods=['GET'])
def trainer_progress():
    """Per-module verification progress + totals. ``mine=1`` limits
    to modules assigned to the caller."""
    admin, is_platform_admin, err = _trainer_or_error()
    if err:
        return err
    mine = _truthy(request.args.get('mine'))
    assigned = set(_assigned_module_ids(admin)) if mine else None
    modules = LasakModule.query.order_by(LasakModule.number,
                                         LasakModule.id).all()
    topics = LasakTopic.query.all()
    lessons = LasakLesson.query.all()
    activities = LasakActivity.query.all()
    questions = LasakActivityQuestion.query.all()
    assignments = LasakAssignment.query.all()
    topic_module = {t.id: t.module_id for t in topics}
    activity_module = {a.id: a.module_id for a in activities}

    def _group(rows, module_of):
        grouped = {}
        for row in rows:
            grouped.setdefault(module_of(row), []).append(row)
        return grouped

    by_module = {
        'lesson': _group(lessons, lambda r: topic_module.get(r.topic_id)),
        'question': _group(
            questions, lambda q: activity_module.get(q.activity_id)),
        'activity': _group(activities, lambda a: a.module_id),
        'assignment': _group(assignments, lambda a: a.module_id),
    }
    module_rows, all_rows = [], []
    for module in modules:
        if assigned is not None and module.id not in assigned:
            continue
        per_type = {kind: by_module[kind].get(module.id, [])
                    for kind in _KINDS}
        rows = [row for kind_rows in per_type.values()
                for row in kind_rows]
        all_rows.extend(rows)
        counts = _verification_counts(rows)
        module_rows.append({
            'moduleId': module.id, 'number': module.number,
            'code': module.code, 'title': module.title,
            'assignedToMe': module.id in _assigned_module_ids(admin),
            'counts': counts,
            'byType': {kind: _verification_counts(kind_rows)
                       for kind, kind_rows in per_type.items()},
            'percentVerified': counts['percentVerified'],
            'percentPublished': counts['percentPublished'],
            'remaining': counts['remaining'],
        })
    totals = _verification_counts(all_rows)
    return jsonify({
        'simulated': False,
        'trainer': _trainer_dict(admin, is_platform_admin),
        'modules': module_rows,
        'totals': totals,
        'percentVerified': totals['percentVerified'],
        'percentPublished': totals['percentPublished'],
        'remaining': totals['remaining'],
    })


# ------------------------------------------------- action / edit / history
@lasak_increment8_bp.route('/trainer/items/<item_type>/<int:item_id>/action',
                           methods=['POST'])
def trainer_item_action(item_type, item_id):
    """{action: verify|publish|reject|unpublish, note}. 409 on an
    invalid transition; reject requires a note. Records a version
    snapshot + audit row."""
    admin, _is_admin, err = _trainer_or_error()
    if err:
        return err
    kind = _normalise_kind(item_type)
    if kind is None:
        return _error(f'type must be one of {sorted(_KINDS)}', 400)
    row = _get_item(kind, item_id)
    if not row:
        return _error(f'{kind.capitalize()} not found', 404)
    data = request.get_json(silent=True) or {}
    action = data.get('action')
    if action not in _VERIFY_TRANSITIONS:
        return _error('action must be one of '
                      f'{sorted(_VERIFY_TRANSITIONS)}', 400)
    note = data.get('note')
    if note is not None and (not isinstance(note, str)
                             or len(note) > 2000):
        return _error('note must be text up to 2000 characters', 400)
    note = note.strip() if isinstance(note, str) else None
    if action == 'reject' and not note:
        return _error('A note is required when rejecting content', 400)
    sources, target = _VERIFY_TRANSITIONS[action]
    previous = row.content_status
    if previous not in sources:
        return _error(
            f'Cannot {action} content in state {previous!r}; '
            f'allowed actions: {_allowed_actions(previous) or "none"}',
            409, action=action, contentStatus=previous,
            allowedActions=_allowed_actions(previous))
    before = _snapshot(kind, row)
    row.content_status = target
    if note:
        row.verification_note = note
    if action == 'verify':
        row.verified_by = _actor_id(admin)
        row.verified_at = datetime.utcnow()
    elif action == 'publish':
        if hasattr(row, 'status'):
            row.status = 'published'
        if row.verified_by is None:
            row.verified_by = _actor_id(admin)
            row.verified_at = datetime.utcnow()
    elif action == 'unpublish':
        if hasattr(row, 'status'):
            row.status = 'draft'
    elif action == 'reject':
        if hasattr(row, 'status'):
            row.status = 'draft'
        row.verified_by = None
        row.verified_at = None
    if hasattr(row, 'updated_at'):
        row.updated_at = datetime.utcnow()
    version_no = _record_version(
        kind, row, before, _actor_id(admin),
        note or f'{action}: {previous} -> {target}')
    _audit(admin, f'trainer.content.{action}', _KINDS[kind][1], row.id,
           {'kind': kind, 'from': previous, 'to': target,
            'status': getattr(row, 'status', None), 'note': note,
            'versionNo': version_no})
    db.session.commit()
    published, latest = _version_maps([(kind, row)])
    return jsonify({
        'simulated': False, 'type': kind, 'kind': kind, 'id': row.id,
        'action': action, 'previousContentStatus': previous,
        'contentStatus': row.content_status,
        'status': getattr(row, 'status', None),
        'allowedActions': _allowed_actions(row.content_status),
        'versionNo': version_no,
        'item': _item_dict(kind, row, published_snapshots=published,
                           latest_versions=latest),
    })


@lasak_increment8_bp.route('/trainer/items/<item_type>/<int:item_id>',
                           methods=['PATCH'])
def trainer_item_patch(item_type, item_id):
    """Inline edit of whitelisted fields (see _EDITABLE; camelCase
    aliases accepted). Unknown fields are 400. A real change records
    a version snapshot + audit and resets content_status to 'draft'
    (visibility unchanged) so edited content is re-verified."""
    admin, _is_admin, err = _trainer_or_error()
    if err:
        return err
    kind = _normalise_kind(item_type)
    if kind is None:
        return _error(f'type must be one of {sorted(_KINDS)}', 400)
    row = _get_item(kind, item_id)
    if not row:
        return _error(f'{kind.capitalize()} not found', 404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return _error('Provide fields to update', 400)
    cleaned, errors = _validate_fields(kind, data)
    if errors:
        return _error('Invalid fields', 400, errors=errors)
    before = _snapshot(kind, row)
    changed = []
    for attr, value in cleaned.items():
        if getattr(row, attr) != value:
            setattr(row, attr, value)
            changed.append(attr)
    if not changed:
        published, latest = _version_maps([(kind, row)])
        return jsonify({
            'simulated': False, 'type': kind, 'id': row.id,
            'changedFields': [], 'versionNo': latest.get((kind, row.id)),
            'contentStatus': row.content_status,
            'item': _item_dict(kind, row,
                               published_snapshots=published,
                               latest_versions=latest)})
    previous_status = row.content_status
    if row.content_status in ('verified', 'published'):
        row.content_status = 'draft'
        row.verified_by = None
        row.verified_at = None
    if hasattr(row, 'updated_at'):
        row.updated_at = datetime.utcnow()
    version_no = _record_version(
        kind, row, before, _actor_id(admin),
        f'inline edit: {", ".join(sorted(changed))}')
    _audit(admin, 'trainer.content.update', _KINDS[kind][1], row.id,
           {'kind': kind, 'changedFields': sorted(changed),
            'contentStatusFrom': previous_status,
            'contentStatusTo': row.content_status,
            'versionNo': version_no})
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error('Edit conflicts with existing content', 409)
    published, latest = _version_maps([(kind, row)])
    return jsonify({
        'simulated': False, 'type': kind, 'kind': kind, 'id': row.id,
        'changedFields': sorted(changed), 'versionNo': version_no,
        'contentStatus': row.content_status,
        'item': _item_dict(kind, row, published_snapshots=published,
                           latest_versions=latest)})


@lasak_increment8_bp.route(
    '/trainer/items/<item_type>/<int:item_id>/versions', methods=['GET'])
def trainer_item_versions(item_type, item_id):
    """Version history (newest first) with per-version diff summary
    against the previous version."""
    _admin, _is_admin, err = _trainer_or_error()
    if err:
        return err
    kind = _normalise_kind(item_type)
    if kind is None:
        return _error(f'type must be one of {sorted(_KINDS)}', 400)
    row = _get_item(kind, item_id)
    if not row:
        return _error(f'{kind.capitalize()} not found', 404)
    versions = (LasakContentVersion.query
                .filter_by(entity_type=_KINDS[kind][1], entity_id=row.id)
                .order_by(LasakContentVersion.version_no).all())
    out = []
    previous_snapshot = {}
    for version in versions:
        snap = version.snapshot_dict()
        out.append({
            'versionNo': version.version_no,
            'changedBy': version.changed_by,
            'changeNote': version.change_note,
            'createdAt': _iso(version.created_at),
            'snapshot': snap,
            'changedFields': _diff(previous_snapshot, snap),
        })
        previous_snapshot = snap
    out.reverse()
    return jsonify({'simulated': False, 'type': kind, 'kind': kind,
                    'id': row.id, 'versions': out,
                    'total': len(out)})


# ------------------------------------------------------------ export
def _export_item(kind, row, topics, modules, activities):
    module, topic, activity = _context(kind, row, topics, modules,
                                       activities)
    snap = _snapshot(kind, row)
    fields = {attr: snap.get(attr) for attr in _EDITABLE[kind]}
    for attr in _CREATE_FIELDS[kind]:
        fields[attr] = snap.get(attr)
    item = {
        'type': kind,
        'key': _stable_key(kind, row, module, topic, activity),
        'moduleNumber': module.number if module else None,
        'moduleCode': module.code if module else None,
        'topicSlug': topic.slug if topic else None,
        'status': snap.get('status'),
        'contentStatus': row.content_status,
        'fields': fields,
    }
    if kind == 'question':
        item['activityKey'] = _stable_key('activity', activity, module,
                                          topic) if activity else None
    if kind == 'lesson':
        # Video metadata travels with the pack; import applies it
        # through the same allowlist validation as the video PATCH.
        item['video'] = {
            'url': row.video_url,
            'provider': getattr(row, 'video_provider', None),
            'durationSeconds': getattr(row, 'video_duration_seconds',
                                       None),
            'chapters': getattr(row, 'video_chapters', None) or [],
            'transcript': getattr(row, 'video_transcript', None),
            'captionsUrl': getattr(row, 'captions_url', None),
        }
    return item


@lasak_increment8_bp.route('/trainer/export', methods=['GET'])
def trainer_export():
    """Content pack download. Query: module_id|moduleId (omit=all),
    format=json|csv (default json). Keys are stable across databases
    (seed_key where present, else module/topic/kind-derived)."""
    _admin, _is_admin, err = _trainer_or_error()
    if err:
        return err
    fmt = (request.args.get('format') or 'json').lower()
    if fmt not in ('json', 'csv'):
        return _error('format must be json or csv', 400)
    try:
        module_id = request.args.get('module_id',
                                     request.args.get('moduleId'))
        module_id = int(module_id) if module_id else None
    except (TypeError, ValueError):
        return _error('module_id must be an integer', 400)
    module = None
    if module_id is not None:
        module = LasakModule.query.get(module_id)
        if not module:
            return _error('Module not found', 404)
    topics = {t.id: t for t in LasakTopic.query.all()}
    modules = {m.id: m for m in LasakModule.query.all()}
    activities = {a.id: a for a in LasakActivity.query.all()}
    items = []
    for kind in ('lesson', 'activity', 'question', 'assignment'):
        model = _KINDS[kind][0]
        for row in model.query.order_by(model.id).all():
            row_module, _t, _a = _context(kind, row, topics, modules,
                                          activities)
            if module_id is not None and \
                    (row_module.id if row_module else None) != module_id:
                continue
            items.append(_export_item(kind, row, topics, modules,
                                      activities))
    stamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
    scope = f'module-{module.code}' if module else 'all-modules'
    if fmt == 'csv':
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(['type', 'key', 'module_number', 'topic_slug',
                         'activity_key', 'status', 'content_status',
                         'fields_json', 'video_json'])
        for item in items:
            writer.writerow([
                item['type'], item['key'], item['moduleNumber'],
                item['topicSlug'] or '', item.get('activityKey') or '',
                item['status'] or '', item['contentStatus'],
                json.dumps(item['fields'], default=str),
                json.dumps(item['video'], default=str)
                if 'video' in item else ''])
        return Response(
            buffer.getvalue(), mimetype='text/csv',
            headers={'Content-Disposition':
                     f'attachment; filename="lasak-content-{scope}-'
                     f'{stamp}.csv"'})
    pack = {
        'format': 'lasak-content-pack', 'version': 1,
        'exportedAt': datetime.utcnow().isoformat(),
        'module': ({'id': module.id, 'number': module.number,
                    'code': module.code, 'title': module.title}
                   if module else None),
        'items': items,
    }
    return Response(
        json.dumps(pack, indent=2, default=str),
        mimetype='application/json',
        headers={'Content-Disposition':
                 f'attachment; filename="lasak-content-{scope}-'
                 f'{stamp}.json"'})


# ------------------------------------------------------------ import
_IMPORT_ITEM_KEYS = {'type', 'key', 'moduleNumber', 'moduleCode',
                     'topicSlug', 'activityKey', 'status',
                     'contentStatus', 'fields', 'video'}
_CSV_QUESTION_COLUMNS = {'key', 'activity_key', 'prompt', 'type',
                         'options', 'correct', 'explanation',
                         'skill_code', 'difficulty', 'points',
                         'order_index'}


def _module_by_number(number):
    if isinstance(number, bool) or not isinstance(number, int):
        return None
    return LasakModule.query.filter_by(number=number).first()


def _find_activity_by_key(key, modules_by_id, topics_by_id):
    """Existing activity for a stable key, or None."""
    if not key:
        return None
    row = LasakActivity.query.filter_by(seed_key=key).first()
    if row:
        return row
    for activity in LasakActivity.query.all():
        module = modules_by_id.get(activity.module_id)
        topic = topics_by_id.get(activity.topic_id) \
            if activity.topic_id else None
        if _stable_key('activity', activity, module, topic) == key:
            return activity
    return None


def _plan_import(items):
    """Validate + resolve pack items without writing.

    Returns (ops, errors). Each op: {kind, key, fields, video,
    existing (row|None), module, topic, activity_key}. Parent
    curriculum structure (modules/topics) must already exist --
    import never creates it. Activities may be created by the same
    pack and then referenced by questions via activityKey.
    """
    modules_by_id = {m.id: m for m in LasakModule.query.all()}
    topics_by_id = {t.id: t for t in LasakTopic.query.all()}
    ops, errors = [], []
    seen_keys = set()
    for index, item in enumerate(items):
        label = f'items[{index}]'
        if not isinstance(item, dict):
            errors.append(f'{label}: must be an object')
            continue
        unknown = set(item) - _IMPORT_ITEM_KEYS
        if unknown:
            errors.append(f'{label}: unknown keys {sorted(unknown)} '
                          f'(allowed: {sorted(_IMPORT_ITEM_KEYS)})')
            continue
        kind = _normalise_kind(item.get('type') or '')
        if kind is None:
            errors.append(f'{label}: type must be one of '
                          f'{sorted(_KINDS)}')
            continue
        key = item.get('key')
        if not isinstance(key, str) or not key.strip() \
                or len(key) > 200:
            errors.append(f'{label}: key must be text (<=200 chars)')
            continue
        if (kind, key) in seen_keys:
            errors.append(f'{label}: duplicate key {key!r} in pack')
            continue
        seen_keys.add((kind, key))
        # status/contentStatus in the pack are informational only and
        # are NEVER applied (no privilege escalation); validate shape.
        for field in ('status', 'contentStatus'):
            if item.get(field) is not None and \
                    item[field] not in VERIFICATION_STATUSES:
                errors.append(f'{label}: {field} must be one of '
                              f'{list(VERIFICATION_STATUSES)}')
        fields = item.get('fields')
        if not isinstance(fields, dict):
            errors.append(f'{label}: fields must be an object')
            continue
        cleaned, field_errors = _validate_fields(kind, fields,
                                                 creating=True)
        errors.extend(f'{label} ({key}): {e}' for e in field_errors)
        if field_errors:
            continue
        module = _module_by_number(item.get('moduleNumber'))
        if kind != 'question' and module is None:
            errors.append(f'{label} ({key}): moduleNumber '
                          f'{item.get("moduleNumber")!r} not found; '
                          'import does not create modules')
            continue
        topic = None
        if item.get('topicSlug'):
            if module is None:
                errors.append(f'{label} ({key}): topicSlug needs a '
                              'valid moduleNumber')
                continue
            topic = LasakTopic.query.filter_by(
                module_id=module.id, slug=item['topicSlug']).first()
            if topic is None:
                errors.append(f'{label} ({key}): topic '
                              f'{item["topicSlug"]!r} not found in '
                              f'module {module.number}; import does '
                              'not create topics')
                continue
        video = item.get('video')
        if video is not None:
            if kind != 'lesson':
                errors.append(f'{label} ({key}): video only applies '
                              'to lessons')
                continue
            if not isinstance(video, dict):
                errors.append(f'{label} ({key}): video must be an '
                              'object')
                continue
            _cleaned_video, video_err = _validate_video_payload(
                video, existing_duration=None)
            if video_err:
                errors.append(f'{label} ({key}): video {video_err}')
                continue
        existing = None
        activity_key = item.get('activityKey')
        if kind == 'lesson':
            if topic is None:
                errors.append(f'{label} ({key}): lesson needs '
                              'topicSlug')
                continue
            lesson_kind = cleaned.get('kind')
            if not lesson_kind:
                errors.append(f'{label} ({key}): fields.kind is '
                              'required for lessons')
                continue
            existing = LasakLesson.query.filter_by(
                topic_id=topic.id, kind=lesson_kind).first()
            if 'title' not in cleaned and existing is None:
                errors.append(f'{label} ({key}): fields.title is '
                              'required to create a lesson')
                continue
        elif kind == 'activity':
            existing = _find_activity_by_key(key, modules_by_id,
                                             topics_by_id)
            if existing is None:
                if not cleaned.get('kind'):
                    errors.append(f'{label} ({key}): fields.kind is '
                                  'required to create an activity')
                    continue
                if 'title' not in cleaned:
                    errors.append(f'{label} ({key}): fields.title is '
                                  'required to create an activity')
                    continue
        elif kind == 'assignment':
            existing = LasakAssignment.query.filter_by(
                seed_key=key).first()
            if existing is None and 'title' in cleaned:
                for candidate in LasakAssignment.query.filter_by(
                        module_id=module.id).all():
                    if _stable_key('assignment', candidate,
                                   module) == key:
                        existing = candidate
                        break
            if existing is None and 'title' not in cleaned:
                errors.append(f'{label} ({key}): fields.title is '
                              'required to create an assignment')
                continue
        elif kind == 'question':
            if not activity_key or not isinstance(activity_key, str):
                errors.append(f'{label} ({key}): activityKey is '
                              'required for questions')
                continue
            activity = _find_activity_by_key(activity_key,
                                             modules_by_id,
                                             topics_by_id)
            if activity is not None:
                module = modules_by_id.get(activity.module_id)
                topic = topics_by_id.get(activity.topic_id) \
                    if activity.topic_id else None
                order_index = cleaned.get('order_index')
                if order_index is not None:
                    existing = (LasakActivityQuestion.query
                                .filter_by(activity_id=activity.id,
                                           order_index=order_index)
                                .order_by(LasakActivityQuestion.id)
                                .first())
            # activity None here may still be created by this pack;
            # resolved again at apply time / counted as create.
            if existing is None and 'prompt' not in cleaned:
                errors.append(f'{label} ({key}): fields.prompt is '
                              'required to create a question')
                continue
            if existing is None and 'type' not in cleaned:
                cleaned['type'] = 'mcq'
        ops.append({'kind': kind, 'key': key, 'fields': cleaned,
                    'video': video, 'existing': existing,
                    'module': module, 'topic': topic,
                    'activity_key': activity_key})
    # Questions referencing an activity that neither exists nor is in
    # the pack are errors (checked after all items are planned).
    pack_activity_keys = {op['key'] for op in ops
                          if op['kind'] == 'activity'}
    for op in ops:
        if op['kind'] == 'question' and op['existing'] is None:
            activity = _find_activity_by_key(op['activity_key'],
                                             modules_by_id,
                                             topics_by_id)
            if activity is None and \
                    op['activity_key'] not in pack_activity_keys:
                errors.append(
                    f'question ({op["key"]}): activityKey '
                    f'{op["activity_key"]!r} not found and not in pack')
    return ops, errors


def _op_diff(op):
    """Changed field names if this op were applied (dry-run diff)."""
    existing = op['existing']
    if existing is None:
        return sorted(op['fields'].keys())
    before = _snapshot(op['kind'], existing)
    return sorted(attr for attr, value in op['fields'].items()
                  if before.get(attr) != value)


def _apply_import(ops, admin, verify_imported):
    """Apply planned ops. Returns counts dict. Caller commits."""
    counts = {'created': 0, 'updated': 0, 'unchanged': 0}
    details = []
    modules_by_id = {m.id: m for m in LasakModule.query.all()}
    topics_by_id = {t.id: t for t in LasakTopic.query.all()}
    # Activities first so questions can attach to pack-created ones.
    order = {'activity': 0, 'lesson': 1, 'assignment': 2,
             'question': 3}
    for op in sorted(ops, key=lambda o: order[o['kind']]):
        kind, fields = op['kind'], dict(op['fields'])
        row = op['existing']
        created = row is None
        before = None if created else _snapshot(kind, row)
        if created:
            if kind == 'lesson':
                row = LasakLesson(topic_id=op['topic'].id,
                                  status='draft',
                                  content_status='draft')
            elif kind == 'activity':
                row = LasakActivity(
                    module_id=op['module'].id,
                    topic_id=op['topic'].id if op['topic'] else None,
                    seed_key=op['key'][:120], status='draft',
                    content_status='draft')
            elif kind == 'assignment':
                row = LasakAssignment(module_id=op['module'].id,
                                      seed_key=op['key'][:120],
                                      status='draft',
                                      content_status='draft')
            elif kind == 'question':
                activity = _find_activity_by_key(
                    op['activity_key'], modules_by_id, topics_by_id)
                if activity is None:
                    raise ValueError(
                        f'activityKey {op["activity_key"]!r} '
                        'unresolvable at apply time')
                row = LasakActivityQuestion(
                    activity_id=activity.id, content_status='draft')
            db.session.add(row)
        changed = []
        for attr, value in fields.items():
            if created or getattr(row, attr) != value:
                setattr(row, attr, value)
                changed.append(attr)
        if kind == 'lesson' and op.get('video'):
            cleaned_video, _err = _validate_video_payload(
                op['video'],
                existing_duration=getattr(
                    row, 'video_duration_seconds', None)
                if not created else None)
            for attr, value in (cleaned_video or {}).items():
                if created or getattr(row, attr) != value:
                    setattr(row, attr, value)
                    changed.append(attr)
        if not created and not changed:
            counts['unchanged'] += 1
            details.append({'type': kind, 'key': op['key'],
                            'action': 'unchanged',
                            'changedFields': []})
            continue
        # No status escalation: import lands draft, or verified only
        # with the explicit verifyImported flag. Never published.
        row.content_status = 'verified' if verify_imported else 'draft'
        if verify_imported:
            row.verified_by = _actor_id(admin)
            row.verified_at = datetime.utcnow()
        else:
            row.verified_by = None
            row.verified_at = None
        if hasattr(row, 'updated_at'):
            row.updated_at = datetime.utcnow()
        db.session.flush()
        version_no = _record_version(
            kind, row, before, _actor_id(admin),
            f'import {"create" if created else "update"}: '
            f'{", ".join(sorted(changed))}')
        counts['created' if created else 'updated'] += 1
        details.append({'type': kind, 'key': op['key'],
                        'action': 'created' if created else 'updated',
                        'changedFields': sorted(changed),
                        'contentStatus': row.content_status,
                        'versionNo': version_no})
    return counts, details


def _csv_questions_to_items(csv_text):
    """Parse the questions CSV format into pack items.
    Returns (items, errors)."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        return None, ['csv: header row is required']
    unknown = set(reader.fieldnames) - _CSV_QUESTION_COLUMNS
    if unknown:
        return None, [f'csv: unknown columns {sorted(unknown)} '
                      f'(allowed: {sorted(_CSV_QUESTION_COLUMNS)})']
    if not {'key', 'activity_key', 'prompt'} <= set(reader.fieldnames):
        return None, ['csv: key, activity_key and prompt columns '
                      'are required']
    items, errors = [], []
    for line_no, record in enumerate(reader, start=2):
        fields = {}
        for column in ('prompt', 'type', 'explanation', 'skill_code',
                       'difficulty'):
            if record.get(column):
                fields[column] = record[column]
        for column in ('points', 'order_index'):
            if record.get(column):
                try:
                    fields[column] = int(record[column])
                except ValueError:
                    errors.append(f'csv line {line_no}: {column} '
                                  'must be an integer')
        for column in ('options', 'correct'):
            if record.get(column):
                try:
                    fields[column] = json.loads(record[column])
                except ValueError:
                    errors.append(f'csv line {line_no}: {column} '
                                  'must be JSON')
        items.append({'type': 'question', 'key': record.get('key'),
                      'activityKey': record.get('activity_key'),
                      'fields': fields})
    return items, errors


@lasak_increment8_bp.route('/trainer/import', methods=['POST'])
def trainer_import():
    """Import a content pack (JSON) or questions CSV.

    JSON body: the pack itself or {pack, dryRun, verifyImported};
    CSV: {format:'csv', csv:'<text>', dryRun, verifyImported} or a
    raw text/csv body with ?dry_run=1&verify_imported=1. Strict
    validation: unknown top-level/item/field keys are rejected,
    pack status/contentStatus are never applied (no escalation
    beyond draft unless verifyImported explicitly asks for
    'verified'; import can never publish). Atomic: any error rejects
    the whole pack. Idempotent by stable key. dryRun returns diff
    counts and writes nothing (including no audit row).
    """
    admin, _is_admin, err = _trainer_or_error()
    if err:
        return err
    if request.content_length and \
            request.content_length > MAX_IMPORT_BYTES:
        return _error(f'Import payload exceeds {MAX_IMPORT_BYTES} '
                      'bytes', 413)
    dry_run = _truthy(request.args.get('dry_run')) or \
        _truthy(request.args.get('dryRun'))
    verify_imported = _truthy(request.args.get('verify_imported')) or \
        _truthy(request.args.get('verifyImported'))
    items = None
    if request.mimetype == 'text/csv':
        items, errors = _csv_questions_to_items(
            request.get_data(as_text=True) or '')
        if errors:
            return _error('Invalid CSV import', 400, errors=errors)
    else:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return _error('JSON body (content pack) is required', 400)
        dry_run = dry_run or bool(data.get('dryRun')
                                  or data.get('dry_run'))
        verify_imported = verify_imported or bool(
            data.get('verifyImported') or data.get('verify_imported'))
        if data.get('format') == 'csv' or 'csv' in data:
            if not isinstance(data.get('csv'), str):
                return _error('csv text is required', 400)
            items, errors = _csv_questions_to_items(data['csv'])
            if errors:
                return _error('Invalid CSV import', 400, errors=errors)
        else:
            pack = data.get('pack', data)
            if not isinstance(pack, dict):
                return _error('pack must be an object', 400)
            unknown = set(pack) - {'format', 'version', 'exportedAt',
                                   'module', 'items'}
            if unknown:
                return _error('Unknown pack keys '
                              f'{sorted(unknown)}', 400)
            if pack.get('format') not in (None, 'lasak-content-pack'):
                return _error('pack.format must be '
                              '"lasak-content-pack"', 400)
            items = pack.get('items')
    if not isinstance(items, list) or not items:
        return _error('pack.items must be a non-empty list', 400)
    if len(items) > MAX_IMPORT_ITEMS:
        return _error(f'pack.items exceeds {MAX_IMPORT_ITEMS} items',
                      400)
    ops, errors = _plan_import(items)
    if errors:
        return _error('Import validation failed; nothing applied',
                      400, errors=errors)
    if dry_run:
        details, counts = [], {'created': 0, 'updated': 0,
                               'unchanged': 0}
        for op in ops:
            changed = _op_diff(op)
            if op['existing'] is None:
                action = 'created'
            elif changed:
                action = 'updated'
            else:
                action = 'unchanged'
            counts[action] += 1
            details.append({'type': op['kind'], 'key': op['key'],
                            'action': action,
                            'changedFields': changed})
        return jsonify({'simulated': False, 'dryRun': True,
                        'verifyImported': verify_imported,
                        'counts': counts, 'items': details})
    try:
        counts, details = _apply_import(ops, admin, verify_imported)
    except (ValueError, IntegrityError) as exc:
        db.session.rollback()
        return _error(f'Import failed; nothing applied: {exc}', 409)
    _audit(admin, 'trainer.content.import', 'lasak_content_pack', None,
           {'counts': counts, 'verifyImported': verify_imported,
            'keys': [d['key'] for d in details]})
    db.session.commit()
    return jsonify({'simulated': False, 'dryRun': False,
                    'verifyImported': verify_imported,
                    'counts': counts, 'items': details})


# ------------------------------------------------------- trainer assignments
def _assignment_dict(row):
    trainer = Admin.query.get(row.trainer_id)
    module = LasakModule.query.get(row.module_id)
    return {
        'id': row.id, 'trainerId': row.trainer_id,
        'trainerUsername': trainer.username if trainer else None,
        'trainerName': trainer.name if trainer else None,
        'isTrainer': bool(getattr(trainer, 'is_trainer', False))
        if trainer else False,
        'moduleId': row.module_id,
        'moduleNumber': module.number if module else None,
        'moduleCode': module.code if module else None,
        'moduleTitle': module.title if module else None,
        'assignedBy': row.assigned_by,
        'createdAt': _iso(row.created_at),
    }


@lasak_increment8_bp.route('/trainer/assignments', methods=['GET'])
def trainer_assignments_list():
    """Trainers see their own assignments; platform admins see all
    (optional ?trainerId= filter, ?mine=1 for their own)."""
    admin, is_platform_admin, err = _trainer_or_error()
    if err:
        return err
    query = LasakTrainerModuleAssignment.query
    if is_platform_admin and not _truthy(request.args.get('mine')):
        trainer_id = request.args.get('trainerId',
                                      request.args.get('trainer_id'))
        if trainer_id:
            try:
                query = query.filter_by(trainer_id=int(trainer_id))
            except (TypeError, ValueError):
                return _error('trainerId must be an integer', 400)
    else:
        if admin is None:
            return jsonify({'simulated': False, 'assignments': []})
        query = query.filter_by(trainer_id=admin.id)
    rows = query.order_by(LasakTrainerModuleAssignment.module_id,
                          LasakTrainerModuleAssignment.id).all()
    return jsonify({'simulated': False,
                    'assignments': [_assignment_dict(r) for r in rows]})


@lasak_increment8_bp.route('/trainer/assignments', methods=['POST'])
def trainer_assignments_create():
    """Admin only. {trainerId, moduleId} or {trainerId, moduleIds}.
    Idempotent: re-assigning returns the existing row (200). The
    trainer must have is_trainer (or be a platform admin row)."""
    admin, err = _admin_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    trainer_id = data.get('trainerId', data.get('trainer_id'))
    module_ids = data.get('moduleIds', data.get('module_ids'))
    if module_ids is None:
        single = data.get('moduleId', data.get('module_id'))
        module_ids = [single] if single is not None else []
    if isinstance(trainer_id, bool) or not isinstance(trainer_id, int):
        return _error('trainerId must be an integer', 400)
    if not isinstance(module_ids, list) or not module_ids or \
            any(isinstance(m, bool) or not isinstance(m, int)
                for m in module_ids):
        return _error('moduleId/moduleIds must be integer(s)', 400)
    trainer = Admin.query.get(trainer_id)
    if not trainer:
        return _error('Trainer account not found', 404)
    if not getattr(trainer, 'is_trainer', False) and \
            (trainer.role or '') not in ADMIN_ROLES:
        return _error('Account does not have the trainer permission '
                      '(is_trainer); grant it before assigning '
                      'modules', 400)
    created_any = False
    out = []
    for module_id in module_ids:
        module = LasakModule.query.get(module_id)
        if not module:
            db.session.rollback()
            return _error(f'Module {module_id} not found', 404)
        row = LasakTrainerModuleAssignment.query.filter_by(
            trainer_id=trainer_id, module_id=module_id).first()
        if row is None:
            row = LasakTrainerModuleAssignment(
                trainer_id=trainer_id, module_id=module_id,
                assigned_by=_actor_id(admin))
            db.session.add(row)
            db.session.flush()
            created_any = True
            _audit(admin, 'trainer.assignment.create',
                   'lasak_trainer_module_assignment', row.id,
                   {'trainerId': trainer_id, 'moduleId': module_id})
        out.append(_assignment_dict(row))
    db.session.commit()
    return jsonify({'simulated': False, 'assignments': out,
                    'assignment': out[0] if out else None}), \
        (201 if created_any else 200)


@lasak_increment8_bp.route('/trainer/assignments/<int:assignment_id>',
                           methods=['DELETE'])
def trainer_assignments_delete(assignment_id):
    """Admin only."""
    admin, err = _admin_or_error()
    if err:
        return err
    row = LasakTrainerModuleAssignment.query.get(assignment_id)
    if not row:
        return _error('Assignment not found', 404)
    snapshot = {'trainerId': row.trainer_id, 'moduleId': row.module_id}
    _audit(admin, 'trainer.assignment.delete',
           'lasak_trainer_module_assignment', row.id, snapshot)
    db.session.delete(row)
    db.session.commit()
    return jsonify({'simulated': False, 'deleted': True,
                    'id': assignment_id, **snapshot})


# ------------------------------------------------------------------ video
def _parse_video_url(url):
    """(provider, embed_url, video_id) or None if not allowlisted.

    Allowlist: https YouTube/Vimeo hosts, or a direct https
    .mp4/.webm file on any host. http, javascript:, data:,
    credentials-in-URL and unknown embed hosts are rejected.
    """
    if not isinstance(url, str) or len(url) > 500:
        return None
    if url != url.strip() or any(ord(c) < 32 for c in url):
        return None
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.username or parsed.password:
        return None
    host = (parsed.hostname or '').lower()
    if not host:
        return None
    if host in YOUTUBE_HOSTS:
        video_id = None
        if host == 'youtu.be':
            video_id = parsed.path.strip('/').split('/')[0]
        else:
            query = parse_qs(parsed.query)
            if query.get('v'):
                video_id = query['v'][0]
            else:
                parts = [p for p in parsed.path.split('/') if p]
                if len(parts) >= 2 and parts[0] in (
                        'embed', 'shorts', 'live', 'v'):
                    video_id = parts[1]
        if not video_id or not re.fullmatch(r'[A-Za-z0-9_-]{6,20}',
                                            video_id):
            return None
        return ('youtube',
                f'https://www.youtube-nocookie.com/embed/{video_id}',
                video_id)
    if host in VIMEO_HOSTS:
        parts = [p for p in parsed.path.split('/') if p]
        video_id = None
        if parts and parts[-1].isdigit():
            video_id = parts[-1]
        if not video_id:
            return None
        return ('vimeo',
                f'https://player.vimeo.com/video/{video_id}', video_id)
    if parsed.path.lower().endswith(('.mp4', '.webm')):
        return ('direct', url, None)
    return None


def _validate_chapters(chapters, duration):
    """(cleaned, error). Sorted, within duration when known."""
    if chapters is None:
        return [], None
    if not isinstance(chapters, list) or len(chapters) > MAX_CHAPTERS:
        return None, f'chapters must be a list of at most {MAX_CHAPTERS}'
    cleaned = []
    previous = None
    for entry in chapters:
        if not isinstance(entry, dict):
            return None, 'each chapter must be an object'
        unknown = set(entry) - {'startSeconds', 'start_seconds',
                                'start', 'title'}
        if unknown:
            return None, f'chapter has unknown keys {sorted(unknown)}'
        start = entry.get('startSeconds', entry.get(
            'start_seconds', entry.get('start')))
        title = entry.get('title')
        if isinstance(start, bool) or \
                not isinstance(start, (int, float)):
            return None, 'chapter startSeconds must be a number'
        if start < 0:
            return None, 'chapter startSeconds must be >= 0'
        if duration and start > duration:
            return None, ('chapter startSeconds must be within the '
                          'video duration')
        if previous is not None and start <= previous:
            return None, 'chapters must be sorted by startSeconds'
        if not isinstance(title, str) or not title.strip() \
                or len(title) > 200:
            return None, 'chapter title must be non-empty text (<=200)'
        previous = start
        cleaned.append({'startSeconds': start,
                        'title': title.strip()})
    return cleaned, None


def _validate_video_payload(data, existing_duration=None):
    """Validate a video payload dict (PATCH body or import video).

    Returns (cleaned_attr_dict, error_message). Only keys present in
    ``data`` are returned, except url which also sets the derived
    provider. ``url: null/''`` clears the video.
    """
    if not isinstance(data, dict):
        return None, 'video payload must be an object'
    allowed = {'url', 'videoUrl', 'video_url', 'provider',
               'videoProvider', 'duration', 'durationSeconds',
               'video_duration_seconds', 'chapters', 'videoChapters',
               'video_chapters', 'transcript', 'videoTranscript',
               'video_transcript', 'captionsUrl', 'captions_url'}
    unknown = set(data) - allowed
    if unknown:
        return None, f'unknown video fields {sorted(unknown)}'
    cleaned = {}

    def _pick(*names):
        for name in names:
            if name in data:
                return True, data[name]
        return False, None

    has_url, url = _pick('url', 'videoUrl', 'video_url')
    provider = None
    if has_url:
        if url in (None, ''):
            cleaned['video_url'] = None
            cleaned['video_provider'] = None
        else:
            parsed = _parse_video_url(url)
            if parsed is None:
                return None, ('url must be an https YouTube, Vimeo, '
                              'or direct .mp4/.webm URL')
            provider = parsed[0]
            cleaned['video_url'] = url
            cleaned['video_provider'] = provider
    has_provider, given_provider = _pick('provider', 'videoProvider')
    if has_provider and given_provider is not None:
        if given_provider not in ('youtube', 'vimeo', 'direct'):
            return None, 'provider must be youtube, vimeo or direct'
        if provider and given_provider != provider:
            return None, ('provider does not match the URL '
                          f'(derived: {provider})')
        if not has_url:
            cleaned['video_provider'] = given_provider
    has_duration, duration = _pick('duration', 'durationSeconds',
                                   'video_duration_seconds')
    if has_duration:
        if duration is None:
            cleaned['video_duration_seconds'] = None
            duration = None
        else:
            if isinstance(duration, bool) or \
                    not isinstance(duration, (int, float)) or \
                    not 0 < duration <= MAX_VIDEO_DURATION_SECONDS:
                return None, ('durationSeconds must be a number '
                              f'between 1 and '
                              f'{MAX_VIDEO_DURATION_SECONDS}')
            duration = int(round(duration))
            cleaned['video_duration_seconds'] = duration
    else:
        duration = existing_duration
    has_chapters, chapters = _pick('chapters', 'videoChapters',
                                   'video_chapters')
    if has_chapters:
        cleaned_chapters, err = _validate_chapters(chapters, duration)
        if err:
            return None, err
        cleaned['video_chapters'] = cleaned_chapters
    has_transcript, transcript = _pick('transcript', 'videoTranscript',
                                       'video_transcript')
    if has_transcript:
        if transcript is not None and (
                not isinstance(transcript, str)
                or len(transcript) > MAX_TRANSCRIPT_CHARS):
            return None, (f'transcript must be text up to '
                          f'{MAX_TRANSCRIPT_CHARS} characters')
        cleaned['video_transcript'] = transcript
    has_captions, captions = _pick('captionsUrl', 'captions_url')
    if has_captions:
        if captions in (None, ''):
            cleaned['captions_url'] = None
        else:
            parsed = urlparse(captions) \
                if isinstance(captions, str) else None
            if not parsed or parsed.scheme != 'https' \
                    or not parsed.hostname or parsed.username \
                    or parsed.password or len(captions) > 500:
                return None, 'captionsUrl must be an https URL'
            cleaned['captions_url'] = captions
    return cleaned, None


def _video_dict(lesson):
    """Student-facing video info, or None when no playable video.

    A legacy video_url that fails today's allowlist is reported as
    no video rather than handed to the client to embed.
    """
    if not lesson.video_url:
        return None
    parsed = _parse_video_url(lesson.video_url)
    if parsed is None:
        return None
    provider, embed_url, video_id = parsed
    return {
        'url': lesson.video_url,
        'provider': getattr(lesson, 'video_provider', None) or provider,
        'embedUrl': embed_url,
        'videoId': video_id,
        'durationSeconds': getattr(lesson, 'video_duration_seconds',
                                   None),
        'chapters': getattr(lesson, 'video_chapters', None) or [],
        'transcript': getattr(lesson, 'video_transcript', None),
        'captionsUrl': getattr(lesson, 'captions_url', None),
    }


def _progress_dict(progress):
    if progress is None:
        return None
    position = progress.watched_seconds or 0
    return {
        'positionSeconds': position,
        'resumePositionSeconds': 0 if progress.completed else position,
        'durationSeconds': progress.duration_seconds or None,
        'percent': progress.percent or 0,
        'completed': bool(progress.completed),
        'updatedAt': _iso(progress.updated_at),
    }


@lasak_increment8_bp.route('/trainer/lessons/<int:lesson_id>/video',
                           methods=['PATCH'])
def trainer_lesson_video_patch(lesson_id):
    """Attach/update lesson video metadata (trainer/admin).

    Body: {url, durationSeconds, chapters:[{startSeconds,title}],
    transcript, captionsUrl}. Records version + audit."""
    admin, _is_admin, err = _trainer_or_error()
    if err:
        return err
    lesson = LasakLesson.query.get(lesson_id)
    if not lesson:
        return _error('Lesson not found', 404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return _error('Provide video fields to update', 400)
    cleaned, video_err = _validate_video_payload(
        data, existing_duration=getattr(
            lesson, 'video_duration_seconds', None))
    if video_err:
        return _error(video_err, 400)
    before = _snapshot('lesson', lesson)
    changed = []
    for attr, value in cleaned.items():
        if getattr(lesson, attr) != value:
            setattr(lesson, attr, value)
            changed.append(attr)
    if not changed:
        return jsonify({'simulated': False, 'lessonId': lesson.id,
                        'changedFields': [],
                        'video': _video_dict(lesson)})
    lesson.updated_at = datetime.utcnow()
    version_no = _record_version(
        'lesson', lesson, before, _actor_id(admin),
        f'video update: {", ".join(sorted(changed))}')
    _audit(admin, 'trainer.lesson.video_update', 'lasak_lesson',
           lesson.id, {'changedFields': sorted(changed),
                       'provider': getattr(lesson, 'video_provider',
                                           None),
                       'versionNo': version_no})
    db.session.commit()
    return jsonify({'simulated': False, 'lessonId': lesson.id,
                    'changedFields': sorted(changed),
                    'versionNo': version_no,
                    'video': _video_dict(lesson)})


def _lesson_for_student(lesson_id, student):
    """(lesson, error). Published lesson in a published, unlocked
    topic (lock check skipped when no course is seeded)."""
    lesson = LasakLesson.query.get(lesson_id)
    if not lesson or lesson.status != 'published':
        return None, _error('Lesson not found', 404)
    topic = LasakTopic.query.get(lesson.topic_id)
    if not topic or topic.status != 'published':
        return None, _error('Lesson not found', 404)
    try:
        from lasak_service import (compute_states, ensure_enrolment,
                                   get_course)
        course = get_course()
        if course is not None:
            ensure_enrolment(student, course)
            _module_states, topic_states = compute_states(student,
                                                          course)
            if topic_states.get(topic.id) == 'locked':
                return None, _error(
                    'Topic is locked. Complete the previous '
                    'topic/module first.', 403)
    except Exception:
        db.session.rollback()
    return lesson, None


@lasak_increment8_bp.route('/lessons/<int:lesson_id>/video',
                           methods=['GET'])
def lesson_video(lesson_id):
    """Student: provider/embed info, chapters, transcript and own
    resume position. Honest empty state when no video is attached.
    Trainers/admins may preview any lesson (no progress)."""
    if current_identity() is None:
        return _error('Authentication required', 401)
    if current_role() == 'student':
        student, err = _student_or_error()
        if err:
            return err
        lesson, err = _lesson_for_student(lesson_id, student)
        if err:
            return err
        progress = LasakVideoProgress.query.filter_by(
            student_id=student.id, lesson_id=lesson.id).first()
    else:
        _admin, _is_admin, err = _trainer_or_error()
        if err:
            return err
        lesson = LasakLesson.query.get(lesson_id)
        if not lesson:
            return _error('Lesson not found', 404)
        progress = None
    video = _video_dict(lesson)
    return jsonify({
        'simulated': False, 'lessonId': lesson.id,
        'lessonKind': lesson.kind, 'title': lesson.title,
        'hasVideo': video is not None, 'video': video,
        'progress': _progress_dict(progress),
    })


@lasak_increment8_bp.route('/lessons/<int:lesson_id>/video/progress',
                           methods=['POST'])
def lesson_video_progress(lesson_id):
    """Student reports playback position. Clamped to duration,
    monotonic (never regresses), completed at >=90%. Completing a
    'watch' lesson attempts the ordered watch step (see module
    docstring); the response reports the outcome either way."""
    student, err = _student_or_error()
    if err:
        return err
    lesson, err = _lesson_for_student(lesson_id, student)
    if err:
        return err
    data = request.get_json(silent=True) or {}
    position = data.get('positionSeconds', data.get(
        'position_seconds', data.get('watchedSeconds')))
    duration = data.get('durationSeconds', data.get(
        'duration_seconds', data.get('duration')))
    try:
        position = float(position)
    except (TypeError, ValueError):
        return _error('positionSeconds must be a number', 400)
    if position < 0:
        return _error('positionSeconds must be >= 0', 400)
    if duration is not None:
        try:
            duration = float(duration)
        except (TypeError, ValueError):
            return _error('durationSeconds must be a number', 400)
        if duration <= 0 or duration > MAX_VIDEO_DURATION_SECONDS:
            return _error('durationSeconds is out of range', 400)
    progress = LasakVideoProgress.query.filter_by(
        student_id=student.id, lesson_id=lesson.id).first()
    is_new = progress is None
    if is_new:
        progress = LasakVideoProgress(student_id=student.id,
                                      lesson_id=lesson.id)
        db.session.add(progress)
    effective_duration = duration or getattr(
        lesson, 'video_duration_seconds', None) or \
        progress.duration_seconds or None
    if effective_duration:
        position = min(position, float(effective_duration))
    was_completed = bool(progress.completed)
    # Monotonic max position: seeking backwards never loses resume.
    progress.watched_seconds = max(progress.watched_seconds or 0,
                                   position)
    if effective_duration:
        progress.duration_seconds = float(effective_duration)
        progress.percent = min(
            100.0, round(100 * progress.watched_seconds
                         / float(effective_duration), 2))
        progress.completed = progress.percent >= 90
    else:
        progress.percent = 0
        progress.completed = False
    progress.updated_at = datetime.utcnow()
    if is_new:
        record_analytics_event(
            'video.progress', student_id=student.id,
            entity_type='lasak_lesson', entity_id=lesson.id,
            metadata={'positionSeconds': progress.watched_seconds,
                      'percent': progress.percent})
    if progress.completed and not was_completed:
        record_analytics_event(
            'video.completed', student_id=student.id,
            entity_type='lasak_lesson', entity_id=lesson.id,
            metadata={'positionSeconds': progress.watched_seconds,
                      'percent': progress.percent})
    db.session.commit()

    watch_step = None
    if progress.completed and lesson.kind == 'watch':
        watch_step = {'attempted': True, 'completed': False,
                      'error': None}
        try:
            from lasak_service import ProgressionError, complete_step
            topic = LasakTopic.query.get(lesson.topic_id)
            result = complete_step(student, topic, 'watch')
            watch_step['completed'] = True
            if isinstance(result, dict):
                watch_step['xpAwarded'] = result.get('xpAwarded')
        except Exception as exc:  # step order/lock: progress is saved
            db.session.rollback()
            watch_step['error'] = str(getattr(exc, 'message', exc))
    return jsonify({
        'simulated': False, 'lessonId': lesson.id,
        'progress': _progress_dict(progress),
        'positionSeconds': progress.watched_seconds,
        'percent': progress.percent,
        'completed': bool(progress.completed),
        'watchStep': watch_step,
    })
