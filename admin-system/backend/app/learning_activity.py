"""每日签到、个人成就及基于同一统计口径的学习榜。"""
from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select, union

from . import responses as output
from .dependencies import CurrentUser, DB
from .models import Attempt, StudyCheckIn, StudyReward, Task, utcnow
from .study import LOCAL, today_local
from .study_rewards import (MAKEUP_DAYS, SIGN_POINTS, BadgeOut, MakeUp, MakeUpOut,
                           apply_makeup, badges, lock_reward_account)

router = APIRouter(tags=['签到与学习成就'],
                   responses={code: output.ERROR_RESPONSES[code] for code in (401, 422, 503)})

ENCOURAGEMENTS = (
    '今天也来学习了。选一个知识点，把它弄懂就很棒。',
    '每天学懂一点，积累起来就是你的底气。',
    '给今天的努力点个赞。可以从回做一道错题开始。',
    '又向前一步。学完后记下一个发现，留给下次复习。',
    '今天的学习从一个小目标开始。做完它，就给自己一点肯定。',
    '有进展值得高兴。有疑问也值得记下来，下次就知道从哪里学起。',
    '按自己的节奏来。今天多理解一点，就是收获。',
)


class CheckInOut(BaseModel):
    day: str = Field(description='北京时间当前日期。')
    checkedIn: bool = Field(description='今天是否已签到。')
    created: bool = Field(description='本次请求是否新增了一次签到。')
    message: str | None = Field(description='签到后展示的今日鼓励语。')
    pointsEarned: int = Field(description='本次签到新增的积分。')


class ActivityDayOut(BaseModel):
    day: str = Field(description='北京时间日期。')
    active: bool = Field(description='当天是否签到、提交作答或完成任务。')
    checkIn: str | None = Field(description='签到方式：normal、makeup，未签到时为空。')
    canMakeUp: bool = Field(description='是否属于允许补签的日期。')


class AchievementsOut(BaseModel):
    learningDays: int = Field(description='累计学习天数，同一天的不同学习行为去重。')
    checkInDays: int = Field(description='累计签到天数。')
    completedTasks: int = Field(description='已完成的现存学习任务数。')
    pendingTasks: int = Field(description='尚未完成的学习任务数。')
    recentDays: list[ActivityDayOut] = Field(description='最近七天的学习活动。')
    badges: list[BadgeOut] = Field(description='徽章、解锁状态和当前进度。')


def check_in_state(day, checked, created=False):
    """用同一条今日寄语构造签到状态，供弹窗和助手共享。"""
    return {'day': day.isoformat(), 'checkedIn': checked, 'created': created,
            'message': ENCOURAGEMENTS[day.toordinal() % len(ENCOURAGEMENTS)] if checked else None,
            'pointsEarned': SIGN_POINTS if created else 0}


@router.get('/learning/check-in', summary='查询今日签到状态', response_model=CheckInOut)
def check_in_status(user: CurrentUser, db: DB) -> dict:
    """查询本人北京时间当天是否签到。"""
    day = today_local()
    return check_in_state(day, db.get(StudyCheckIn, (user.id, day)) is not None)


@router.post('/learning/check-in', summary='完成每日签到', response_model=CheckInOut)
def check_in(user: CurrentUser, db: DB) -> dict:
    """按账号和北京时间日期去重，重复请求返回今天的同一条寄语。"""
    day = today_local()
    lock_reward_account(db, user.id)
    key = (user.id, day)
    if db.get(StudyCheckIn, key) is not None:
        return check_in_state(day, True)
    db.add_all([StudyCheckIn(user_id=user.id, day=day, checked_at=utcnow()),
                StudyReward(user_id=user.id, kind='sign', source=day.isoformat(), points=SIGN_POINTS)])
    return check_in_state(day, True, created=True)


@router.post('/learning/check-in/makeup', summary='使用补签卡补签', response_model=MakeUpOut,
             responses={409: output.ERROR_RESPONSES[409]})
def make_up(body: MakeUp, user: CurrentUser, db: DB) -> dict:
    """为过去六天中的一个漏签日期使用一张补签卡。"""
    return apply_makeup(db, user, body.day, today_local())


