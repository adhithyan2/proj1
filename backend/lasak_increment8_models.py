"""LASAK Increment 8 models: trainer verification + lesson video.

Tables are namespaced ``lasak_*``. Importing this module registers
them on ``models.db.metadata`` (``app.create_app`` and
``migrations/env.py`` must import it -- coordinator registration) so
Alembic and dev/test ``create_all`` see them. Migration
``0009_increment8`` creates the same schema in managed deployments.

Increment 8 also adds columns to two existing tables owned by other
modules (``admin.is_trainer`` and the ``lasak_lessons.video_*`` /
``captions_url`` fields). Those model files are not edited by this
increment, so the columns are attached to the already-mapped classes
below via :func:`_ensure_column`. The guard makes this a no-op if a
future edit adds the columns to ``models.py`` / ``lasak_models.py``
properly. Note the usual caveat (same as Increment 7's rubric /
difficulty columns): an existing dev database built by ``create_all``
does not gain the new columns until ``alembic upgrade head`` runs (or
the dev DB is recreated), and Admin/LasakLesson queries will fail
until then because the ORM now selects the new columns.

Video progress deliberately REUSES the existing
``lasak_video_progress`` table (``LasakVideoProgress`` in
``lasak_activity_models``: student + lesson unique,
watched_seconds / duration_seconds / percent / completed) instead of
creating a second progress table. ``watched_seconds`` stores the
monotonic maximum position reached, which is also the resume
position.

``lasak_analytics_events`` is the shared append-only analytics sink
for Increment 8 (worker D builds reporting on it): ``student_id`` is
nullable for system/staff-originated events, ``event_metadata`` is
the Python attribute for the ``metadata`` column (``metadata`` is
reserved by SQLAlchemy declarative).
"""
import json
from datetime import datetime

from sqlalchemy.orm import column_property

from models import Admin, db
from lasak_models import LasakLesson


def _now():
    return datetime.utcnow()


def _ensure_column(model, name, column):
    """Attach ``column`` to an already-mapped ``model`` if absent.

    Idempotent: if the column already exists on the table (added to
    the owning model file later, or this module imported twice) the
    existing mapping is left untouched.
    """
    if name in model.__table__.columns:
        return model.__table__.columns[name]
    model.__table__.append_column(column)
    if name not in model.__mapper__.attrs:
        model.__mapper__.add_property(name, column_property(column))
    return column


# --- columns on existing tables (migration 0009 adds them in DBs) ---
# Trainer permission: a staff/faculty/college_admin Admin row with
# is_trainer=True may use the trainer verification surfaces; platform
# admins (admin/superadmin) always may. Default False: nobody gains
# trainer rights by accident.
_ensure_column(
    Admin, 'is_trainer',
    db.Column('is_trainer', db.Boolean, default=False, nullable=False,
              server_default=db.false()))

# Lesson video metadata. ``video_url`` already exists on
# lasak_lessons; these describe the playable video attached to it.
_ensure_column(
    LasakLesson, 'video_provider',
    db.Column('video_provider', db.String(20)))  # youtube|vimeo|direct
_ensure_column(
    LasakLesson, 'video_duration_seconds',
    db.Column('video_duration_seconds', db.Integer))
_ensure_column(
    LasakLesson, 'video_chapters',
    db.Column('video_chapters', db.JSON, default=list))
_ensure_column(
    LasakLesson, 'video_transcript',
    db.Column('video_transcript', db.Text))
_ensure_column(
    LasakLesson, 'captions_url',
    db.Column('captions_url', db.String(500)))


