"""验证签到去重、学习日期口径、搭子权限及日周月榜。"""
from datetime import date, datetime

from sqlalchemy import update

from app.models import Attempt, Task, User

BASE = '/api/v1/learning'


def guest(client):
    response = client.post('/api/v1/auth/demo')
    assert response.status_code == 201
    data = response.json()
    return data['user']['id'], {'Authorization': 'Bearer ' + data['accessToken']}


def test_check_in_and_achievements_use_distinct_shanghai_learning_days(client, database, monkeypatch):
    user_id, headers = guest(client)
    monkeypatch.setattr('app.learning_activity.today_local', lambda: date(2026, 12, 25))
    assert client.get(BASE + '/check-in', headers=headers).json()['checkedIn'] is False
    first = client.post(BASE + '/check-in', headers=headers).json()
    repeated = client.post(BASE + '/check-in', headers=headers).json()
    assert first == {**repeated, 'created': True, 'pointsEarned': 5}
    assert repeated['pointsEarned'] == 0
    assert repeated['created'] is False and repeated['message']
    assert client.post('/api/v1/attempts', headers=headers, json={
        'questionId': 'q1', 'choice': 0, 'submissionId': 'learning-previous-evening',
    }).status_code == 200
    with database.sessions.begin() as db:
        db.execute(update(Attempt).where(Attempt.user_id == user_id).values(created_at=datetime(2026, 12, 24, 16, 0)))
        db.add(Task(user_id=user_id, title='读完讲义', minutes=5, done=True, completed_at=datetime(2026, 12, 23, 16, 0)))
    result = client.get(BASE + '/achievements', headers=headers)
    assert result.status_code == 200, result.text
    stats = result.json()
    assert stats['learningDays'] == 2 and stats['checkInDays'] == 1
    assert stats['completedTasks'] >= 1
    assert [day['day'] for day in stats['recentDays'] if day['active']] == ['2026-12-24', '2026-12-25']
    assert client.get(BASE + '/achievements').status_code == 401


def test_buddies_confirm_before_chat_and_rank_only_accepted_accounts(client, database, monkeypatch):
    first, headers = guest(client)
    second, recipient = guest(client)
    third, outsider = guest(client)
    assert client.get(BASE + '/buddies', headers=headers).json()['code'] == first
    invitation = client.post(BASE + '/buddies', headers=headers, json={'code': second})
    assert invitation.status_code == 200
    relation = invitation.json()['id']
    path = BASE + '/buddies/' + relation
    messages = path + '/messages'
    incoming = client.get(BASE + '/buddies', headers=recipient).json()['items']
    assert incoming[0]['id'] == relation and incoming[0]['status'] == 'incoming'
    assert client.post(BASE + '/buddies', headers=recipient, json={'code': first}).json()['id'] == relation
    assert client.patch(path, headers=headers).status_code == 403
    assert client.post(messages, headers=headers, json={'text': '先学习吧'}).status_code == 404
    assert client.patch(path, headers=recipient).json()['status'] == 'accepted'
    assert client.get(messages, headers=outsider).status_code == 404
    assert client.post(messages, headers=outsider, json={'text': '无关消息'}).status_code == 404
    assert client.post(messages, headers=headers, json={'text': '   '}).status_code == 422
    sent = client.post(messages, headers=headers, json={'text': '今晚一起复习。'})
    assert sent.status_code == 201 and sent.json()['mine'] is True
    replied = client.post(messages, headers=recipient, json={'text': '好，我先读讲义。'})
    assert replied.status_code == 201
    result = client.get(messages, headers=recipient).json()
    assert [(item['text'], item['mine']) for item in result['items']] == [
        ('今晚一起复习。', False), ('好，我先读讲义。', True),
    ]
    assert client.get(messages, headers=recipient, params={'before': replied.json()['id']}).json()['items'][0]['id'] == sent.json()['id']

    monkeypatch.setattr('app.learning_activity.today_local', lambda: date(2026, 12, 25))
    monkeypatch.setattr('app.study_buddies.today_local', lambda: date(2026, 12, 25))
    assert client.post(BASE + '/check-in', headers=recipient).status_code == 200
    with database.sessions.begin() as db:
        db.add(Task(user_id=second, title='本月旧任务', minutes=5, done=True, completed_at=datetime(2026, 12, 5, 12)))
        db.add(Task(user_id=second, title='本周任务', minutes=5, done=True, completed_at=datetime(2026, 12, 22, 12)))
        db.add(Task(user_id=first, title='今日任务', minutes=5, done=True, completed_at=datetime(2026, 12, 25, 12)))
    for period, start, days in [('day', '2026-12-25', 1), ('week', '2026-12-21', 2), ('month', '2026-12-01', 3)]:
        response = client.get(BASE + '/ranking', headers=headers, params={'period': period})
        assert response.status_code == 200, response.text
        result = response.json()
        assert result['start'] == start and result['end'] == '2026-12-25'
        assert {row['userId'] for row in result['items']} == {first, second}
        assert next(row for row in result['items'] if row['userId'] == second)['learningDays'] == days
    assert [row['userId'] for row in client.get(BASE + '/ranking', headers=outsider).json()['items']] == [third]
    assert client.delete(path, headers=headers).status_code == 204
    assert client.get(messages, headers=recipient).status_code == 404
    assert [row['userId'] for row in client.get(BASE + '/ranking', headers=recipient).json()['items']] == [second]


