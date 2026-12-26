"""保留搭子消息的收件人已读时间。"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import DATETIME

revision = '0017'
down_revision = '0016'
branch_labels = None
depends_on = None


def upgrade():
    """从启用时开始记录未读，已有聊天保留为已读历史。"""
    op.add_column('buddy_messages', sa.Column('read_at', sa.DateTime().with_variant(DATETIME(fsp=6), 'mysql')))
    op.execute('UPDATE buddy_messages SET read_at = created_at WHERE read_at IS NULL')
    op.create_index('ix_buddy_messages_unread', 'buddy_messages',
                    ['buddy_id', 'sender_id', 'read_at', 'created_at', 'id'])


def downgrade():
    """撤销已读记录字段。"""
    op.drop_index('ix_buddy_messages_unread', table_name='buddy_messages')
    op.drop_column('buddy_messages', 'read_at')
