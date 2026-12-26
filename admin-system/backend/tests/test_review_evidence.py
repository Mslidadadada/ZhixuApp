"""Exercise node cards through the student APIs and isolated database."""
import pytest
from fastapi import HTTPException


BASE = '/api/v1'


@pytest.fixture
def evidence_course(client, auth):
    course = client.post(BASE + '/courses', headers=auth, json={'name': '证据卡课程'}).json()['id']
    response = client.put(BASE + f'/courses/{course}/knowledge', headers=auth, json={
        'title': '证据卡课程', 'revision': 0, 'links': [], 'nodes': [
            {'id': 'vector', 'label': '特征向量', 'x': 100, 'y': 80},
            {'id': 'other', 'label': '矩阵乘法', 'x': 200, 'y': 80},
        ],
    })
    assert response.status_code == 200, response.text
    return course


def create_question(client, auth, course, title, node='vector', **fields):
    response = client.post(BASE + f'/courses/{course}/questions', headers=auth, json={
        'title': title, 'options': ['成立', '不成立'], 'answer': 0, 'point': '特征向量',
        'explanation': '题库解析', 'knowledgeNodeId': node, **fields,
    })
    assert response.status_code == 201, response.text
    return response.json()['id']


def upload(client, auth, course, filename, content):
    response = client.post(BASE + f'/courses/{course}/materials', headers=auth,
                           files={'file': (filename, content.encode(), 'text/plain')})
    assert response.status_code == 201, response.text
    return response.json()


def submit(client, auth, question_id, choice, submission_id, task_id=None):
    body = {'questionId': question_id, 'choice': choice, 'submissionId': submission_id}
    if task_id:
        body['taskId'] = task_id
    response = client.post(BASE + '/attempts', headers=auth, json=body)
    assert response.status_code == 200, response.text
    return response.json()['attempt']


