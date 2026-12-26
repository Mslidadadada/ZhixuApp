"""基于双方确认的学习搭子、私聊和学习榜。"""
from datetime import timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.exc import IntegrityError

from . import responses as output
from .dependencies import CurrentUser, DB, rate
from .learning_activity import ranking_activity
from .models import BuddyMessage, StudyBuddy, User, utcnow
from .schemas import Input
from .serializers import iso
from .study import today_local

router = APIRouter(tags=['学习搭子'],
                   responses={code: output.ERROR_RESPONSES[code] for code in (401, 403, 404, 422, 429, 503)})
BuddyId = Annotated[str, Path(min_length=32, max_length=32, description='学习搭子关系 ID。')]
BeforeMessage = Annotated[str | None, Query(min_length=32, max_length=32, description='查询此条消息之前的历史。')]
RankingPeriod = Annotated[Literal['day', 'week', 'month'], Query(description='日榜、周榜或月榜。')]


class BuddyInvite(Input):
    code: Annotated[str, Field(pattern='^[a-f0-9]{32}$', description='对方主动分享的学习搭子码。')]


class MessageInput(Input):
    text: Annotated[str, Field(min_length=1, max_length=500, description='最多 500 字的纯文本消息。')]


class ReadMessages(Input):
    messageId: Annotated[str, Field(pattern='^[a-f0-9]{32}$', description='当前已看到的最后一条对方消息 ID。')]


class BuddyOut(BaseModel):
    id: str = Field(description='学习搭子关系 ID。')
    userId: str = Field(description='对方的账号 ID。')
    name: str = Field(description='对方的学习昵称。')
    avatar: str = Field(description='已确认搭子的头像，未设置头像或邀请尚未确认时为空字符串。')
    avatarFrame: str | None = Field(description='已确认搭子当前佩戴的头像框。')
    status: Literal['incoming', 'outgoing', 'accepted'] = Field(description='收到邀请、等待同意或已成为搭子。')


class BuddiesOut(BaseModel):
    code: str = Field(description='可主动分享给同学的本人搭子码。')
    items: list[BuddyOut] = Field(description='本人的搭子及待处理邀请。')


class MessageOut(BaseModel):
    id: str = Field(description='消息 ID。')
    mine: bool = Field(description='是否是本人发送。')
    text: str = Field(description='消息正文。')
    sentAt: str = Field(description='发送时间，UTC ISO 8601。')
    unread: bool = Field(description='是否是当前账号收到且尚未标为已读的消息。')


class MessagesOut(BaseModel):
    items: list[MessageOut] = Field(description='本页消息按时间正序排列。')
    olderCursor: str | None = Field(description='更早记录的游标，无更多记录时为空。')


class UnreadBuddy(BaseModel):
    buddyId: str = Field(description='有未读消息的搭子关系 ID。')
    name: str = Field(description='发件搭子的昵称。')
    count: int = Field(description='此对话中本人收到的未读条数。')


class UnreadMessagesOut(BaseModel):
    count: int = Field(description='当前账号收到的未读消息总数。')
    items: list[UnreadBuddy] = Field(description='按最新未读消息时间排列的对话。')


class RankingEntry(BaseModel):
    rank: int = Field(description='同成绩并列的名次。')
    userId: str = Field(description='上榜账号 ID。')
    name: str = Field(description='学习昵称。')
    mine: bool = Field(description='是否是本人。')
    learningDays: int = Field(description='区间内学习天数。')
    completedTasks: int = Field(description='区间内已完成任务数。')
    attempts: int = Field(description='区间内提交作答次数。')


class RankingOut(BaseModel):
    start: str = Field(description='北京时间起始日，含当日。')
    end: str = Field(description='北京时间结束日，含当日。')
    items: list[RankingEntry] = Field(description='本人和已双向确认的搭子的学习表现。')


def other_id(row, user_id):
    """返回关系中的另一方。"""
    return row.second_id if row.first_id == user_id else row.first_id


def buddy_view(row, actor, name, avatar, avatar_frame):
    """返回关系方向及昵称，双方确认后共享头像及头像框。"""
    status = 'accepted' if row.accepted_at else 'outgoing' if row.requested_by == actor else 'incoming'
    return {'id': row.id, 'userId': other_id(row, actor), 'name': name, 'status': status,
            'avatar': (avatar or '') if row.accepted_at else '',
            'avatarFrame': avatar_frame if row.accepted_at else None}


def own_buddy(db, buddy_id, user_id, *, lock=False, accepted=False):
    """只允许参与方读取关系，聊天额外要求邀请已被接受。"""
    query = select(StudyBuddy).where(StudyBuddy.id == buddy_id,
        or_(StudyBuddy.first_id == user_id, StudyBuddy.second_id == user_id))
    if accepted:
        query = query.where(StudyBuddy.accepted_at.is_not(None))
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise HTTPException(404, '该学习搭子或对话不可用')
    return row


