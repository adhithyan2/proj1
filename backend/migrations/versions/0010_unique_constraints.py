"""Drop redundant unique constraints (Postgres alembic check fix).

Models declare these columns ``unique=True, index=True`` which
SQLAlchemy metadata renders as a single unique index, while the
earlier migrations created both a unique constraint and a unique
index on Postgres. ``alembic check`` therefore reported drift.
The unique index keeps enforcing uniqueness, so dropping the
duplicate constraint changes no behaviour. SQLite hides the
duplication (and cannot drop constraints), so this is a no-op
there.

Revision ID: 0010_unique_constraints
Revises: 0009_increment8
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = '0010_unique_constraints'
down_revision = '0009_increment8'
branch_labels = None
depends_on = None

# (table, constraint_name, column)
_REDUNDANT = [
    ('code_problems', 'code_problems_slug_key', 'slug'),
    ('lasak_badges', 'lasak_badges_code_key', 'code'),
    ('lasak_capstone_projects',
     'lasak_capstone_projects_student_id_key', 'student_id'),
    ('lasak_courses', 'lasak_courses_slug_key', 'slug'),
    ('lasak_skills', 'lasak_skills_code_key', 'code'),
    ('lasak_xp_transactions',
     'lasak_xp_transactions_idempotency_key_key', 'idempotency_key'),
]


def _existing_constraints(bind, table):
    insp = sa.inspect(bind)
    if table not in insp.get_table_names():
        return set()
    return {c['name'] for c in insp.get_unique_constraints(table)}


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name == 'sqlite':
        return
    for table, name, _col in _REDUNDANT:
        if name in _existing_constraints(bind, table):
            op.drop_constraint(name, table, type_='unique')


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name == 'sqlite':
        return
    for table, name, col in _REDUNDANT:
        if name not in _existing_constraints(bind, table):
            op.create_unique_constraint(name, table, [col])
