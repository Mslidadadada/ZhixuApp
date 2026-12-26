"""验证统一搜索的结果种类、归属与分页。"""


def test_workspace_search_matches_courses_materials_and_nodes(client, auth):
    course = client.post('/api/v1/courses', headers=auth, json={
        'name': 'TCP_验收课程', 'description': '介绍端到端确认机制',
    }).json()
    course_path = '/api/v1/courses/' + course['id']
    upload = client.post(course_path + '/materials', headers=auth, files={
        'file': ('TCP_原理.txt', '确认机制'.encode(), 'text/plain'),
    })
    assert upload.status_code == 201
    graph = client.put(course_path + '/knowledge', headers=auth, json={
        'title': '传输层', 'revision': 0,
        'nodes': [{'id': 'tcp-ack-test', 'label': 'TCP_确认', 'x': 100, 'y': 100}],
        'links': [],
    })
    assert graph.status_code == 200

    other = client.post('/api/v1/auth/demo').json()['accessToken']
    other_headers = {'Authorization': 'Bearer ' + other}
    client.post('/api/v1/courses', headers=other_headers, json={'name': 'TCP_其他账号课程'})
    client.post('/api/v1/courses', headers=auth, json={'name': 'TCPX下划线误匹配'})
    endpoint = '/api/v1/workspace/search'
    first = client.get(endpoint, headers=auth, params={'q': ' tcp_ ', 'limit': 2}).json()
    second = client.get(endpoint, headers=auth, params={'q': 'tcp_', 'limit': 2, 'offset': 2}).json()
    assert first['total'] == second['total'] == 3
    hits = first['items'] + second['items']
    assert [(hit['kind'], hit['id']) for hit in hits] == [
        ('course', course['id']), ('material', upload.json()['id']), ('node', 'tcp-ack-test'),
    ]
    assert all(hit['courseId'] == course['id'] and hit['courseName'] == course['name'] for hit in hits)
    assert client.get(endpoint, headers=auth, params={'q': '端到端'}).json()['total'] == 1
    assert client.get(endpoint, headers=auth, params={'q': '   '}).json()['items'] == []
