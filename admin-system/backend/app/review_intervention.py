"""从错题沿前置依赖寻找复习位置，保存可核对的决策依据。"""
from collections import defaultdict, deque
from datetime import timedelta
from hashlib import sha256
from urllib.parse import urlencode

from sqlalchemy import Integer, func, select
from sqlalchemy.exc import IntegrityError

from .models import Attempt, KnowledgeEdge, KnowledgeNode, Task, TaskSubtask

WINDOW_DAYS = 14
REVIEW_KEY_PREFIX = 'dependency-review:'


def prerequisite_paths(db, attempt, nodes):
    """从当前点沿 source → target 的反方向搜索，循环边与重复路径只访问一次。"""
    parents = defaultdict(list)
    edges = db.execute(select(KnowledgeEdge.source, KnowledgeEdge.target).where(
        KnowledgeEdge.user_id == attempt.user_id, KnowledgeEdge.course_id == attempt.course_id)
        .order_by(KnowledgeEdge.source, KnowledgeEdge.target))
    for source, target in edges:
        if source in nodes and target in nodes:
            parents[target].append(source)
    origin = attempt.knowledge_node_id
    paths = {origin: [origin]}
    pending = deque([origin])
    while pending:
        target = pending.popleft()
        for source in parents[target]:
            if source not in paths:
                paths[source] = [*paths[target], source]
                pending.append(source)
    return paths


def recent_practice(db, attempt, ancestors):
    """在 14 天内，每个前置节点的每道题只用最近一次作答作为证据。"""
    if not ancestors:
        return {}
    ranked = select(Attempt.knowledge_node_id.label('node'), Attempt.correct.label('correct'),
        func.row_number().over(partition_by=(Attempt.knowledge_node_id, Attempt.question_id),
            order_by=(Attempt.created_at.desc(), Attempt.id.desc())).label('rank')).where(
        Attempt.user_id == attempt.user_id, Attempt.course_id == attempt.course_id,
        Attempt.knowledge_node_id.in_(ancestors),
        Attempt.created_at >= attempt.created_at - timedelta(days=WINDOW_DAYS),
        Attempt.created_at < attempt.created_at).subquery()
    rows = db.execute(select(ranked.c.node, func.count(), func.sum(ranked.c.correct.cast(Integer)))
        .where(ranked.c.rank == 1).group_by(ranked.c.node))
    return {node: (total - int(correct), total) for node, total, correct in rows}


def intervention_plan(db, attempt, target, label, reason):
    """同一课程和起终点仅保留一条自动待办，复用原复习计划入口。"""
    key = REVIEW_KEY_PREFIX + sha256(
        f'{attempt.course_id}\0{attempt.knowledge_node_id}\0{target}'.encode()).hexdigest()
    pending_query = select(Task.id).where(Task.user_id == attempt.user_id, Task.active_key == key).with_for_update()
    existing = db.scalar(pending_query)
    if existing:
        return existing, 'existing'
    if db.scalar(select(func.count()).select_from(Task).where(Task.user_id == attempt.user_id)) >= 1000:
        return None, 'limit'
    destination = '/app/knowledge?' + urlencode({'course': attempt.course_id, 'node': target})
    try:
        with db.begin_nested():
            task = Task(user_id=attempt.user_id, course_id=attempt.course_id, kind='custom',
                title=('错题归因 · ' + label)[:60], description=reason[:200], minutes=10,
                planned_date=(attempt.created_at + timedelta(hours=8)).date(),
                target=destination if len(destination) <= 200 else '/app/knowledge', active_key=key)
            db.add(task)
            db.flush()
            for position, title in enumerate((f'回顾「{label}」的定义、条件和典型例题',
                                               f'练习「{label}」，记录仍有疑问的步骤')):
                db.add(TaskSubtask(user_id=attempt.user_id, task_id=task.id, position=position, title=title[:200]))
    except IntegrityError:
        existing = db.scalar(pending_query)
        if not existing:
            raise
        return existing, 'existing'
    db.info.setdefault('notification_users', set()).add(attempt.user_id)
    return task.id, 'scheduled'


def diagnose_wrong_attempt(db, attempt):
    """选中有足够历史错题证据的最近前置点，证据不足时保守复习当前点。"""
    origin = attempt.knowledge_node_id
    if attempt.correct or not origin:
        return None
    nodes = dict(db.execute(select(KnowledgeNode.id, KnowledgeNode.label).where(
        KnowledgeNode.user_id == attempt.user_id, KnowledgeNode.course_id == attempt.course_id)).all())
    if origin not in nodes:
        return None
    paths = prerequisite_paths(db, attempt, nodes)
    evidence = recent_practice(db, attempt, paths.keys() - {origin})
    candidates = [node for node, (wrong, total) in evidence.items() if wrong >= 2 and wrong * 2 > total]
    if candidates:
        target = min(candidates, key=lambda node: (len(paths[node]), -evidence[node][0], node))
        wrong, total = evidence[target]
        reason = f'前置点「{nodes[target]}」近 {WINDOW_DAYS} 天的 {total} 道不同题中有 {wrong} 道最近一次答错，先复习此点。'
        mode = 'prerequisite'
    else:
        target, wrong, total = origin, 0, 0
        reason = (f'现有前置练习证据不足以定位缺口，先复习本次答错对应的「{nodes[origin]}」。'
                  if len(paths) > 1 else f'星图中暂无可回溯的前置点，先复习本次答错对应的「{nodes[origin]}」。')
        mode = 'current'
    task_id, status = intervention_plan(db, attempt, target, nodes[target], reason)
    return {'mode': mode, 'path': [{'id': node, 'label': nodes[node]} for node in paths[target]],
            'reason': reason, 'evidenceWrong': wrong, 'evidenceTotal': total,
            'taskId': task_id, 'planStatus': status}