class LasakContentVersion(db.Model):
    """Append-only snapshot history for verifiable content.

    One row per recorded version of a lesson / question / activity /
    assignment. ``snapshot`` is JSON *text* (the full serialised
    field set at that version, including status/content_status) so
    history survives schema evolution of the source tables.
    ``version_no`` is per-entity, starting at 1; the first trainer
    edit/action records a pre-change baseline version so diffs are
    always computable. ``changed_by`` is an ``admin`` table id
    (trainer or platform admin), never a student id.
    """
    __tablename__ = 'lasak_content_versions'
    id = db.Column(db.Integer, primary_key=True)
    entity_type = db.Column(db.String(40), nullable=False, index=True)
    entity_id = db.Column(db.Integer, nullable=False, index=True)
    version_no = db.Column(db.Integer, nullable=False)
    snapshot = db.Column(db.Text, nullable=False)
    changed_by = db.Column(db.Integer, db.ForeignKey('admin.id'),
                           index=True)
    change_note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=_now, nullable=False,
                           index=True)
    __table_args__ = (
        db.UniqueConstraint('entity_type', 'entity_id', 'version_no',
                            name='uq_lasak_content_version'),
        db.Index('ix_lasak_content_versions_entity',
                 'entity_type', 'entity_id'),
    )

    def snapshot_dict(self):
        try:
            value = json.loads(self.snapshot or '{}')
        except (TypeError, ValueError):
            return {}
        return value if isinstance(value, dict) else {}


def record_content_version(entity_type, entity_id, snapshot,
                           changed_by=None, change_note=None):
    """Append the next version row for an entity (caller commits)."""
    latest = (db.session.query(db.func.max(
        LasakContentVersion.version_no))
        .filter_by(entity_type=entity_type, entity_id=entity_id)
        .scalar())
    # Rows added earlier in this transaction are visible to the query
    # above after autoflush; also guard against pending duplicates.
    pending = [row.version_no for row in db.session.new
               if isinstance(row, LasakContentVersion)
               and row.entity_type == entity_type
               and row.entity_id == entity_id]
    next_no = max([latest or 0] + pending) + 1
    row = LasakContentVersion(
        entity_type=entity_type, entity_id=entity_id,
        version_no=next_no,
        snapshot=json.dumps(snapshot, default=str, sort_keys=True),
        changed_by=changed_by, change_note=change_note)
    db.session.add(row)
    return row


class LasakTrainerModuleAssignment(db.Model):
    """Which modules a trainer is responsible for verifying.

    Workload organisation + the queue's ``mine=1`` filter; the
    trainer permission itself is ``admin.is_trainer`` (or platform
    admin). ``trainer_id`` / ``assigned_by`` are ``admin`` table ids.
    """
    __tablename__ = 'lasak_trainer_module_assignments'
    id = db.Column(db.Integer, primary_key=True)
    trainer_id = db.Column(db.Integer, db.ForeignKey('admin.id'),
                           nullable=False, index=True)
    module_id = db.Column(db.Integer,
                          db.ForeignKey('lasak_modules.id'),
                          nullable=False, index=True)
    assigned_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    __table_args__ = (db.UniqueConstraint(
        'trainer_id', 'module_id',
        name='uq_lasak_trainer_module_assignment'),)


class LasakAnalyticsEvent(db.Model):
    """Append-only analytics event (shared Increment 8 sink).

    ``student_id`` nullable (staff/system events). ``entity_type`` /
    ``entity_id`` optionally point at the subject (lesson, module,
    ...). ``event_metadata`` (column ``metadata``) is a small JSON
    dict; never store secrets or answer keys in it.
    """
    __tablename__ = 'lasak_analytics_events'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           index=True)
    event_type = db.Column(db.String(60), nullable=False, index=True)
    entity_type = db.Column(db.String(40), index=True)
    entity_id = db.Column(db.Integer, index=True)
    event_metadata = db.Column('metadata', db.JSON, default=dict)
    created_at = db.Column(db.DateTime, default=_now, nullable=False,
                           index=True)


def record_analytics_event(event_type, student_id=None,
                           entity_type=None, entity_id=None,
                           metadata=None):
    """Append an analytics row (caller commits)."""
    row = LasakAnalyticsEvent(
        student_id=student_id, event_type=event_type,
        entity_type=entity_type, entity_id=entity_id,
        event_metadata=metadata or {})
    db.session.add(row)
    return row
