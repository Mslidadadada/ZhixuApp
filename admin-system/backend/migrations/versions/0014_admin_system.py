"""添加独立管理账号、会话和课程审计记录。"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import DATETIME


revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None


def upgrade():
    """建立管理系统的三张表与会话、审计查询索引。"""
    timestamp = sa.DateTime().with_variant(DATETIME(fsp=6), 'mysql')
    table_options = {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4', 'mysql_collate': 'utf8mb4_bin'}
    op.create_table(
        'admin_accounts',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('username', sa.String(64), nullable=False, unique=True),
        sa.Column('display_name', sa.String(60), nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('created_at', timestamp, nullable=False),
        **table_options,
    )
    op.create_table(
        'admin_sessions',
        sa.Column('digest', sa.String(64), primary_key=True),
        sa.Column('admin_id', sa.String(32), sa.ForeignKey('admin_accounts.id', ondelete='CASCADE'), nullable=False),
        sa.Column('expires_at', timestamp, nullable=False),
        **table_options,
    )
    op.create_index('ix_admin_sessions_admin_id', 'admin_sessions', ['admin_id'])
    op.create_index('ix_admin_sessions_expires_at', 'admin_sessions', ['expires_at'])
    op.create_table(
        'admin_audit_logs',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('admin_id', sa.String(32), nullable=False),
        sa.Column('admin_name', sa.String(60), nullable=False),
        sa.Column('action', sa.String(20), nullable=False),
        sa.Column('owner_id', sa.String(32), nullable=False),
        sa.Column('course_id', sa.String(64), nullable=False),
        sa.Column('course_name', sa.String(30), nullable=False),
        sa.Column('created_at', timestamp, nullable=False),
        sa.CheckConstraint("action IN ('course.archive', 'course.restore')", name='ck_admin_audit_action'),
        **table_options,
    )
    op.create_index('ix_admin_audit_created', 'admin_audit_logs', ['created_at', 'id'])


def downgrade():
    """移除管理系统表。"""
    op.drop_table('admin_audit_logs')
    op.drop_table('admin_sessions')
    op.drop_table('admin_accounts')
