"""学习奖励流水、补签和搭子动态。"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import DATETIME

revision = '0016'
down_revision = '0015'
branch_labels = None
depends_on = None


def upgrade():
    timestamp = sa.DateTime().with_variant(DATETIME(fsp=6), 'mysql')
    options = {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4', 'mysql_collate': 'utf8mb4_bin'}
    op.add_column('users', sa.Column('avatar_frame', sa.String(32)))
    op.add_column('study_check_ins', sa.Column('checked_at', timestamp))
    op.add_column('study_check_ins', sa.Column('is_makeup', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_table('study_rewards',
        sa.Column('user_id', sa.String(32), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('kind', sa.String(16), primary_key=True),
        sa.Column('source', sa.String(64), primary_key=True),
        sa.Column('points', sa.Integer(), nullable=False),
        sa.Column('cards', sa.Integer(), nullable=False),
        sa.Column('item', sa.String(32)),
        **options)
    tasks = sa.table('tasks', sa.column('user_id'), sa.column('id'), sa.column('done'))
    notices = sa.table('notifications', sa.column('user_id'), sa.column('task_id'), sa.column('kind'))
    historical = sa.union(
        sa.select(tasks.c.user_id, tasks.c.id.label('task_id')).where(tasks.c.done.is_(True)),
        sa.select(notices.c.user_id, notices.c.task_id).where(notices.c.kind == 'completed'),
    ).subquery()
    rewards = sa.table('study_rewards', sa.column('user_id'), sa.column('kind'), sa.column('source'),
                       sa.column('points'), sa.column('cards'))
    op.execute(rewards.insert().from_select(['user_id', 'kind', 'source', 'points', 'cards'],
        sa.select(historical.c.user_id, sa.literal('legacy-task'), historical.c.task_id, sa.literal(0), sa.literal(0))))
    op.create_table('study_posts',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('user_id', sa.String(32), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('kind', sa.String(8), nullable=False),
        sa.Column('title', sa.String(80), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('created_at', timestamp, nullable=False),
        **options)
    op.create_index('ix_study_posts_author_time', 'study_posts', ['user_id', 'created_at', 'id'])
    op.create_table('study_post_likes',
        sa.Column('post_id', sa.String(32), sa.ForeignKey('study_posts.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('user_id', sa.String(32), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        **options)
    op.create_index('ix_study_post_likes_user_id', 'study_post_likes', ['user_id'])


def downgrade():
    op.drop_table('study_post_likes')
    op.drop_table('study_posts')
    op.drop_table('study_rewards')
    op.drop_column('study_check_ins', 'is_makeup')
    op.drop_column('study_check_ins', 'checked_at')
    op.drop_column('users', 'avatar_frame')
