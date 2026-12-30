"""LASAK Increment 8: trainer verification + lesson video.

- ``admin.is_trainer``: Boolean NOT NULL server-default false.
  Staff/faculty/college_admin rows with is_trainer=True (plus
  platform admins) may use the trainer verification surfaces.
- ``lasak_lessons`` video metadata: ``video_provider`` String(20),
  ``video_duration_seconds`` Integer, ``video_chapters`` JSON,
  ``video_transcript`` Text, ``captions_url`` String(500).
  (``video_url`` already exists; ``lasak_video_progress`` already
  exists from Increment 3 and is reused, not recreated.)
- ``lasak_content_versions``: append-only snapshot history
  (entity_type/entity_id/version_no unique, snapshot JSON text,
  changed_by FK admin.id, change_note, created_at).
- ``lasak_trainer_module_assignments``: unique (trainer_id,
  module_id), assigned_by FK admin.id.
- ``lasak_analytics_events``: append-only analytics sink
  (student_id nullable FK students.id, event_type, entity_type/id,
  metadata JSON, created_at).

Robust by design (same pattern as 0007/0008): each table/column is
only created/added when missing (inspected at runtime), so the
migration is safe on dev ``create_all`` databases that already have
some of them. Downgrade removes exactly what upgrade manages.
Postgres-compatible types throughout (Boolean server default uses
``false``, not ``0``).

Revision ID: 0009_increment8
Revises: 0008_increment7
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa


revision = '0009_increment8'
down_revision = '0008_increment7'
branch_labels = None
depends_on = None

# table -> columns to ensure: (name, type, kwargs)
_COLUMNS = {
    'admin': [
        ('is_trainer', sa.Boolean(),
         {'nullable': False, 'server_default': sa.false()}),
    ],
    'lasak_lessons': [
        ('video_provider', sa.String(length=20), {'nullable': True}),
        ('video_duration_seconds', sa.Integer(), {'nullable': True}),
        ('video_chapters', sa.JSON(), {'nullable': True}),
        ('video_transcript', sa.Text(), {'nullable': True}),
        ('captions_url', sa.String(length=500), {'nullable': True}),
    ],
}

# table -> (columns, constraints, indexes)
_TABLES = {
    'lasak_content_versions': (
        [
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('entity_type', sa.String(length=40),
                      nullable=False),
            sa.Column('entity_id', sa.Integer(), nullable=False),
            sa.Column('version_no', sa.Integer(), nullable=False),
            sa.Column('snapshot', sa.Text(), nullable=False),
            sa.Column('changed_by', sa.Integer(), nullable=True),
            sa.Column('change_note', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
        ],
        [
            sa.ForeignKeyConstraint(['changed_by'], ['admin.id']),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('entity_type', 'entity_id',
                                'version_no',
                                name='uq_lasak_content_version'),
        ],
        [
            ('ix_lasak_content_versions_entity_type', ['entity_type']),
            ('ix_lasak_content_versions_entity_id', ['entity_id']),
            ('ix_lasak_content_versions_changed_by', ['changed_by']),
            ('ix_lasak_content_versions_created_at', ['created_at']),
            ('ix_lasak_content_versions_entity',
             ['entity_type', 'entity_id']),
        ],
    ),
    'lasak_trainer_module_assignments': (
        [
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('trainer_id', sa.Integer(), nullable=False),
            sa.Column('module_id', sa.Integer(), nullable=False),
            sa.Column('assigned_by', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
        ],
        [
            sa.ForeignKeyConstraint(['trainer_id'], ['admin.id']),
            sa.ForeignKeyConstraint(['module_id'],
                                    ['lasak_modules.id']),
            sa.ForeignKeyConstraint(['assigned_by'], ['admin.id']),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint(
                'trainer_id', 'module_id',
                name='uq_lasak_trainer_module_assignment'),
        ],
        [
            ('ix_lasak_trainer_module_assignments_trainer_id',
             ['trainer_id']),
            ('ix_lasak_trainer_module_assignments_module_id',
             ['module_id']),
        ],
    ),
    'lasak_analytics_events': (
        [
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('student_id', sa.Integer(), nullable=True),
            sa.Column('event_type', sa.String(length=60),
                      nullable=False),
            sa.Column('entity_type', sa.String(length=40),
                      nullable=True),
            sa.Column('entity_id', sa.Integer(), nullable=True),
            sa.Column('metadata', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
        ],
        [
            sa.ForeignKeyConstraint(['student_id'], ['students.id']),
            sa.PrimaryKeyConstraint('id'),
        ],
        [
            ('ix_lasak_analytics_events_student_id', ['student_id']),
            ('ix_lasak_analytics_events_event_type', ['event_type']),
            ('ix_lasak_analytics_events_entity_type', ['entity_type']),
            ('ix_lasak_analytics_events_entity_id', ['entity_id']),
            ('ix_lasak_analytics_events_created_at', ['created_at']),
        ],
    ),
}


def _table_names():
    return set(sa.inspect(op.get_bind()).get_table_names())


def _existing_columns(table):
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return None
    return {column['name'] for column in inspector.get_columns(table)}


def upgrade():
    existing_tables = _table_names()
    for table, (columns, constraints, indexes) in _TABLES.items():
        if table in existing_tables:
            continue
        op.create_table(table, *(columns + constraints))
        for index_name, index_columns in indexes:
            op.create_index(index_name, table, index_columns)
    for table, columns in _COLUMNS.items():
        existing = _existing_columns(table)
        if existing is None:
            continue
        missing = [(name, type_, kwargs)
                   for name, type_, kwargs in columns
                   if name not in existing]
        if not missing:
            continue
        with op.batch_alter_table(table, schema=None) as batch_op:
            for name, type_, kwargs in missing:
                batch_op.add_column(sa.Column(name, type_, **kwargs))


def downgrade():
    for table, columns in _COLUMNS.items():
        existing = _existing_columns(table)
        if existing is None:
            continue
        present = [name for name, _t, _k in columns
                   if name in existing]
        if not present:
            continue
        with op.batch_alter_table(table, schema=None) as batch_op:
            for name in present:
                batch_op.drop_column(name)
    existing_tables = _table_names()
    for table in reversed(list(_TABLES)):
        if table not in existing_tables:
            continue
        _columns, _constraints, indexes = _TABLES[table]
        for index_name, _index_columns in indexes:
            try:
                op.drop_index(index_name, table_name=table)
            except Exception:
                # Index may be absent on create_all-built databases;
                # dropping the table below is still correct.
                pass
        op.drop_table(table)