def current_buddies(db, user_id, *, accepted=False, include_avatar=False):
    """查询本人参与的关系和对方昵称，搭子列表可同时读取头像。"""
    query = select(StudyBuddy, User.name)
    if include_avatar:
        query = query.add_columns(User.avatar, User.avatar_frame)
    query = query.join(User, or_(
        and_(StudyBuddy.first_id == user_id, User.id == StudyBuddy.second_id),
        and_(StudyBuddy.second_id == user_id, User.id == StudyBuddy.first_id)))
    if accepted:
        query = query.where(StudyBuddy.accepted_at.is_not(None))
    return db.execute(query.order_by(StudyBuddy.created_at.desc(), StudyBuddy.id.desc()))


@router.get('/learning/buddies', summary='列出学习搭子和邀请', response_model=BuddiesOut)
def list_buddies(user: CurrentUser, db: DB) -> dict:
    """读取搭子码、已确认关系和双向未处理邀请。"""
    return {'code': user.id, 'items': [buddy_view(row, user.id, name, avatar, frame)
            for row, name, avatar, frame in current_buddies(db, user.id, include_avatar=True)]}


@router.get('/learning/buddies/unread', summary='查询搭子消息未读数量', response_model=UnreadMessagesOut)
def unread_messages(user: CurrentUser, db: DB) -> dict:
    """只统计双方已确认关系中，对方发给本人的未读消息。"""
    peer = case((StudyBuddy.first_id == user.id, StudyBuddy.second_id), else_=StudyBuddy.first_id)
    rows = db.execute(select(StudyBuddy.id, User.name, func.count(BuddyMessage.id))
        .select_from(StudyBuddy)
        .join(User, User.id == peer)
        .join(BuddyMessage, and_(BuddyMessage.buddy_id == StudyBuddy.id,
                                BuddyMessage.sender_id == peer, BuddyMessage.read_at.is_(None)))
        .where(StudyBuddy.accepted_at.is_not(None),
               or_(StudyBuddy.first_id == user.id, StudyBuddy.second_id == user.id))
        .group_by(StudyBuddy.id, User.name)
        .order_by(func.max(BuddyMessage.created_at).desc(), StudyBuddy.id))
    items = [{'buddyId': buddy_id, 'name': name, 'count': count} for buddy_id, name, count in rows]
    return {'count': sum(item['count'] for item in items), 'items': items}


@router.post('/learning/buddies', summary='发送学习搭子邀请', response_model=BuddyOut)
def invite_buddy(body: BuddyInvite, request: Request, user: CurrentUser, db: DB) -> dict:
    """按搭子码邀请；双方同时邀请时保留同一条待确认关系。"""
    if user.id == body.code:
        raise HTTPException(422, '不能邀请自己')
    rate(request, 'study_buddy_invite', user.id, 12)
    other = db.get(User, body.code)
    if other is None:
        raise HTTPException(404, '找不到这位同学，请核对搭子码')
    pair = tuple(sorted((user.id, other.id)))
    query = select(StudyBuddy).where(StudyBuddy.first_id == pair[0], StudyBuddy.second_id == pair[1])
    row = db.scalar(query)
    if row is None:
        try:
            with db.begin_nested():
                row = StudyBuddy(first_id=pair[0], second_id=pair[1], requested_by=user.id)
                db.add(row)
                db.flush()
        except IntegrityError:
            row = db.scalar(query)
            if row is None:
                raise
    return buddy_view(row, user.id, other.name, other.avatar, other.avatar_frame)


@router.patch('/learning/buddies/{buddy_id}', summary='接受学习搭子邀请', response_model=BuddyOut)
def accept_buddy(buddy_id: BuddyId, user: CurrentUser, db: DB) -> dict:
    """邀请接收方可以确认，重复确认返回已建立的关系。"""
    row = own_buddy(db, buddy_id, user.id, lock=True)
    if row.requested_by == user.id and row.accepted_at is None:
        raise HTTPException(403, '请等待对方同意邀请')
    if row.accepted_at is None:
        row.accepted_at = utcnow()
    other = db.get(User, other_id(row, user.id))
    return buddy_view(row, user.id, other.name, other.avatar, other.avatar_frame)


@router.delete('/learning/buddies/{buddy_id}', summary='移除搭子或取消邀请', status_code=204,
               response_class=Response, response_description='已移除关系和对应对话。')
def remove_buddy(buddy_id: BuddyId, user: CurrentUser, db: DB) -> Response:
    """参与方可取消、拒绝待处理邀请或移除关系。"""
    row = own_buddy(db, buddy_id, user.id, lock=True)
    if row.accepted_at:
        db.info.setdefault('buddy_message_users', set()).update((user.id, other_id(row, user.id)))
    db.delete(row)
    return Response(status_code=204)


