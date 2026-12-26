"""学习搭子之间共享的纯文本动态。"""
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import load_only

from .dependencies import CurrentUser, DB, enforce_limit, rate
from .models import StudyPost, StudyPostLike, User
from .responses import ERROR_RESPONSES
from .schemas import Input
from .serializers import iso
from .study_buddies import current_buddies, other_id

router = APIRouter(tags=['学习动态广场'], responses={code: ERROR_RESPONSES[code] for code in (401, 422, 503)})
PostId = Annotated[str, Path(pattern='^[a-f0-9]{32}$', description='动态的唯一编号。')]
PostKind = Literal['note', 'help']
PAGE_SIZE = 20


class NewPost(Input):
    kind: PostKind = Field(description='动态类型为学习笔记或错题求助。')
    title: Annotated[str, Field(min_length=1, max_length=80, description='最多 80 字的动态标题。')]
    body: Annotated[str, Field(min_length=1, max_length=2000, description='最多 2000 字的纯文本正文。')]


class LikeInput(Input):
    liked: bool = Field(description='true 表示点赞，false 表示取消点赞。')


class LikeOut(BaseModel):
    liked: bool = Field(description='查看者是否已为这条动态点赞。')
    likeCount: int = Field(description='动态收到的点赞总数。')


class PostOut(LikeOut):
    id: str = Field(description='动态的唯一编号。')
    kind: PostKind = Field(description='学习笔记或错题求助。')
    title: str = Field(description='动态标题。')
    body: str = Field(description='动态的纯文本正文。')
    author: str = Field(description='作者昵称。')
    avatarFrame: str | None = Field(description='作者当前佩戴的头像框。')
    mine: bool = Field(description='当前查看者是否为发布者。')
    createdAt: str = Field(description='发布时间，UTC ISO 8601。')


class FeedOut(BaseModel):
    items: list[PostOut] = Field(description='按发布时间倒序排列的动态。')
    nextCursor: str | None = Field(description='查询下一页的游标，末页为空。')


def post_view(post, author, viewer, liked, count):
    """返回动态和作者展示信息。"""
    return {'id': post.id, 'kind': post.kind, 'title': post.title, 'body': post.body,
            'author': author.name, 'avatarFrame': author.avatar_frame, 'mine': post.user_id == viewer,
            'createdAt': iso(post.created_at), 'liked': liked, 'likeCount': count}


def visible_authors(db, user_id):
    """列出账号可见的作者，即本人及已确认的学习搭子。"""
    return {user_id, *(other_id(row, user_id) for row, _ in current_buddies(db, user_id, accepted=True))}


@router.get('/learning/feed', response_model=FeedOut, summary='读取学习搭子动态',
            responses={404: ERROR_RESPONSES[404]})
def feed(user: CurrentUser, db: DB,
         before: Annotated[str | None, Query(pattern='^[a-f0-9]{32}$', description='查询此条动态之前的记录。')] = None):
    """以游标读取可见动态，并附上当前账号的点赞状态。"""
    authors = visible_authors(db, user.id)
    statement = select(StudyPost, User).join(User, User.id == StudyPost.user_id).options(
        load_only(User.name, User.avatar_frame)).where(StudyPost.user_id.in_(authors))
    if before:
        cursor = db.get(StudyPost, before)
        if cursor is None or cursor.user_id not in authors:
            raise HTTPException(404, '动态位置已失效，请刷新广场')
        statement = statement.where(or_(StudyPost.created_at < cursor.created_at,
            and_(StudyPost.created_at == cursor.created_at, StudyPost.id < cursor.id)))
    rows = db.execute(statement.order_by(StudyPost.created_at.desc(), StudyPost.id.desc()).limit(PAGE_SIZE + 1)).all()
    page = rows[:PAGE_SIZE]
    ids = [post.id for post, _ in page]
    counts = dict(db.execute(select(StudyPostLike.post_id, func.count()).where(
        StudyPostLike.post_id.in_(ids)).group_by(StudyPostLike.post_id)).all()) if ids else {}
    liked = set(db.scalars(select(StudyPostLike.post_id).where(
        StudyPostLike.user_id == user.id, StudyPostLike.post_id.in_(ids)))) if ids else set()
    return {'items': [post_view(post, author, user.id, post.id in liked, counts.get(post.id, 0))
                      for post, author in page],
            'nextCursor': page[-1][0].id if len(rows) > PAGE_SIZE else None}


@router.post('/learning/feed', response_model=PostOut, status_code=201, summary='发布笔记或错题求助',
             responses={code: ERROR_RESPONSES[code] for code in (409, 429)})
def publish(body: NewPost, request: Request, user: CurrentUser, db: DB):
    """发布纯文本学习笔记或错题求助，供本人和已确认的搭子查看。"""
    rate(request, 'study_feed_publish', user.id, 10)
    enforce_limit(db, StudyPost, user.id, 500)
    row = StudyPost(user_id=user.id, **body.model_dump())
    db.add(row)
    db.flush()
    return post_view(row, user, user.id, False, 0)


@router.put('/learning/feed/{post_id}/like', response_model=LikeOut, summary='点赞或取消点赞',
            responses={code: ERROR_RESPONSES[code] for code in (404, 429)})
def like(post_id: PostId, body: LikeInput, request: Request, user: CurrentUser, db: DB):
    """设置本人在可见搭子动态上的点赞状态，每人最多一个赞。"""
    rate(request, 'study_feed_like', user.id, 60)
    row = db.scalar(select(StudyPost).where(StudyPost.id == post_id).with_for_update())
    if row is None or row.user_id not in visible_authors(db, user.id):
        raise HTTPException(404, '找不到这条学习动态')
    if row.user_id == user.id:
        raise HTTPException(422, '可以为搭子的动态点赞')
    previous = db.get(StudyPostLike, (row.id, user.id))
    if body.liked and previous is None:
        db.add(StudyPostLike(post_id=row.id, user_id=user.id))
    elif not body.liked and previous is not None:
        db.delete(previous)
    db.flush()
    count = db.scalar(select(func.count()).select_from(StudyPostLike).where(StudyPostLike.post_id == row.id))
    return {'liked': body.liked, 'likeCount': count}


@router.delete('/learning/feed/{post_id}', status_code=204, response_class=Response, summary='删除本人的动态',
               responses={404: ERROR_RESPONSES[404]})
def remove(post_id: PostId, user: CurrentUser, db: DB):
    """删除本人发布的动态及对应点赞。"""
    row = db.scalar(select(StudyPost).where(StudyPost.id == post_id, StudyPost.user_id == user.id).with_for_update())
    if row is None:
        raise HTTPException(404, '找不到这条学习动态')
    db.delete(row)
    return Response(status_code=204)
