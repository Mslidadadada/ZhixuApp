"""Assemble lecture provenance and variant status for this page of historical wrong answers."""
from sqlalchemy import and_, func, select

from .models import Attempt, Material, Question, Task, TaskAttempt, TaskQuestion
from .question_import import fingerprint
from .review_materials import ready_materials
from .serializers import iso
from .services import retrieve


def variant_candidates(db, user_id, course_id, node_id, *, lock=False):
    """按创建顺序读取本知识点仍在题库且未作答的候选题。"""
    attempted = select(Attempt.id).where(Attempt.user_id == user_id,
        Attempt.course_id == course_id, Attempt.question_id == Question.id).exists()
    query = select(Question.id, Question.title).where(
        Question.user_id == user_id, Question.course_id == course_id,
        Question.knowledge_node_id == node_id, Question.deleted_at.is_(None), ~attempted,
    ).order_by(Question.created_at, Question.id)
    return db.execute(query.with_for_update() if lock else query)


def evidence_cards(db, node, rows):
    """Use attempt snapshots for historical answers and current rows for actionable resources."""
    if not rows:
        return []
    wrong_by_question = {wrong.question_id: wrong for _, wrong, _ in rows}
    active = dict(db.execute(select(Question.id, Question.title).where(Question.user_id == node.user_id,
        Question.course_id == node.course_id, Question.knowledge_node_id == node.id,
        Question.id.in_(wrong_by_question), Question.deleted_at.is_(None))).all())
    candidate_titles = {fingerprint(title, ())[0] for _, title in
                        variant_candidates(db, node.user_id, node.course_id, node.id)} if active else set()
    material_ids = set()
    for wrong in wrong_by_question.values():
        snapshot = wrong.question_snapshot
        citation = snapshot.get('sourceEvidence') or {}
        material_ids.update((snapshot.get('source'), citation.get('materialId')))
    material_ids.discard(None)
    materials = {}
    if material_ids:
        materials = {row.id: row for row in db.execute(select(Material.id, Material.name, Material.parse_status)
            .where(Material.user_id == node.user_id, Material.course_id == node.course_id, Material.id.in_(material_ids)))}

    retests = card_retests(db, node, wrong_by_question)
    items = []
    for _, wrong, count in rows:
        source_kind, source = card_source(wrong.question_snapshot, materials)
        items.append({'questionId': wrong.question_id, 'title': wrong.question_snapshot.get('title', '练习题'),
            'wrongCount': count, 'lastWrongAt': iso(wrong.created_at), 'source': source, 'sourceKind': source_kind,
            'canSchedule': wrong.question_id in active,
            'hasVariant': wrong.question_id in active and bool(
                candidate_titles - {fingerprint(active[wrong.question_id], ())[0]}),
            'retest': retests.get(wrong.question_id), 'reviewDecision': wrong.question_snapshot.get('reviewDecision')})

    missing_sources = [item for item in items if item['source'] is None]
    if missing_sources:
        related = retrieve(node.label, ready_materials(db, node.user_id, node.course_id), practice=True)
        if related:
            for item in missing_sources:
                item.update(source=related[0], sourceKind='related')
    return items


def card_source(snapshot, materials):
    """Only link to current materials and use the original citation from the latest wrong snapshot."""
    citation = snapshot.get('sourceEvidence') or {}
    cited_material = materials.get(citation.get('materialId'))
    if cited_material and cited_material.parse_status == 'ready':
        return 'question', {**citation, 'name': cited_material.name}
    material = materials.get(snapshot.get('source')) or cited_material
    if material:
        return 'material', {'materialId': material.id, 'name': material.name}
    return 'unavailable', None


def card_retests(db, node, wrong_by_question):
    """Keep an existing actionable plan, then resolve newer submissions through their durable retestOf snapshot."""
    pending = select(Task.from_question, Task.id, Task.reminder_at, Question.id, Question.title).select_from(Task).join(
        TaskQuestion, and_(TaskQuestion.user_id == Task.user_id, TaskQuestion.task_id == Task.id)).join(
        Question, and_(Question.user_id == TaskQuestion.user_id, Question.id == TaskQuestion.question_id)).where(
        Task.user_id == node.user_id, Task.course_id == node.course_id, Task.kind == 'exercise', Task.done.is_(False),
        Task.from_question.in_(wrong_by_question), TaskQuestion.position == 0, TaskQuestion.completed_at.is_(None),
        Question.course_id == node.course_id, Question.knowledge_node_id == node.id, Question.id != Task.from_question
    ).order_by(Task.created_at, Task.id)
    retests = {origin: {'status': 'scheduled', 'questionId': variant, 'title': title, 'taskId': task_id,
                        'scheduledAt': iso(reminder) if reminder else None, 'submittedAt': None}
               for origin, task_id, reminder, variant, title in db.execute(pending)}
    remaining = wrong_by_question.keys() - retests.keys()
    if not remaining:
        return retests

    retest_of = Attempt.question_snapshot['retestOf'].as_string()
    latest = select(Attempt.id, retest_of.label('origin'), Attempt.question_id, Attempt.correct,
        Attempt.question_snapshot['title'].as_string().label('title'), Attempt.created_at,
        func.row_number().over(partition_by=retest_of,
            order_by=(Attempt.created_at.desc(), Attempt.id.desc())).label('rank')).where(
        Attempt.user_id == node.user_id, Attempt.course_id == node.course_id, Attempt.knowledge_node_id == node.id,
        retest_of.in_(remaining), Attempt.question_id != retest_of).subquery()
    submitted = select(latest, Task.id.label('task_id'), Task.reminder_at).outerjoin(TaskAttempt, and_(
        TaskAttempt.attempt_id == latest.c.id, TaskAttempt.user_id == node.user_id)).outerjoin(Task, and_(
        Task.id == TaskAttempt.task_id, Task.user_id == TaskAttempt.user_id, Task.course_id == node.course_id)
    ).where(latest.c.rank == 1)
    for row in db.execute(submitted):
        if row.created_at > wrong_by_question[row.origin].created_at:
            retests[row.origin] = {'status': 'passed' if row.correct else 'failed', 'questionId': row.question_id,
                'title': row.title or '练习题', 'taskId': row.task_id,
                'scheduledAt': iso(row.reminder_at) if row.reminder_at else None, 'submittedAt': iso(row.created_at)}
    return retests