def message_view(row, user_id):
    """序列化纯文本消息和发送方向。"""
    mine = row.sender_id == user_id
    return {'id': row.id, 'mine': mine, 'text': row.text, 'sentAt': iso(row.created_at),
            'unread': not mine and row.read_at is None}


@router.get('/learning/buddies/{buddy_id}/messages', summary='查询学习搭子聊天记录', response_model=MessagesOut)
def list_messages(buddy_id: BuddyId, user: CurrentUser, db: DB, before: BeforeMessage = None) -> dict:
    """读取最新 40 条消息，或通过游标分页读取更早的对话。"""
    own_buddy(db, buddy_id, user.id, accepted=True)
    query = select(BuddyMessage).where(BuddyMessage.buddy_id == buddy_id)
    if before:
        cursor = db.get(BuddyMessage, before)
        if cursor is None or cursor.buddy_id != buddy_id:
            raise HTTPException(404, '这条消息不在当前对话中')
        query = query.where(or_(BuddyMessage.created_at < cursor.created_at,
            and_(BuddyMessage.created_at == cursor.created_at, BuddyMessage.id < cursor.id)))
    rows = db.scalars(query.order_by(BuddyMessage.created_at.desc(), BuddyMessage.id.desc()).limit(41)).all()
    visible = rows[:40][::-1]
    return {'items': [message_view(row, user.id) for row in visible],
            'olderCursor': visible[0].id if len(rows) > 40 else None}


@router.post('/learning/buddies/{buddy_id}/messages', summary='发送学习搭子消息',
             status_code=201, response_model=MessageOut)
def send_message(buddy_id: BuddyId, body: MessageInput, request: Request, user: CurrentUser, db: DB) -> dict:
    """向双方确认的搭子对话中添加一条纯文本消息。"""
    relation = own_buddy(db, buddy_id, user.id, accepted=True, lock=True)
    rate(request, 'study_buddy_message', user.id, 40)
    row = BuddyMessage(buddy_id=buddy_id, sender_id=user.id, text=body.text)
    db.add(row)
    db.flush()
    db.info.setdefault('buddy_message_users', set()).add(other_id(relation, user.id))
    return message_view(row, user.id)


@router.put('/learning/buddies/{buddy_id}/read', summary='标记已看到的搭子消息',
            status_code=204, response_class=Response, response_description='已更新指定消息及之前的未读记录。')
def read_messages(buddy_id: BuddyId, body: ReadMessages, user: CurrentUser, db: DB) -> Response:
    """只标记这一对话内已看到的来信，保留读取之后新到的消息。"""
    relation = own_buddy(db, buddy_id, user.id, accepted=True, lock=True)
    sender = other_id(relation, user.id)
    cursor = db.get(BuddyMessage, body.messageId)
    if cursor is None or cursor.buddy_id != buddy_id or cursor.sender_id != sender:
        raise HTTPException(404, '这条来信不在当前对话中')
    result = db.execute(update(BuddyMessage)
        .where(BuddyMessage.buddy_id == buddy_id, BuddyMessage.sender_id == sender, BuddyMessage.read_at.is_(None),
               or_(BuddyMessage.created_at < cursor.created_at,
                   and_(BuddyMessage.created_at == cursor.created_at, BuddyMessage.id <= cursor.id)))
        .values(read_at=utcnow()))
    if result.rowcount:
        db.info.setdefault('buddy_message_users', set()).add(user.id)
    return Response(status_code=204)


@router.get('/learning/ranking', summary='查询学习搭子排行榜', response_model=RankingOut)
def ranking(user: CurrentUser, db: DB, period: RankingPeriod = 'week') -> dict:
    """按北京时间当日、本周或本月，在互相确认的搭子内计算同口径排名。"""
    today = today_local()
    start = today - timedelta(days=today.weekday()) if period == 'week' else today.replace(day=1) if period == 'month' else today
    names = {user.id: user.name}
    names.update({other_id(row, user.id): name for row, name in current_buddies(db, user.id, accepted=True)})
    activity = ranking_activity(db, list(names), start, today + timedelta(days=1))
    items = []
    previous = None
    rank = 0
    for index, (user_id, scores) in enumerate(sorted(activity.items(), key=lambda item: item[1], reverse=True), 1):
        if scores != previous:
            rank = index
            previous = scores
        days, completed, attempts = scores
        items.append({'rank': rank, 'userId': user_id, 'name': names[user_id], 'mine': user_id == user.id,
                      'learningDays': days, 'completedTasks': completed, 'attempts': attempts})
    return {'start': start.isoformat(), 'end': today.isoformat(), 'items': items}