def read_cards(client, auth, course, node='vector', **params):
    response = client.get(BASE + f'/courses/{course}/knowledge/{node}/review-evidence',
                          headers=auth, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def original_card(client, auth, course, original):
    return next(item for item in read_cards(client, auth, course)['items'] if item['questionId'] == original)


def test_cards_are_scoped_and_paginated_by_latest_wrong(client, auth, evidence_course):
    course = evidence_course
    first = create_question(client, auth, course, '第一道错题')
    second = create_question(client, auth, course, '第二道错题')
    other = create_question(client, auth, course, '其他节点错题', 'other')
    submit(client, auth, first, 1, 'evidence-first-wrong')
    latest = submit(client, auth, first, 1, 'evidence-first-repeated')
    submit(client, auth, second, 1, 'evidence-second-wrong')
    submit(client, auth, other, 1, 'evidence-other-wrong')
    submit(client, auth, first, 0, 'evidence-correct-later')

    page = read_cards(client, auth, course, limit=1, offset=1)
    assert page == {'courseId': course, 'nodeId': 'vector', 'limit': 1, 'offset': 1, 'total': 2, 'items': [{
        'questionId': first, 'title': '第一道错题', 'wrongCount': 2, 'lastWrongAt': latest['date'],
        'source': None, 'sourceKind': 'unavailable', 'canSchedule': True, 'hasVariant': False, 'retest': None,
        'reviewDecision': latest['reviewDecision'],
    }]}
    empty = read_cards(client, auth, course, offset=2)
    assert (empty['items'], empty['total'], empty['limit']) == ([], 2, 5)
    assert read_cards(client, auth, course, 'other')['items'][0]['questionId'] == other
    endpoint = BASE + f'/courses/{course}/knowledge/vector/review-evidence'
    assert client.get(endpoint).status_code == 401
    assert client.get(endpoint, headers=auth, params={'limit': 0}).status_code == 422
    assert client.get(endpoint.replace('/vector/', '/unknown/'), headers=auth).status_code == 404
    guest = client.post(BASE + '/auth/demo').json()['accessToken']
    assert client.get(endpoint, headers={'Authorization': 'Bearer ' + guest}).status_code == 404


def test_citation_uses_latest_wrong_snapshot_and_falls_back_when_removed(client, auth, evidence_course):
    course = evidence_course
    exact = upload(client, auth, course, '准确讲义.txt', '📝\n特征向量方向不变。')
    related = upload(client, auth, course, '相关讲义.txt', '这里介绍特征向量与特征值。')
    other_course = client.post(BASE + '/courses', headers=auth, json={'name': '另外一门课程'}).json()['id']
    upload(client, auth, other_course, '课程外讲义.txt', '特征向量与特征值。')
    fields = {'materialId': exact['id'], 'name': '客户端名称', 'excerpt': '特征向量方向不变。',
              'start': 3, 'end': 12}
    exact_question = create_question(client, auth, course, '有原文引用的题', sourceEvidence=fields)
    plain_question = create_question(client, auth, course, '仅关联讲义的题', source=related['id'])
    submit(client, auth, exact_question, 1, 'evidence-exact-wrong')
    submit(client, auth, plain_question, 1, 'evidence-material-wrong')

    citation = original_card(client, auth, course, exact_question)
    assert citation['sourceKind'] == 'question'
    assert citation['source'] == {**fields, 'name': exact['name'], 'page': None}
    material = original_card(client, auth, course, plain_question)
    assert material['sourceKind'] == 'material'
    assert material['source']['materialId'] == related['id']
    assert material['source'].get('excerpt') is None

    assert client.delete(BASE + '/materials/' + exact['id'], headers=auth).status_code == 204
    fallback = original_card(client, auth, course, exact_question)
    assert fallback['sourceKind'] == 'related'
    assert fallback['source']['materialId'] == related['id']
    assert fallback['source']['excerpt'] == '这里介绍特征向量与特征值。'
    assert client.delete(BASE + '/materials/' + related['id'], headers=auth).status_code == 204
    unavailable = original_card(client, auth, course, exact_question)
    assert unavailable['sourceKind'] == 'unavailable'
    assert unavailable['source'] is None


def test_retest_result_follows_linked_submissions_and_survives_task_deletion(client, auth, evidence_course):
    course = evidence_course
    original = create_question(client, auth, course, '作为复测起点的错题')
    second = create_question(client, auth, course, '另一个起点的错题')
    first_variant = create_question(client, auth, course, '第一道变式题干')
    next_variant = create_question(client, auth, course, '下一道变式题干')
    submit(client, auth, original, 1, 'evidence-origin-wrong')
    submit(client, auth, second, 1, 'evidence-second-origin-wrong')
    submit(client, auth, original, 0, 'evidence-origin-correct')
    endpoint = BASE + f'/mistakes/{original}/retest'
    plan = client.post(endpoint, headers=auth)
    assert plan.status_code == 200, plan.text
    task = plan.json()['task']
    scheduled = {'status': 'scheduled', 'questionId': first_variant, 'title': '第一道变式题干',
                 'taskId': task['id'], 'scheduledAt': task['reminderAt'], 'submittedAt': None}
    assert original_card(client, auth, course, original)['retest'] == scheduled
    assert original_card(client, auth, course, second)['retest'] is None
    submit(client, auth, original, 1, 'evidence-origin-wrong-while-task-pending')
    assert original_card(client, auth, course, original)['retest'] == scheduled
    updated = client.patch(BASE + '/tasks/' + task['id'], headers=auth, json={'title': '编辑后的复测计划'})
    assert updated.status_code == 200, updated.text
    assert original_card(client, auth, course, original)['retest'] == scheduled
    submit(client, auth, first_variant, 0, 'evidence-variant-without-task')
    assert original_card(client, auth, course, original)['retest'] == scheduled

    wrong = submit(client, auth, first_variant, 1, 'evidence-variant-wrong', task['id'])
    failed = {**scheduled, 'status': 'failed', 'submittedAt': wrong['date']}
    assert original_card(client, auth, course, original)['retest'] == failed
    assert original_card(client, auth, course, second)['retest'] is None
    assert client.delete(BASE + '/tasks/' + task['id'], headers=auth).status_code == 204
    assert original_card(client, auth, course, original)['retest'] == {
        **failed, 'taskId': None, 'scheduledAt': None,
    }

    retry = client.post(endpoint, headers=auth).json()['task']
    assert original_card(client, auth, course, original)['retest'] == {
        'status': 'scheduled', 'questionId': next_variant, 'title': '下一道变式题干',
        'taskId': retry['id'], 'scheduledAt': retry['reminderAt'], 'submittedAt': None,
    }
    correct = submit(client, auth, next_variant, 0, 'evidence-retry-correct', retry['id'])
    assert client.delete(BASE + '/tasks/' + retry['id'], headers=auth).status_code == 204
    assert original_card(client, auth, course, original)['retest'] == {
        'status': 'passed', 'questionId': next_variant, 'title': '下一道变式题干',
        'taskId': None, 'scheduledAt': None, 'submittedAt': correct['date'],
    }
    submit(client, auth, original, 1, 'evidence-origin-wrong-again')
    assert original_card(client, auth, course, original)['retest'] is None
    assert client.delete(BASE + f'/courses/{course}/questions/{original}', headers=auth).status_code == 204
    assert original_card(client, auth, course, original)['canSchedule'] is False


def test_approved_draft_creates_exact_retest_atomically(client, auth, evidence_course, monkeypatch):
    course = evidence_course
    question = create_question(client, auth, course, '特征向量的定义')
    submit(client, auth, question, 1, 'evidence-no-variant-wrong')
    assert original_card(client, auth, course, question)['hasVariant'] is False
    endpoint = BASE + f'/mistakes/{question}/retest'
    assert client.post(endpoint, headers=auth).status_code == 409
    text = '非零向量经矩阵作用后若只发生标量倍数变化，则为特征向量。'
    material = upload(client, auth, course, '特征向量讲义.txt', text)
    draft = {
        'title': '若非零向量 x 满足 Ax = -2x，这能说明什么？',
        'options': ['x 是 A 的特征向量', 'x 必为零向量', 'A 必为零矩阵', 'A 必等于单位矩阵'],
        'answer': 0, 'explanation': text, 'point': '特征向量', 'knowledgeNodeId': 'vector',
        'sourceEvidence': {'materialId': material['id'], 'name': material['name'],
                           'excerpt': text, 'start': 0, 'end': len(text)},
    }
    bank = BASE + '/questions'
    assert client.post(endpoint, headers=auth, json={**draft, 'knowledgeNodeId': 'other'}).status_code == 409
    assert client.post(endpoint, headers=auth, json={**draft, 'sourceEvidence': None}).status_code == 422
    assert client.post(endpoint, headers=auth, json={**draft, 'title': '特征向量的定义'}).status_code == 409
    assert client.get(bank, headers=auth, params={'courseId': course}).json()['total'] == 1

    def fail_plan(*_):
        """模拟题目已 flush 后计划关联写入失败。"""
        raise HTTPException(503, '测试中的计划写入失败')

    with monkeypatch.context() as patch:
        patch.setattr('app.study.add_task_questions', fail_plan)
        assert client.post(endpoint, headers=auth, json=draft).status_code == 503
    assert client.get(bank, headers=auth, params={'courseId': course}).json()['total'] == 1
    assert original_card(client, auth, course, question)['retest'] is None

    create_question(client, auth, course, '审核期间新加入的另一道练习题')
    assert original_card(client, auth, course, question)['hasVariant'] is True
    saved = client.post(endpoint, headers=auth, json=draft)
    assert saved.status_code == 200, saved.text
    task = saved.json()['task']
    repeated = client.post(endpoint, headers=auth, json=draft).json()
    assert repeated['created'] is False and repeated['task']['id'] == task['id']
    assert client.get(bank, headers=auth, params={'courseId': course}).json()['total'] == 3
    variant = task['questionIds'][0]
    scheduled = original_card(client, auth, course, question)['retest']
    assert scheduled['status'] == 'scheduled' and scheduled['title'] == draft['title']
    submit(client, auth, variant, 0, 'evidence-approved-variant-correct', task['id'])
    assert original_card(client, auth, course, question)['retest']['status'] == 'passed'
