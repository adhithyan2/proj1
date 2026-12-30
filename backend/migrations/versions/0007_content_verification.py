"""LASAK Increment 6: content verification workflow columns.

Adds the verification state + reviewer record used by the admin
content review queue:
- ``lasak_lessons``: content_status (draft/verified/published,
  backfilled 'draft' — seeded lessons stay visible via status but
  unverified), verified_by, verified_at, verification_note.
- ``lasak_activity_questions``: same four columns.
- ``lasak_activities`` / ``lasak_assignments``: verified_by,
  verified_at, verification_note (content_status already exists).

Robust by design: each column is only added when missing (inspected
at runtime), so the migration is safe if a parallel migration or a
dev ``create_all`` database already has some of them. verified_by is
a FK to ``admin.id``.

Chained after worker A's Increment 6 migration
``0006_hardening``; ``alembic upgrade head`` verified end to end on
a fresh SQLite database with both migrations present.

Revision ID: 0007_content_verification
Revises: 0006_hardening
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa


revision = '0007_content_verification'
down_revision = '0006_hardening'
branch_labels = None
depends_on = None

# table -> columns to ensure: (name, type, kwargs)
_COLUMNS = {
    'lasak_lessons': [
        ('content_status', sa.String(length=30),
         {'nullable': False, 'server_default': 'draft'}),
        ('verified_by', sa.Integer(), {'nullable': True}),
        ('verified_at', sa.DateTime(), {'nullable': True}),
        ('verification_note', sa.Text(), {'nullable': True}),
    ],
    'lasak_activity_questions': [
        ('content_status', sa.String(length=30),
         {'nullable': False, 'server_default': 'draft'}),
        ('verified_by', sa.Integer(), {'nullable': True}),
        ('verified_at', sa.DateTime(), {'nullable': True}),
        ('verification_note', sa.Text(), {'nullable': True}),
    ],
    'lasak_activities': [
        ('verified_by', sa.Integer(), {'nullable': True}),
        ('verified_at', sa.DateTime(), {'nullable': True}),
        ('verification_note', sa.Text(), {'nullable': True}),
    ],
    'lasak_assignments': [
        ('verified_by', sa.Integer(), {'nullable': True}),
        ('verified_at', sa.DateTime(), {'nullable': True}),
        ('verification_note', sa.Text(), {'nullable': True}),
    ],
}


def _existing_columns(table):
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return None
    return {column['name'] for column in inspector.get_columns(table)}


def upgrade():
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
            if any(name == 'verified_by' for name, _t, _k in missing):
                batch_op.create_foreign_key(
                    f'fk_{table}_verified_by_admin',
                    'admin', ['verified_by'], ['id'])


def downgrade():
    for table, columns in _COLUMNS.items():
        existing = _existing_columns(table)
        if existing is None:
            continue
        present = [name for name, _t, _k in columns
                   if name in existing]
        if not present:
            continue
        # Note: content_status on activities/assignments predates
        # this migration and is never in _COLUMNS for those tables,
        # so downgrade only removes what upgrade added.
        with op.batch_alter_table(table, schema=None) as batch_op:
            if 'verified_by' in present:
                try:
                    batch_op.drop_constraint(
                        f'fk_{table}_verified_by_admin',
                        type_='foreignkey')
                except Exception:
                    # Constraint may be unnamed/absent on databases
                    # built by create_all; dropping the column below
                    # is still the correct downgrade.
                    pass
            for name in present:
                batch_op.drop_column(name)