def test_buddy_avatar_is_shared_after_acceptance_and_reflects_profile_changes(client, database):
    _, viewer = guest(client)
    user_id, buddy = guest(client)
    _, outsider = guest(client)
    avatar = 'data:image/jpeg;base64,/9j/2Q=='
    assert client.patch('/api/v1/profile', headers=buddy, json={'avatar': avatar}).status_code == 200
    with database.sessions.begin() as db:
        db.get(User, user_id).avatar_frame = 'teal-orbit'

    pending = client.post(BASE + '/buddies', headers=viewer, json={'code': user_id}).json()
    path = BASE + '/buddies/' + pending['id']
    assert (pending['avatar'], pending['avatarFrame']) == ('', None)
    assert client.get(BASE + '/buddies', headers=outsider).json()['items'] == []
    assert client.patch(path, headers=buddy).status_code == 200

    def current_buddy():
        return client.get(BASE + '/buddies', headers=viewer).json()['items'][0]

    assert (current_buddy()['avatar'], current_buddy()['avatarFrame']) == (avatar, 'teal-orbit')
    assert client.patch('/api/v1/profile', headers=buddy, json={'avatar': ''}).status_code == 200
    assert current_buddy()['avatar'] == ''


def test_buddy_reads_are_private_and_only_clear_the_received_messages_seen(client):
    viewer_id, viewer = guest(client)
    _, first = guest(client)
    _, second = guest(client)

    def add_conversation(sender):
        result = client.post(BASE + '/buddies', headers=sender, json={'code': viewer_id})
        relation = result.json()['id']
        assert client.patch(BASE + '/buddies/' + relation, headers=viewer).status_code == 200
        return relation

    first_id = add_conversation(first)
    second_id = add_conversation(second)
    path = BASE + '/buddies/' + first_id
    second_path = BASE + '/buddies/' + second_id
    unread_path = BASE + '/buddies/unread'

    def unread(headers):
        result = client.get(unread_path, headers=headers).json()
        assert result['count'] == sum(row['count'] for row in result['items'])
        return {row['buddyId']: row['count'] for row in result['items']}

    own = client.post(path + '/messages', headers=viewer, json={'text': '我先去复习。'}).json()
    arrived = client.post(path + '/messages', headers=first, json={'text': '我也来。'}).json()
    first_page = client.get(path + '/messages', headers=viewer).json()['items']
    assert [(item['id'], item['unread']) for item in first_page] == [(own['id'], False), (arrived['id'], True)]
    later = client.post(path + '/messages', headers=first, json={'text': '晚点再做错题。'}).json()
    unrelated = client.post(second_path + '/messages', headers=second, json={'text': '笔记整理好了。'}).json()
    assert unread(viewer) == {first_id: 2, second_id: 1}
    assert unread(first) == {first_id: 1}
    assert unread(second) == {}
    read_path = path + '/read'
    for invalid in (own['id'], unrelated['id']):
        assert client.put(read_path, headers=viewer, json={'messageId': invalid}).status_code == 404
    assert client.put(read_path, headers=second, json={'messageId': arrived['id']}).status_code == 404
    for _ in range(2):
        assert client.put(read_path, headers=viewer, json={'messageId': arrived['id']}).status_code == 204
    assert unread(viewer) == {first_id: 1, second_id: 1}
    assert client.put(read_path, headers=viewer, json={'messageId': later['id']}).status_code == 204
    assert unread(viewer) == {second_id: 1}
    assert unread(first) == {first_id: 1}
    assert client.delete(second_path, headers=second).status_code == 204
    assert unread(viewer) == {}


def test_incoming_message_notifies_only_the_recipient_socket(client):
    receiver_id, receiver = guest(client)
    _, sender = guest(client)
    relation = client.post(BASE + '/buddies', headers=sender, json={'code': receiver_id}).json()['id']
    path = BASE + '/buddies/' + relation
    assert client.patch(path, headers=receiver).status_code == 200
    socket_path = '/api/v1/notifications/ws'
    with client.websocket_connect(socket_path) as incoming, client.websocket_connect(socket_path) as outgoing:
        for socket, headers in ((incoming, receiver), (outgoing, sender)):
            socket.send_json({'type': 'authenticate', 'token': headers['Authorization'].split()[1]})
            assert socket.receive_json() == {'type': 'ready'}
        result = client.post(path + '/messages', headers=sender, json={'text': '有空一起复习吗？'})
        assert result.status_code == 201
        assert incoming.receive_json() == {'type': 'buddy.messages.changed'}
        outgoing.send_json({'type': 'ping'})
        assert outgoing.receive_json() == {'type': 'pong'}
