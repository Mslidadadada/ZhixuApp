from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import SQLAlchemyError

from app.models import Course, Material, Question, User, utcnow
from app.security import token_digest


BASE = '/api/v1/admin'
USERNAME = 'verification-admin'
PASSWORD = 'test-only-unique-password'


@pytest.fixture
def admin_account(database):
    from app.admin_accounts import create_admin_account

    with database.sessions.begin() as db:
        return create_admin_account(db, USERNAME, PASSWORD, '后台测试员')


@pytest.fixture
def admin_headers(client, admin_account):
    result = client.post(BASE + '/auth/login', json={'username': USERNAME, 'password': PASSWORD})
    assert result.status_code == 200, result.text
    return {'Authorization': 'Bearer ' + result.json()['accessToken']}


@pytest.fixture
def sample(database):
    with database.sessions.begin() as db:
        registered = User(email='alice@example.test', name='Alice_测试', email_verified=True)
        guest = User(email='internal-guest@example.test', name='访客同学', is_guest=True)
        db.add_all([registered, guest])
        db.flush()
        db.add_all([
            Course(user_id=registered.id, id='linear', name='线性代数', teacher='张老师'),
            Course(user_id=guest.id, id='linear', name='访客的代数', teacher='李老师'),
            Course(user_id=registered.id, id='math', name='微积分', archived=True),
        ])
        db.flush()
        db.add_all([
            Material(user_id=registered.id, id='handout', course_id='linear', name='讲义',
                     kind='txt', size_bytes=0, content=b'', media_type='text/plain'),
            Question(user_id=registered.id, id='matrix', course_id='linear', title='矩阵题',
                     options=['甲', '乙'], answer=0, explanation='', point='矩阵'),
            Question(user_id=registered.id, id='deleted', course_id='linear', title='已从题库移除',
                     options=['甲', '乙'], answer=0, explanation='', point='矩阵', deleted_at=utcnow()),
        ])
        return registered.id, guest.id


@pytest.mark.parametrize(('method', 'suffix', 'body'), [
    ('GET', '/auth/me', None),
    ('POST', '/auth/logout', None),
    ('GET', '/overview', None),
    ('GET', '/users', None),
    ('GET', '/courses', None),
    ('PATCH', '/courses/known-owner/linear', {'archived': True}),
    ('GET', '/audit', None),
])
def test_admin_endpoints_reject_learning_tokens(client, auth, method, suffix, body):
    for headers in ({}, auth, {'Authorization': 'Basic arbitrary'}):
        result = client.request(method, BASE + suffix, headers=headers, json=body)
        assert result.status_code == 401
        assert result.headers['WWW-Authenticate'] == 'Bearer'
        assert result.json()['error']['message']


def test_admin_bearer_is_independently_expiring_and_revocable(client, database, admin_account):
    from app.models import AdminSession

    started = datetime.now(timezone.utc)
    first = client.post(BASE + '/auth/login', json={'username': USERNAME.upper(), 'password': PASSWORD})
    assert first.status_code == 200
    payload = first.json()
    assert set(payload) == {'accessToken', 'expiresAt', 'admin'}
    assert payload['admin'] == {'id': admin_account.id, 'username': USERNAME, 'displayName': '后台测试员'}
    assert started < datetime.fromisoformat(payload['expiresAt']) <= datetime.now(timezone.utc) + timedelta(hours=24)
    first_headers = {'Authorization': 'Bearer ' + payload['accessToken']}
    assert client.get(BASE + '/auth/me', headers=first_headers).json() == payload['admin']
    assert client.get('/api/v1/auth/me', headers=first_headers).status_code == 401

    second = client.post(BASE + '/auth/login', json={'username': USERNAME, 'password': PASSWORD})
    second_token = second.json()['accessToken']
    second_headers = {'Authorization': 'Bearer ' + second_token}
    with database.sessions.begin() as db:
        session = db.get(AdminSession, token_digest(second_token))
        assert session is not None
        assert db.get(AdminSession, second_token) is None
        session.expires_at = utcnow() - timedelta(seconds=1)
    assert client.get(BASE + '/auth/me', headers=second_headers).status_code == 401
    logout = client.post(BASE + '/auth/logout', headers=first_headers)
    assert logout.status_code == 204 and logout.content == b''
    assert client.get(BASE + '/auth/me', headers=first_headers).status_code == 401


def test_login_uses_generic_error_and_rate_limit(client, admin_account):
    errors = []
    for username in (USERNAME, 'missing-operator'):
        result = client.post(BASE + '/auth/login', json={'username': username, 'password': 'invalid'})
        assert result.status_code == 401
        errors.append(result.json()['error'])
    assert errors[0] == errors[1]

    for _ in range(12):
        result = client.post(BASE + '/auth/login', json={'username': USERNAME, 'password': 'invalid'})
        if result.status_code == 429:
            break
        assert result.status_code == 401
    assert result.status_code == 429
    assert int(result.headers['Retry-After']) > 0


def test_overview_returns_zeroes_and_counts_visible_learning_records(client, admin_headers, sample, database):
    counts = {'users': 2, 'registeredUsers': 1, 'guestUsers': 1, 'courses': 3, 'activeCourses': 2,
              'archivedCourses': 1, 'materials': 1, 'questions': 1}
    assert client.get(BASE + '/overview', headers=admin_headers).json() == counts
    with database.sessions.begin() as db:
        for user in db.scalars(select(User)):
            db.delete(user)
    assert client.get(BASE + '/overview', headers=admin_headers).json() == dict.fromkeys(counts, 0)


