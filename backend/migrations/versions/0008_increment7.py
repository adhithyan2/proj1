"""LASAK Increment 7: bookmarks, assignment rubric, question difficulty.

- ``lasak_bookmarks``: per-student topic bookmarks, unique
  (student_id, topic_id), FKs to ``students`` / ``lasak_topics``.
- ``lasak_assignments.rubric``: nullable JSON (structured grading
  rubric seeded/edited by the coordinator; NULL = no rubric yet).
- ``lasak_activity_questions.difficulty``: String(20), NOT NULL,
  server default ``'medium'`` so existing questions backfill.

Robust by design (same pattern as 0007): each table/column is only
created/added when missing (inspected at runtime), so the migration
is safe on dev ``create_all`` databases that already have some of
them. Downgrade removes exactly what upgrade manages.

Revision ID: 0008_increment7
Revises: 0007_content_verification
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa


revision = '0008_increment7'
down_revision = '0007_content_verification'
branch_labels = None
depends_on = None

# table -> columns to ensure: (name, type, kwargs)
_COLUMNS = {
    'lasak_assignments': [
        ('rubric', sa.JSON(), {'nullable': True}),
    ],
    'lasak_activity_questions': [
        ('difficulty', sa.String(length=20),
         {'nullable': False, 'server_default': 'medium'}),
    ],
}


def _table_names():
    return set(sa.inspect(op.get_bind()).get_table_names())


def _existing_columns(table):
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return None
    return {column['name'] for column in inspector.get_columns(table)}


def upgrade():
    if 'lasak_bookmarks' not in _table_names():
        op.create_table(
            'lasak_bookmarks',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('student_id', sa.Integer(), nullable=False),
            sa.Column('topic_id', sa.Integer(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(['student_id'], ['students.id']),
            sa.ForeignKeyConstraint(['topic_id'], ['lasak_topics.id']),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('student_id', 'topic_id',
                                name='uq_lasak_bookmark'),
        )
        op.create_index('ix_lasak_bookmarks_student_id',
                        'lasak_bookmarks', ['student_id'])
        op.create_index('ix_lasak_bookmarks_topic_id',
                        'lasak_bookmarks', ['topic_id'])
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
    if 'lasak_bookmarks' in _table_names():
        op.drop_index('ix_lasak_bookmarks_topic_id',
                      table_name='lasak_bookmarks')
        op.drop_index('ix_lasak_bookmarks_student_id',
                      table_name='lasak_bookmarks')
        op.drop_table('lasak_bookmarks')
