"""添加学习签到、搭子关系及聊天记录。"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import DATETIME

revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None


def upgrade():
    """建立签到与搭子表，历史学习天数仍从现有作答和任务读取。"""
    timestamp = sa.DateTime().with_variant(DATETIME(fsp=6), 'mysql')
    options = {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4', 'mysql_collate': 'utf8mb4_bin'}
    op.create_table('study_check_ins',
        sa.Column('user_id', sa.String(32), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('day', sa.Date(), primary_key=True),
        **options)
    op.create_table('study_buddies',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('first_id', sa.String(32), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('second_id', sa.String(32), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('requested_by', sa.String(32), nullable=False),
        sa.Column('created_at', timestamp, nullable=False),
        sa.Column('accepted_at', timestamp),
        sa.UniqueConstraint('first_id', 'second_id', name='uq_study_buddy_pair'),
        sa.CheckConstraint('first_id < second_id', name='ck_study_buddy_pair_order'),
        sa.CheckConstraint('requested_by IN (first_id, second_id)', name='ck_study_buddy_requester'),
        **options)
    op.create_index('ix_study_buddies_second_id', 'study_buddies', ['second_id'])
    op.create_table('buddy_messages',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('buddy_id', sa.String(32), sa.ForeignKey('study_buddies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('sender_id', sa.String(32), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('created_at', timestamp, nullable=False),
        **options)
    op.create_index('ix_buddy_messages_thread', 'buddy_messages', ['buddy_id', 'created_at', 'id'])


def downgrade():
    """按依赖顺序移除签到和搭子表。"""
    op.drop_table('buddy_messages')
    op.drop_table('study_buddies')
    op.drop_table('study_check_ins')
