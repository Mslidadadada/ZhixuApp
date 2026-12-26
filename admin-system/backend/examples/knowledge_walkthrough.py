"""调用运行中的后端创建独立体验账号、测试课程和星图，不输出令牌。"""
import argparse
import json

import httpx


def checked(response):
    """检查 HTTP 状态；成功返回解析结果，失败按服务端错误停止示例。"""
    response.raise_for_status()
    return response.json()


def main():
    """演示按顺序获取令牌、创建课程/节点/连线并读取可绘制的星图响应。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8000', help='后端地址，不带 /api/v1；默认 http://127.0.0.1:8000')
    args = parser.parse_args()
    with httpx.Client(base_url=args.base_url.rstrip('/') + '/api/v1/', timeout=30, trust_env=False) as client:
        account = checked(client.post('auth/demo'))
        client.headers['Authorization'] = 'Bearer ' + account['accessToken']
        course = checked(client.post('courses', json={'name':'星图接口测试课程'}))
        nodes = []
        for value in [{'label':'矩阵','description':'矩阵的基本概念','x':100,'y':150},
                      {'label':'特征值','description':'满足 Av = λv 的特征值','x':385,'y':105}]:
            nodes.append(checked(client.post(f'courses/{course["id"]}/knowledge/nodes', json=value)))
        checked(client.post(f'courses/{course["id"]}/knowledge/edges',
                            json={'source':nodes[0]['id'],'target':nodes[1]['id']}))
        graph = checked(client.get('knowledge', params={'courseId':course['id']}))
        print('课程名称：' + course['name'])
        print(json.dumps(graph, ensure_ascii=False, indent=2))
        print('此测试图谱保存在新建的独立体验空间，不属于已有真实账号。')
        checked_logout = client.post('auth/logout')
        checked_logout.raise_for_status()


if __name__ == '__main__':
    main()
