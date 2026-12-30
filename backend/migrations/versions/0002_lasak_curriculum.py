"""LASAK curriculum/progression tables + role columns (Increment 2)."""
from alembic import op
import sqlalchemy as sa

revision = '0002_lasak_curriculum'
down_revision = '0001_baseline'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('students') as batch:
        batch.add_column(sa.Column('role', sa.String(length=20), nullable=False, server_default='student'))
        batch.add_column(sa.Column('avatar_url', sa.String(length=500), nullable=True))
        batch.add_column(sa.Column('status', sa.String(length=20), nullable=False, server_default='active'))
        batch.add_column(sa.Column('leaderboard_opt_in', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index(op.f('ix_students_role'), 'students', ['role'], unique=False)
    with op.batch_alter_table('admin') as batch:
        batch.add_column(sa.Column('name', sa.String(length=100), nullable=True))
        batch.add_column(sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_table('lasak_badges',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('code', sa.String(length=60), nullable=False, unique=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('icon', sa.String(length=60), nullable=True),
        sa.Column('criteria_code', sa.String(length=60), nullable=True),
        sa.Column('xp_reward', sa.Integer(), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index(op.f('ix_lasak_badges_code'), 'lasak_badges', ['code'], unique=True)
    op.create_table('lasak_courses',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('slug', sa.String(length=80), nullable=False, unique=True),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )
    op.create_index(op.f('ix_lasak_courses_slug'), 'lasak_courses', ['slug'], unique=True)
    op.create_table('lasak_skills',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('code', sa.String(length=40), nullable=False, unique=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index(op.f('ix_lasak_skills_code'), 'lasak_skills', ['code'], unique=True)
    op.create_table('lasak_phases',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('course_id', sa.Integer(), sa.ForeignKey('lasak_courses.id'), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('subtitle', sa.String(length=200), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('xp_reward', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('course_id', 'order_index', name='uq_lasak_phase_order'),
    )
    op.create_index(op.f('ix_lasak_phases_course_id'), 'lasak_phases', ['course_id'], unique=False)
    op.create_table('lasak_enrolments',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('course_id', sa.Integer(), sa.ForeignKey('lasak_courses.id'), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.UniqueConstraint('student_id', 'course_id', name='uq_lasak_enrolment'),
    )
    op.create_index(op.f('ix_lasak_enrolments_student_id'), 'lasak_enrolments', ['student_id'], unique=False)
    op.create_index(op.f('ix_lasak_enrolments_course_id'), 'lasak_enrolments', ['course_id'], unique=False)
    op.create_table('lasak_modules',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('phase_id', sa.Integer(), sa.ForeignKey('lasak_phases.id'), nullable=False),
        sa.Column('number', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=10), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('subtitle', sa.String(length=200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('xp_reward', sa.Integer(), nullable=False),
        sa.Column('passing_score', sa.Integer(), nullable=False),
        sa.Column('is_boss', sa.Boolean(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('content_status', sa.String(length=30), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('phase_id', 'number', name='uq_lasak_module_number'),
    )
    op.create_index(op.f('ix_lasak_modules_phase_id'), 'lasak_modules', ['phase_id'], unique=False)
    op.create_index(op.f('ix_lasak_modules_number'), 'lasak_modules', ['number'], unique=False)
    op.create_table('lasak_student_badges',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('badge_id', sa.Integer(), sa.ForeignKey('lasak_badges.id'), nullable=False),
        sa.Column('awarded_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('student_id', 'badge_id', name='uq_lasak_student_badge'),
    )
    op.create_index(op.f('ix_lasak_student_badges_student_id'), 'lasak_student_badges', ['student_id'], unique=False)
    op.create_index(op.f('ix_lasak_student_badges_badge_id'), 'lasak_student_badges', ['badge_id'], unique=False)
    op.create_table('lasak_xp_transactions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('reason_code', sa.String(length=60), nullable=False),
        sa.Column('source_type', sa.String(length=40), nullable=True),
        sa.Column('source_id', sa.Integer(), nullable=True),
        sa.Column('idempotency_key', sa.String(length=160), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index(op.f('ix_lasak_xp_transactions_student_id'), 'lasak_xp_transactions', ['student_id'], unique=False)
    op.create_index(op.f('ix_lasak_xp_transactions_idempotency_key'), 'lasak_xp_transactions', ['idempotency_key'], unique=True)
    op.create_index(op.f('ix_lasak_xp_transactions_created_at'), 'lasak_xp_transactions', ['created_at'], unique=False)
    op.create_table('lasak_module_progress',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('module_id', sa.Integer(), sa.ForeignKey('lasak_modules.id'), nullable=False),
        sa.Column('state', sa.String(length=20), nullable=False),
        sa.Column('stars', sa.Integer(), nullable=False),
        sa.Column('best_score', sa.Integer(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('student_id', 'module_id', name='uq_lasak_module_progress'),
    )
    op.create_index(op.f('ix_lasak_module_progress_student_id'), 'lasak_module_progress', ['student_id'], unique=False)
    op.create_index(op.f('ix_lasak_module_progress_module_id'), 'lasak_module_progress', ['module_id'], unique=False)
    op.create_table('lasak_topics',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('module_id', sa.Integer(), sa.ForeignKey('lasak_modules.id'), nullable=False),
        sa.Column('slug', sa.String(length=120), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('objectives', sa.JSON(), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('estimated_minutes', sa.Integer(), nullable=False),
        sa.Column('xp_reward', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('content_status', sa.String(length=30), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('module_id', 'slug', name='uq_lasak_topic_slug'),
        sa.UniqueConstraint('module_id', 'order_index', name='uq_lasak_topic_order'),
    )
    op.create_index(op.f('ix_lasak_topics_module_id'), 'lasak_topics', ['module_id'], unique=False)
    op.create_table('lasak_lessons',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('topic_id', sa.Integer(), sa.ForeignKey('lasak_topics.id'), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('body_md', sa.Text(), nullable=True),
        sa.Column('video_url', sa.String(length=500), nullable=True),
        sa.Column('resources', sa.JSON(), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('topic_id', 'kind', name='uq_lasak_lesson_kind'),
    )
    op.create_index(op.f('ix_lasak_lessons_topic_id'), 'lasak_lessons', ['topic_id'], unique=False)
    op.create_table('lasak_topic_progress',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('topic_id', sa.Integer(), sa.ForeignKey('lasak_topics.id'), nullable=False),
        sa.Column('state', sa.String(length=20), nullable=False),
        sa.Column('steps_completed', sa.JSON(), nullable=True),
        sa.Column('best_score', sa.Integer(), nullable=True),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('student_id', 'topic_id', name='uq_lasak_topic_progress'),
    )
    op.create_index(op.f('ix_lasak_topic_progress_student_id'), 'lasak_topic_progress', ['student_id'], unique=False)
    op.create_index(op.f('ix_lasak_topic_progress_topic_id'), 'lasak_topic_progress', ['topic_id'], unique=False)
    op.create_table('lasak_topic_skills',
        sa.Column('topic_id', sa.Integer(), sa.ForeignKey('lasak_topics.id'), primary_key=True, nullable=False),
        sa.Column('skill_id', sa.Integer(), sa.ForeignKey('lasak_skills.id'), primary_key=True, nullable=False),
        sa.Column('weight', sa.Integer(), nullable=False),
    )


def downgrade():
    op.drop_table('lasak_topic_skills')
    op.drop_table('lasak_topic_progress')
    op.drop_table('lasak_lessons')
    op.drop_table('lasak_topics')
    op.drop_table('lasak_module_progress')
    op.drop_table('lasak_xp_transactions')
    op.drop_table('lasak_student_badges')
    op.drop_table('lasak_modules')
    op.drop_table('lasak_enrolments')
    op.drop_table('lasak_phases')
    op.drop_table('lasak_skills')
    op.drop_table('lasak_courses')
    op.drop_table('lasak_badges')
    op.drop_index(op.f('ix_students_role'), table_name='students')
    with op.batch_alter_table('admin') as batch:
        batch.drop_column('is_active')
        batch.drop_column('name')
    with op.batch_alter_table('students') as batch:
        batch.drop_column('leaderboard_opt_in')
        batch.drop_column('status')
        batch.drop_column('avatar_url')
        batch.drop_column('role')
