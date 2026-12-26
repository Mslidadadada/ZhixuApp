"""从真实提交口覆盖前置依赖回溯、任务持久化与两个读取入口。"""
from datetime import timedelta

from sqlalchemy import update

from app.models import Attempt, utcnow

BASE = '/api/v1'


def setup_course(client, auth):
    course = client.post(BASE + '/courses', headers=auth, json={'name': '依赖回溯验证课程'}).json()['id']
    endpoint = BASE + f'/courses/{course}'
    nodes = {'base': '矩阵乘法定义', 'middle': '矩阵与向量相乘', 'target': '特征向量判定'}
    response = client.put(endpoint + '/knowledge', headers=auth, json={
        'title': '线性代数依赖', 'revision': 0,
        'nodes': [{'id': key, 'label': label, 'x': 100 + i * 140, 'y': 110}
                  for i, (key, label) in enumerate(nodes.items())],
        'links': [{'source': 'base', 'target': 'middle'}, {'source': 'middle', 'target': 'target'}],
    })
    assert response.status_code == 200, response.text
    questions = {}
    for name, node in [('base-a', 'base'), ('base-b', 'base'), ('middle', 'middle'), ('target', 'target')]:
        response = client.post(endpoint + '/questions', headers=auth, json={
            'title': f'{nodes[node]}练习 {name}', 'options': ['A', 'B'], 'answer': 0,
            'point': nodes[node], 'knowledgeNodeId': node, 'explanation': '检查定义及计算步骤。',
        })
        assert response.status_code == 201, response.text
        questions[name] = response.json()['id']
    return course, endpoint, questions


def grade(client, auth, question, key, choice=1):
    response = client.post(BASE + '/attempts', headers=auth, json={
        'questionId': question, 'choice': choice, 'submissionId': key})
    assert response.status_code == 200, response.text
    return response.json()['attempt']


def test_dependency_trace_creates_one_plan_with_stable_reason_and_is_reused(client, auth):
    course, endpoint, questions = setup_course(client, auth)
    grade(client, auth, questions['base-a'], 'base-a-incorrect')
    grade(client, auth, questions['base-a'], 'base-a-repeated')
    first = grade(client, auth, questions['target'], 'downstream-insufficient')['reviewDecision']
    assert first['mode'] == 'current'
    assert first['path'] == [{'id': 'target', 'label': '特征向量判定'}]
    grade(client, auth, questions['middle'], 'middle-only-one')
    grade(client, auth, questions['base-b'], 'base-b-incorrect')
    attempt = grade(client, auth, questions['target'], 'downstream-confirmed')
    result = attempt['reviewDecision']
    assert result['mode'] == 'prerequisite'
    assert [node['id'] for node in result['path']] == ['target', 'middle', 'base']
    assert (result['evidenceWrong'], result['evidenceTotal'], result['planStatus']) == (2, 2, 'scheduled')
    assert '矩阵乘法定义' in result['reason']
    task = client.get(BASE + '/tasks/' + result['taskId'], headers=auth).json()
    assert task['description'] == result['reason']
    assert task['target'].endswith(f'course={course}&node=base')
    assert len(task['subtasks']) == 2
    assert grade(client, auth, questions['target'], 'downstream-confirmed') == attempt

    cards = client.get(endpoint + '/knowledge/target/review-evidence', headers=auth).json()['items']
    assert cards[0]['reviewDecision'] == result
    report = client.get(BASE + '/reports/summary', headers=auth, params={'courseId': course}).json()
    assert report['reviewDecisions'][0]['decision'] == result
    assert report['reviewDecisions'][0]['attemptId'] == attempt['id']

    later = grade(client, auth, questions['target'], 'downstream-new-wrong')['reviewDecision']
    assert (later['taskId'], later['planStatus']) == (result['taskId'], 'existing')
    for subtask in task['subtasks']:
        response = client.patch(BASE + f"/tasks/{task['id']}/subtasks/{subtask['id']}",
                                headers=auth, json={'done': True})
        assert response.status_code == 200
    next_task = grade(client, auth, questions['target'], 'downstream-after-completed')['reviewDecision']
    assert next_task['planStatus'] == 'scheduled' and next_task['taskId'] != result['taskId']


def test_old_and_superseded_errors_do_not_trigger_prerequisite_intervention(client, auth, database):
    _, _, questions = setup_course(client, auth)
    past = grade(client, auth, questions['base-a'], 'old-base-attempt')
    with database.sessions.begin() as db:
        db.execute(update(Attempt).where(Attempt.id == past['id']).values(created_at=utcnow() - timedelta(days=15)))
    grade(client, auth, questions['base-b'], 'base-b-wrong')
    correct = grade(client, auth, questions['base-b'], 'base-b-recovered', choice=0)
    assert correct['reviewDecision'] is None
    result = grade(client, auth, questions['target'], 'downstream-after-recovery')['reviewDecision']
    assert result['mode'] == 'current' and result['evidenceTotal'] == 0
