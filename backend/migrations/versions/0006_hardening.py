"""LASAK Increment 6 hardening: JWT revocation denylist

Revision ID: 0006_hardening
Revises: 0005_lasak_increment5
Create Date: 2026-12-29

Adds ``revoked_tokens`` (one row per logged-out JWT ``jti``; model in
backend/authz.py). Tokens issued before this increment have no jti
and cannot be individually revoked; they expire naturally (rotate
JWT_SECRET_KEY to invalidate immediately).
"""
from alembic import op
import sqlalchemy as sa


revision = '0006_hardening'
down_revision = '0005_lasak_increment5'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'revoked_tokens',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('jti', sa.String(length=64), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('role', sa.String(length=20), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('revoked_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_revoked_tokens_jti', 'revoked_tokens', ['jti'],
                    unique=True)
    op.create_index('ix_revoked_tokens_user_id', 'revoked_tokens',
                    ['user_id'], unique=False)
    op.create_index('ix_revoked_tokens_expires_at', 'revoked_tokens',
                    ['expires_at'], unique=False)


def downgrade():
    op.drop_index('ix_revoked_tokens_expires_at',
                  table_name='revoked_tokens')
    op.drop_index('ix_revoked_tokens_user_id', table_name='revoked_tokens')
    op.drop_index('ix_revoked_tokens_jti', table_name='revoked_tokens')
    op.drop_table('revoked_tokens')
