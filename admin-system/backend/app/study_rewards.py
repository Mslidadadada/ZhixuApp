"""积分、补签卡和头像框共享一个事务内的奖励流水。"""
from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from .responses import ERROR_RESPONSES
from .dependencies import CurrentUser, DB
from .models import Attempt, StudyCheckIn, StudyReward, User, utcnow
from .schemas import Input

router = APIRouter(tags=['学习奖励'], responses={code: ERROR_RESPONSES[code] for code in (401, 422, 503)})
SIGN_POINTS = 5
TASK_POINTS = 10
TASKS_PER_CARD = 3
MAKEUP_DAYS = 6

ItemId = Literal['makeup-card', 'teal-orbit', 'gold-sunrise']
FrameId = Literal['teal-orbit', 'gold-sunrise']


class ShopItem(BaseModel):
    id: ItemId = Field(description='商城商品编号。')
    name: str = Field(description='商品展示名称。')
    description: str = Field(description='商品用途说明。')
    price: int = Field(description='兑换一次所需的积分。')
    kind: Literal['card', 'frame'] = Field(description='补签卡或头像框。')
    owned: bool = Field(default=False, description='是否已拥有此头像框，补签卡数量单独返回。')


CATALOG = {item.id: item for item in (
    ShopItem(id='makeup-card', name='补签卡', description='补签过去 6 天中的任意一个漏签日。', price=20, kind='card'),
    ShopItem(id='teal-orbit', name='星轨蓝', description='青蓝双环头像框，佩戴后显示在个人头像上。', price=35, kind='frame'),
    ShopItem(id='gold-sunrise', name='晨光金', description='蜂蜜金描边头像框，佩戴后显示在个人头像上。', price=55, kind='frame'),
)}


class WalletOut(BaseModel):
    points: int = Field(description='当前可使用的学习积分。')
    cards: int = Field(description='当前持有的补签卡数量。')
    tasksTowardCard: int = Field(description='本轮已计入赠卡进度的首次完成任务数。')
    tasksPerCard: int = Field(description='每获得一张任务奖励卡所需的首次完成任务数。')
    signPoints: int = Field(description='签到发放的积分。')
    taskPoints: int = Field(description='首次完成一项任务发放的积分。')
    avatarFrame: FrameId | None = Field(description='当前佩戴的头像框。')
    items: list[ShopItem] = Field(description='当前商城商品及其拥有情况。')


class Redeem(Input):
    item: ItemId = Field(description='要兑换的商城商品编号。')
    requestId: Annotated[str, Field(pattern='^[a-zA-Z0-9_-]{16,40}$', description='本次兑换唯一编号，重试时保持不变。')]


class WearFrame(Input):
    frame: FrameId | None = Field(description='本人已兑换的头像框编号，传空表示卸下。')


class MakeUp(Input):
    day: date = Field(description='要补签的北京时间日期，格式 YYYY-MM-DD。')


class MakeUpOut(BaseModel):
    day: date = Field(description='补签对应的北京时间日期。')
    created: bool = Field(description='本次请求是否新增了补签记录。')
    wallet: WalletOut = Field(description='补签后的积分和卡片余额。')


class BadgeOut(BaseModel):
    id: str = Field(description='徽章编号。')
    name: str = Field(description='徽章名称。')
    description: str = Field(description='徽章解锁条件。')
    progress: int = Field(description='该徽章的当前进度。')
    target: int = Field(description='解锁徽章所需的目标值。')
    earned: bool = Field(description='该徽章是否已经解锁。')


def lock_reward_account(db, user_id):
    """按账号串行化积分、卡片与兑换，余额检查和扣减不会被并发请求拆开。"""
    return db.scalar(select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True))


def count_rewards(db, user_id, kind):
    """读取指定奖励类型已入账的次数。"""
    return db.scalar(select(func.count()).select_from(StudyReward).where(
        StudyReward.user_id == user_id, StudyReward.kind == kind))


def grant_task_reward(db, task):
    """重新打开并完成同一任务时，沿用它首次完成时的奖励。"""
    lock_reward_account(db, task.user_id)
    previous = db.scalar(select(StudyReward.kind).where(StudyReward.user_id == task.user_id,
        StudyReward.source == task.id, StudyReward.kind.in_(('task', 'legacy-task'))).limit(1))
    if previous is None:
        count = count_rewards(db, task.user_id, 'task') + 1
        db.add(StudyReward(user_id=task.user_id, kind='task', source=task.id,
            points=TASK_POINTS, cards=int(count % TASKS_PER_CARD == 0)))
        db.flush()


def reward_totals(db, user_id):
    """按流水汇总当前可用积分与补签卡。"""
    return db.execute(select(func.coalesce(func.sum(StudyReward.points), 0),
        func.coalesce(func.sum(StudyReward.cards), 0)).where(StudyReward.user_id == user_id)).one()


def owned_frames(db, user_id):
    """从兑换流水查询账号拥有的头像框。"""
    return set(db.scalars(select(StudyReward.item).where(StudyReward.user_id == user_id,
        StudyReward.kind == 'redeem', StudyReward.item.in_(('teal-orbit', 'gold-sunrise')))))


