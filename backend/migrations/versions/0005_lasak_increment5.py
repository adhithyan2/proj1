"""LASAK Increment 5: capstone projects/deliverables, certificates

Revision ID: 0005_lasak_increment5
Revises: 0004_lasak_increment4
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa


revision = '0005_lasak_increment5'
down_revision = '0004_lasak_increment4'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('lasak_capstone_projects',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('portfolio_case_study', sa.Text(), nullable=True),
    sa.Column('feedback', sa.Text(), nullable=True),
    sa.Column('marks', sa.Integer(), nullable=True),
    sa.Column('submitted_at', sa.DateTime(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(), nullable=True),
    sa.Column('reviewed_by', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['reviewed_by'], ['admin.id'], ),
    sa.ForeignKeyConstraint(['student_id'], ['students.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('student_id')
    )
    with op.batch_alter_table('lasak_capstone_projects', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_lasak_capstone_projects_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_lasak_capstone_projects_student_id'), ['student_id'], unique=True)

    op.create_table('lasak_capstone_deliverables',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('project_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=60), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=True),
    sa.Column('text', sa.Text(), nullable=True),
    sa.Column('url', sa.String(length=1000), nullable=True),
    sa.Column('file_path', sa.String(length=500), nullable=True),
    sa.Column('original_name', sa.String(length=255), nullable=True),
    sa.Column('file_size', sa.Integer(), nullable=True),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['project_id'], ['lasak_capstone_projects.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('project_id', 'kind', name='uq_lasak_capstone_deliverable')
    )
    with op.batch_alter_table('lasak_capstone_deliverables', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_lasak_capstone_deliverables_kind'), ['kind'], unique=False)
        batch_op.create_index(batch_op.f('ix_lasak_capstone_deliverables_project_id'), ['project_id'], unique=False)

    op.create_table('lasak_certificates',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('student_id', sa.Integer(), nullable=False),
    sa.Column('course_id', sa.Integer(), nullable=True),
    sa.Column('course_title', sa.String(length=200), nullable=True),
    sa.Column('code', sa.String(length=60), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('issued_at', sa.DateTime(), nullable=False),
    sa.Column('revoked_at', sa.DateTime(), nullable=True),
    sa.Column('revoke_reason', sa.Text(), nullable=True),
    sa.Column('revoked_by', sa.Integer(), nullable=True),
    sa.Column('eligibility_snapshot', sa.JSON(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['course_id'], ['lasak_courses.id'], ),
    sa.ForeignKeyConstraint(['revoked_by'], ['admin.id'], ),
    sa.ForeignKeyConstraint(['student_id'], ['students.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('lasak_certificates', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_lasak_certificates_code'), ['code'], unique=True)
        batch_op.create_index(batch_op.f('ix_lasak_certificates_course_id'), ['course_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_lasak_certificates_status'), ['status'], unique=False)
        batch_op.create_index(batch_op.f('ix_lasak_certificates_student_id'), ['student_id'], unique=False)


def downgrade():
    with op.batch_alter_table('lasak_certificates', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_lasak_certificates_student_id'))
        batch_op.drop_index(batch_op.f('ix_lasak_certificates_status'))
        batch_op.drop_index(batch_op.f('ix_lasak_certificates_course_id'))
        batch_op.drop_index(batch_op.f('ix_lasak_certificates_code'))

    op.drop_table('lasak_certificates')
    with op.batch_alter_table('lasak_capstone_deliverables', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_lasak_capstone_deliverables_project_id'))
        batch_op.drop_index(batch_op.f('ix_lasak_capstone_deliverables_kind'))

    op.drop_table('lasak_capstone_deliverables')
    with op.batch_alter_table('lasak_capstone_projects', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_lasak_capstone_projects_student_id'))
        batch_op.drop_index(batch_op.f('ix_lasak_capstone_projects_status'))

    op.drop_table('lasak_capstone_projects')
