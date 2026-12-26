"""签到积分、任务奖励、补签与动态的事务和权限回归。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta

import pytest

from app.models import StudyCheckIn, StudyReward

API = '/api/v1'
LEARNING = API + '/learning'


def account(client):
    response = client.post(API + '/auth/demo')
    assert response.status_code == 201, response.text
    data = response.json()
    return data['user']['id'], {'Authorization': 'Bearer ' + data['accessToken']}


def new_task(client, headers):
    response = client.post(API + '/tasks', headers=headers, json={'title': '复习讲义'})
    assert response.status_code == 201, response.text
    task = response.json()
    return f"{API}/tasks/{task['id']}/subtasks/{task['subtasks'][0]['id']}"


def change_task(client, headers, path, done):
    response = client.patch(path, headers=headers, json={'done': done})
    assert response.status_code == 200, response.text
    assert response.json()['done'] is done


def test_rewards_makeup_and_avatar_persist(client, monkeypatch):
    _, headers = account(client)
    today = date(2026, 12, 25)
    monkeypatch.setattr('app.learning_activity.today_local', lambda: today)
    wallet_path = LEARNING + '/rewards'
    redeem_path = wallet_path + '/redeem'
    makeup_path = LEARNING + '/check-in/makeup'
    card = {'item': 'makeup-card', 'requestId': 'redeem-card-000001'}
    assert client.post(redeem_path, headers=headers, json=card).status_code == 409
    assert client.patch(wallet_path + '/frame', headers=headers, json={'frame': 'teal-orbit'}).status_code == 409
    assert client.post(makeup_path, headers=headers, json={'day': '2026-12-24'}).status_code == 409

    sign = client.post(LEARNING + '/check-in', headers=headers)
    assert sign.json()['pointsEarned'] == 5
    paths = [new_task(client, headers) for _ in range(5)]
    for path in paths[:3]:
        change_task(client, headers, path, True)
    change_task(client, headers, paths[0], False)
    change_task(client, headers, paths[0], True)
    wallet = client.get(wallet_path, headers=headers).json()
    assert (wallet['points'], wallet['cards'], wallet['tasksTowardCard']) == (35, 1, 0)
    assert client.post(makeup_path, headers=headers, json={'day': '2026-12-25'}).status_code == 422
    assert client.post(makeup_path, headers=headers, json={'day': '2026-12-18'}).status_code == 422

    body = {'day': '2026-12-19'}
    signed = client.post(makeup_path, headers=headers, json=body).json()
    retry = client.post(makeup_path, headers=headers, json=body).json()
    assert signed['created'] and not retry['created']
    assert (retry['wallet']['cards'], retry['wallet']['points']) == (0, 35)
    days = client.get(LEARNING + '/achievements', headers=headers).json()['recentDays']
    assert (days[0]['checkIn'], days[0]['canMakeUp']) == ('makeup', False)

    exchanged = client.post(redeem_path, headers=headers, json=card).json()
    assert (exchanged['points'], exchanged['cards']) == (15, 1)
    assert client.post(redeem_path, headers=headers, json=card).json() == exchanged
    assert client.post(redeem_path, headers=headers, json={**card, 'item': 'teal-orbit'}).status_code == 409
    for path in paths[3:]:
        change_task(client, headers, path, True)
    frame = {'item': 'teal-orbit', 'requestId': 'redeem-frame-0001'}
    assert client.post(redeem_path, headers=headers, json=frame).json()['points'] == 0
    assert client.post(redeem_path, headers=headers, json={**frame, 'requestId': 'redeem-frame-0002'}).json()['points'] == 0
    assert client.patch(wallet_path + '/frame', headers=headers, json={'frame': 'teal-orbit'}).json()['avatarFrame'] == 'teal-orbit'
    assert client.get(API + '/auth/me', headers=headers).json()['profile']['avatarFrame'] == 'teal-orbit'
    assert client.patch(wallet_path + '/frame', headers=headers, json={'frame': None}).json()['avatarFrame'] is None


def test_badge_wall_counts_early_hours_and_preserves_unlocked_badges(client, database, monkeypatch):
    user_id, headers = account(client)
    first = date(2026, 12, 20)
    with database.sessions.begin() as db:
        for index in range(3):
            day = first + timedelta(days=index)
            db.add(StudyCheckIn(user_id=user_id, day=day, checked_at=datetime(2026, 12, day.day - 1, 22)))
        db.add(StudyCheckIn(user_id=user_id, day=first + timedelta(days=3),
            checked_at=datetime(2026, 12, 22, 23), is_makeup=True))
        db.add(StudyCheckIn(user_id=user_id, day=first + timedelta(days=4),
            checked_at=datetime(2026, 12, 24, 0)))

    def early_badge():
        achievements = client.get(LEARNING + '/achievements', headers=headers).json()
        return next(badge for badge in achievements['badges'] if badge['id'] == 'early')

    with database.sessions.begin() as db:
        db.delete(db.get(StudyCheckIn, (user_id, first)))
    assert (early_badge()['progress'], early_badge()['earned']) == (2, False)
    monkeypatch.setattr('app.learning_activity.today_local', lambda: date(2026, 12, 25))
    monkeypatch.setattr('app.learning_activity.utcnow', lambda: datetime(2026, 12, 24, 21))
    assert client.post(LEARNING + '/check-in', headers=headers).status_code == 200
    assert early_badge()['earned'] is True
    with database.sessions.begin() as db:
        db.delete(db.get(StudyCheckIn, (user_id, first + timedelta(days=1))))
    assert early_badge()['earned'] is True


def test_repeating_a_task_completed_before_rollout_never_grants_rewards(client, database):
    user_id, headers = account(client)
    path = new_task(client, headers)
    task_id = path.split('/tasks/')[1].split('/subtasks/')[0]
    with database.sessions.begin() as db:
        db.add(StudyReward(user_id=user_id, kind='legacy-task', source=task_id))
    change_task(client, headers, path, True)
    wallet = client.get(LEARNING + '/rewards', headers=headers).json()
    assert (wallet['points'], wallet['cards'], wallet['tasksTowardCard']) == (0, 0, 0)


def test_feed_visibility_and_one_like_per_buddy(client):
    _, author = account(client)
    buddy_id, buddy = account(client)
    _, stranger = account(client)
    feed_path = LEARNING + '/feed'
    draft = {'kind': 'help', 'title': '这道错题怎么做？', 'body': '我把第二步的符号写反了。'}
    response = client.post(feed_path, headers=author, json=draft)
    assert response.status_code == 201, response.text
    post = response.json()
    path = f"{feed_path}/{post['id']}"
    assert client.get(feed_path, headers=buddy).json()['items'] == []
    invite = client.post(LEARNING + '/buddies', headers=author, json={'code': buddy_id}).json()
    relation = LEARNING + '/buddies/' + invite['id']
    assert client.get(feed_path, headers=buddy).json()['items'] == []
    assert client.patch(relation, headers=buddy).status_code == 200
    visible = client.get(feed_path, headers=buddy).json()['items']
    assert visible == [{**post, 'mine': False}]
    assert client.get(feed_path, headers=stranger).json()['items'] == []
    assert client.put(path + '/like', headers=stranger, json={'liked': True}).status_code == 404
    assert client.put(path + '/like', headers=author, json={'liked': True}).status_code == 422
    for _ in range(2):
        assert client.put(path + '/like', headers=buddy, json={'liked': True}).json() == {'liked': True, 'likeCount': 1}
    assert client.get(feed_path, headers=author).json()['items'][0]['likeCount'] == 1
    assert client.put(path + '/like', headers=buddy, json={'liked': False}).json() == {'liked': False, 'likeCount': 0}
    assert client.delete(path, headers=buddy).status_code == 404
    assert client.delete(relation, headers=author).status_code == 204
    assert client.get(feed_path, headers=buddy).json()['items'] == []
    assert client.put(path + '/like', headers=buddy, json={'liked': True}).status_code == 404
    assert client.delete(path, headers=author).status_code == 204


def test_mysql_parallel_rewards_never_double_grant_or_overdraw(client, database):
    if database.engine.dialect.name != 'mysql':
        pytest.skip('验证 MySQL 行锁')
    _, headers = account(client)
    sign_path = LEARNING + '/check-in'
    make_up_path = sign_path + '/makeup'
    reward_path = LEARNING + '/rewards'
    with ThreadPoolExecutor(max_workers=2) as pool:
        signed = list(pool.map(lambda _: client.post(sign_path, headers=headers), range(2)))
        assert [response.status_code for response in signed] == [200, 200]
        assert sum(response.json()['pointsEarned'] for response in signed) == 5
        paths = [new_task(client, headers) for _ in range(2)]
        list(pool.map(lambda path: change_task(client, headers, path, True), paths))
        redeemed = list(pool.map(lambda index: client.post(reward_path + '/redeem', headers=headers,
            json={'item': 'makeup-card', 'requestId': f'parallel-redeem-{index}'}), range(2)))
        assert sorted(response.status_code for response in redeemed) == [200, 409]
        today = date.fromisoformat(signed[0].json()['day'])
        made_up = list(pool.map(lambda index: client.post(make_up_path, headers=headers,
            json={'day': (today - timedelta(days=index)).isoformat()}), (1, 2)))
        assert sorted(response.status_code for response in made_up) == [200, 409]
    wallet = client.get(reward_path, headers=headers).json()
    assert (wallet['points'], wallet['cards']) == (5, 0)