def utc_boundary(day):
    """把北京时间日期的零点转换为数据库使用的无时区 UTC 时间。"""
    return datetime.combine(day, time.min, LOCAL).astimezone(timezone.utc).replace(tzinfo=None)


def activity_dates(db, users, start=None, end=None, *, include_makeup=True):
    """以签到、作答和完成任务的日期并集统计学习天数。"""
    def local_date(column):
        """选择当前数据库支持的固定 UTC+8 日期转换。"""
        if db.get_bind().dialect.name == 'sqlite':
            return func.date(func.datetime(column, '+8 hours'))
        return func.date(func.addtime(column, '08:00:00'))

    check_ins = select(StudyCheckIn.user_id, StudyCheckIn.day).where(StudyCheckIn.user_id.in_(users))
    if not include_makeup:
        check_ins = check_ins.where(StudyCheckIn.is_makeup.is_(False))
    attempts = select(Attempt.user_id, local_date(Attempt.created_at)).where(Attempt.user_id.in_(users))
    tasks = select(Task.user_id, local_date(Task.completed_at)).where(
        Task.user_id.in_(users), Task.done.is_(True), Task.completed_at.is_not(None))
    if start is not None and end is not None:
        begin, stop = utc_boundary(start), utc_boundary(end)
        check_ins = check_ins.where(StudyCheckIn.day >= start, StudyCheckIn.day < end)
        attempts = attempts.where(Attempt.created_at >= begin, Attempt.created_at < stop)
        tasks = tasks.where(Task.completed_at >= begin, Task.completed_at < stop)
    return union(check_ins, attempts, tasks).subquery()


@router.get('/learning/achievements', summary='查询个人学习成就', response_model=AchievementsOut)
def achievements(user: CurrentUser, db: DB) -> dict:
    """统计本人累计活动天数、签到天数和任务完成情况。"""
    today = today_local()
    first = today - timedelta(days=MAKEUP_DAYS)
    recent = activity_dates(db, [user.id], first, today + timedelta(days=1))
    active = set(db.scalars(select(recent.c.day)))
    all_days = activity_dates(db, [user.id])
    learning_days = db.scalar(select(func.count()).select_from(all_days))
    checkin_days = db.scalar(select(func.count()).select_from(StudyCheckIn).where(StudyCheckIn.user_id == user.id))
    recent_checkins = {day: 'makeup' if makeup else 'normal' for day, makeup in db.execute(
        select(StudyCheckIn.day, StudyCheckIn.is_makeup).where(
            StudyCheckIn.user_id == user.id, StudyCheckIn.day.between(first, today)))}
    tasks, completed = db.execute(select(func.count(), func.coalesce(
        func.sum(case((Task.done.is_(True), 1), else_=0)), 0)).where(Task.user_id == user.id)).one()
    return {
        'learningDays': learning_days,
        'checkInDays': checkin_days,
        'completedTasks': completed,
        'pendingTasks': tasks - completed,
        'recentDays': [{'day': day.isoformat(), 'active': day in active,
                        'checkIn': recent_checkins.get(day), 'canMakeUp': day < today and day not in recent_checkins}
                       for day in (first + timedelta(days=i) for i in range(MAKEUP_DAYS + 1))],
        'badges': badges(db, user.id, learning_days, checkin_days, completed),
    }


def ranking_activity(db, users, start, end):
    """同一区间按学习日、已完成任务、作答数依次提供排行指标。"""
    events = activity_dates(db, users, start, end, include_makeup=False)
    begin, stop = utc_boundary(start), utc_boundary(end)
    days = dict(db.execute(select(events.c.user_id, func.count()).group_by(events.c.user_id)).all())
    tasks = dict(db.execute(select(Task.user_id, func.count()).where(Task.user_id.in_(users),
        Task.done.is_(True), Task.completed_at >= begin, Task.completed_at < stop).group_by(Task.user_id)).all())
    attempts = dict(db.execute(select(Attempt.user_id, func.count()).where(Attempt.user_id.in_(users),
        Attempt.created_at >= begin, Attempt.created_at < stop).group_by(Attempt.user_id)).all())
    return {user: (days.get(user, 0), tasks.get(user, 0), attempts.get(user, 0)) for user in users}