def test_user_search_and_pagination_hide_guest_email(client, admin_headers, sample):
    response = client.get(BASE + '/users', params={'limit': 1, 'offset': 1}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()['total'] == 2
    assert len(response.json()['items']) == 1
    result = client.get(BASE + '/users', params={'kind': 'guest'}, headers=admin_headers).json()
    assert result['total'] == 1
    (guest,) = result['items']
    assert set(guest) == {'id', 'name', 'email', 'isGuest', 'emailVerified', 'createdAt'}
    assert guest['email'] == '' and guest['isGuest'] and guest['id'] == sample[1]
    assert client.get(BASE + '/users', params={'q': 'internal-guest'}, headers=admin_headers).json() == {'items': [], 'total': 0}
    registered = client.get(BASE + '/users', params={'q': 'ALICE@', 'kind': 'registered'}, headers=admin_headers).json()
    assert registered['items'][0]['emailVerified']
    assert registered['items'][0]['email'] == 'alice@example.test'
    assert client.get(BASE + '/users', params={'q': '%'}, headers=admin_headers).json()['total'] == 0


def test_course_search_and_pagination_use_name_teacher_and_owner(client, admin_headers, sample):
    for keyword, expected_name in [('微积分', '微积分'), ('张老师', '线性代数'), ('访客同学', '访客的代数')]:
        result = client.get(BASE + '/courses', params={'q': keyword}, headers=admin_headers).json()
        assert result['total'] == 1
        assert result['items'][0]['name'] == expected_name
    result = client.get(BASE + '/courses', params={'status': 'active', 'limit': 1}, headers=admin_headers).json()
    assert result['total'] == 2
    assert len(result['items']) == 1
    result = client.get(BASE + '/courses', params={'status': 'archived'}, headers=admin_headers).json()
    assert result['total'] == 1
    assert result['items'][0]['id'] == 'math'
    assert result['items'][0]['ownerId'] == sample[0]
    assert result['items'][0]['ownerName'] == 'Alice_测试'


def test_archive_restore_audits_once_per_state_change_and_scopes_by_owner(client, admin_headers, sample):
    address = BASE + f'/courses/{sample[0]}/linear'
    assert client.get(BASE + '/audit', headers=admin_headers).json() == {'items': [], 'total': 0}
    for archived in (True, True, False, False):
        result = client.patch(address, headers=admin_headers, json={'archived': archived})
        assert result.status_code == 200
        assert result.json()['archived'] is archived
        assert result.json()['ownerId'] == sample[0]
        other = client.get(BASE + '/courses', params={'q': '访客的代数'}, headers=admin_headers).json()['items'][0]
        assert other['archived'] is False

    history = client.get(BASE + '/audit', headers=admin_headers).json()
    assert history['total'] == 2
    assert [item['action'] for item in history['items']] == ['course.restore', 'course.archive']
    for record in history['items']:
        assert set(record) == {'id', 'adminName', 'action', 'ownerId', 'courseId', 'courseName', 'createdAt'}
        assert record['adminName'] == '后台测试员'
        assert record['ownerId'] == sample[0]
        assert record['courseId'] == 'linear' and record['courseName'] == '线性代数'
    assert client.get(BASE + '/audit', params={'limit': 1, 'offset': 1}, headers=admin_headers).json()['items'] == [
        history['items'][1],
    ]
    assert client.patch(BASE + '/courses/unknown/linear', headers=admin_headers, json={'archived': True}).status_code == 404


def test_course_update_rolls_back_if_audit_insert_fails(client, database, admin_headers, sample):
    def reject_audit(_connection, _cursor, statement, _parameters, _context, _executemany):
        if statement.startswith('INSERT INTO admin_audit_logs'):
            raise SQLAlchemyError('simulated audit failure')

    event.listen(database.engine, 'before_cursor_execute', reject_audit)
    try:
        result = client.patch(BASE + f'/courses/{sample[0]}/linear', headers=admin_headers, json={'archived': True})
        assert result.status_code == 503
        assert 'simulated audit failure' not in result.text
    finally:
        event.remove(database.engine, 'before_cursor_execute', reject_audit)
    with database.sessions() as db:
        assert db.get(Course, (sample[0], 'linear')).archived is False


def test_admin_request_validation_and_cors(client, admin_headers, sample):
    for query in ({'limit': 0}, {'limit': 101}, {'offset': -1}, {'kind': 'bad'}):
        response = client.get(BASE + '/users', params=query, headers=admin_headers)
        assert response.status_code == 422
        assert response.json()['error']['message']
    for body in ({}, {'archived': 'true'}, {'archived': True, 'name': '意外字段'}):
        result = client.patch(BASE + f'/courses/{sample[0]}/linear', headers=admin_headers, json=body)
        assert result.status_code == 422
    preflight = client.options(BASE + '/courses/a/b', headers={
        'Origin': 'http://localhost:5173',
        'Access-Control-Request-Method': 'PATCH',
        'Access-Control-Request-Headers': 'Authorization, Content-Type',
    })
    assert preflight.status_code == 200
    assert preflight.headers['access-control-allow-origin'] == 'http://localhost:5173'


def test_account_provisioning_rejects_default_or_duplicate_credentials(database, admin_account):
    from sqlalchemy.exc import IntegrityError
    from app.admin_accounts import create_admin_account
    from app.models import AdminAccount

    with pytest.raises(ValueError), database.sessions.begin() as db:
        create_admin_account(db, 'operator', 'short', '测试员')
    with pytest.raises(IntegrityError), database.sessions.begin() as db:
        create_admin_account(db, USERNAME.upper(), PASSWORD, '不同显示名')
    with database.sessions() as db:
        persisted = db.scalars(select(AdminAccount)).one()
        assert persisted.password_hash != PASSWORD
        assert persisted.display_name == admin_account.display_name