def wallet(db, user):
    """组合余额、任务奖励进度、头像框与商城目录。"""
    points, cards = reward_totals(db, user.id)
    owned = owned_frames(db, user.id)
    return {'points': points, 'cards': cards, 'avatarFrame': user.avatar_frame,
            'tasksTowardCard': count_rewards(db, user.id, 'task') % TASKS_PER_CARD,
            'tasksPerCard': TASKS_PER_CARD, 'signPoints': SIGN_POINTS, 'taskPoints': TASK_POINTS,
            'items': [item.model_copy(update={'owned': item.id in owned}) for item in CATALOG.values()]}


@router.get('/learning/rewards', response_model=WalletOut, summary='查询积分、补签卡和可兑换商品')
def get_wallet(user: CurrentUser, db: DB):
    """返回当前账号的奖励余额和可兑换商品。"""
    return wallet(db, user)


@router.post('/learning/rewards/redeem', response_model=WalletOut, summary='使用学习积分兑换奖励',
             responses={409: ERROR_RESPONSES[409]})
def redeem(body: Redeem, user: CurrentUser, db: DB):
    """核对额度并在同一事务中记账，重复兑换请求沿用已有结果。"""
    lock_reward_account(db, user.id)
    item = CATALOG[body.item]
    previous = db.get(StudyReward, (user.id, 'redeem', body.requestId))
    if previous is not None:
        if previous.item != item.id:
            raise HTTPException(409, '该兑换请求已用于其他商品')
        return wallet(db, user)
    if item.kind == 'frame' and item.id in owned_frames(db, user.id):
        return wallet(db, user)
    if reward_totals(db, user.id)[0] < item.price:
        raise HTTPException(409, '积分不足，完成签到或学习任务后再试')
    db.add(StudyReward(user_id=user.id, kind='redeem', source=body.requestId, item=item.id,
        points=-item.price, cards=int(item.kind == 'card')))
    db.flush()
    return wallet(db, user)


@router.patch('/learning/rewards/frame', response_model=WalletOut, summary='佩戴或卸下头像框',
              responses={409: ERROR_RESPONSES[409]})
def wear_frame(body: WearFrame, user: CurrentUser, db: DB):
    """确认拥有指定头像框后保存佩戴状态。"""
    lock_reward_account(db, user.id)
    if body.frame is not None and body.frame not in owned_frames(db, user.id):
        raise HTTPException(409, '请先在积分商城兑换这个头像框')
    user.avatar_frame = body.frame
    return wallet(db, user)


def apply_makeup(db, user, day, today):
    """只补最近六个过去日期。重试同一次补签不重复消耗，也不奖励积分。"""
    if not today - timedelta(days=MAKEUP_DAYS) <= day < today:
        raise HTTPException(422, '只能补签最近 6 天内的漏签日期')
    lock_reward_account(db, user.id)
    checkin = db.get(StudyCheckIn, (user.id, day))
    if checkin is not None:
        if not checkin.is_makeup:
            raise HTTPException(409, '这一天已经签到，无需使用补签卡')
        return {'day': day, 'created': False, 'wallet': wallet(db, user)}
    if reward_totals(db, user.id)[1] < 1:
        raise HTTPException(409, '没有补签卡，可以完成任务或用积分兑换')
    db.add_all([
        StudyCheckIn(user_id=user.id, day=day, checked_at=utcnow(), is_makeup=True),
        StudyReward(user_id=user.id, kind='makeup', source=day.isoformat(), cards=-1),
    ])
    db.flush()
    return {'day': day, 'created': True, 'wallet': wallet(db, user)}


def badges(db, user_id, learning_days, checkin_days, completed_tasks):
    """计算五种徽章的进度并记录首次达到条件的徽章。"""
    early = db.scalar(select(func.count()).select_from(StudyCheckIn).where(
        StudyCheckIn.user_id == user_id, StudyCheckIn.is_makeup.is_(False),
        func.time(StudyCheckIn.checked_at) >= '21:00:00'))  # UTC 21:00–23:59 对应北京时间 05:00–07:59
    attempts = db.scalar(select(func.count()).select_from(Attempt).where(Attempt.user_id == user_id))
    finished = max(completed_tasks, count_rewards(db, user_id, 'task') + count_rewards(db, user_id, 'legacy-task'))
    milestones = [
        ('first', '初次学习', '累计学习 1 天', learning_days, 1),
        ('early', '早起的鸟儿', '北京时间 05:00–08:00 现场签到 3 次', early, 3),
        ('practice', '刷题狂魔', '累计提交 30 次作答', attempts, 30),
        ('week', '七日积累', '累计签到 7 天，含补签', checkin_days, 7),
        ('tasks', '任务达人', '累计完成 10 项学习任务', finished, 10),
    ]
    saved = set(db.scalars(select(StudyReward.source).where(
        StudyReward.user_id == user_id, StudyReward.kind == 'badge')))
    if any(progress >= target and badge_id not in saved for badge_id, _, _, progress, target in milestones):
        lock_reward_account(db, user_id)
        saved = set(db.scalars(select(StudyReward.source).where(
            StudyReward.user_id == user_id, StudyReward.kind == 'badge')))
        for badge_id, _, _, progress, target in milestones:
            if progress >= target and badge_id not in saved:
                db.add(StudyReward(user_id=user_id, kind='badge', source=badge_id))
                saved.add(badge_id)
    return [{'id': badge_id, 'name': name, 'description': description,
             'progress': target if badge_id in saved else min(progress, target),
             'target': target, 'earned': badge_id in saved}
            for badge_id, name, description, progress, target in milestones]
