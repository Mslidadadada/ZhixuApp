"""从当前代码生成接口参考、OpenAPI JSON、函数用途索引和数据库表结构。"""
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alembic.config import Config
from alembic.script import ScriptDirectory
from app.main import create_app
from app.models import Base
from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects.mysql import dialect as mysql_dialect


def cell(value):
    """转义 Markdown 表格中的分隔符与换行，不改变参数实际含义。"""
    return str(value).replace('|', '\\|').replace('\n', '<br>')


def render_type(value):
    """将 OpenAPI 字段类型压缩为人可读的类型说明。"""
    if '$ref' in value:
        return value['$ref'].split('/')[-1]
    if 'anyOf' in value:
        return ' / '.join(render_type(item) for item in value['anyOf'])
    if 'enum' in value:
        return '枚举 ' + json.dumps(value['enum'], ensure_ascii=False)
    if value.get('type') == 'array':
        return '数组<' + render_type(value.get('items', {})) + '>'
    return value.get('type', '见 Schema')


def function_docs():
    """收集 app 和诊断脚本中所有函数的签名、源码行与用途，避免遗漏。"""
    lines = ['# 函数用途索引', '', '由当前源码生成；参数 description 请同时查看接口参考和 /docs。', '']
    total = 0
    for folder in ['app', 'scripts']:
        for path in sorted((ROOT/folder).glob('*.py')):
            source = path.read_text(encoding='utf-8')
            tree = ast.parse(source)
            functions = []

            def visit(node, prefix=''):
                """递归保留类方法与嵌套函数的限定名称。"""
                for child in ast.iter_child_nodes(node):
                    if isinstance(child, ast.ClassDef):
                        visit(child, prefix + child.name + '.')
                    elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        signature = prefix + child.name + '(' + ast.unparse(child.args) + ')'
                        functions.append((child.lineno, signature, ast.get_docstring(child) or '详见源码。'))
                        visit(child, prefix + child.name + '.')
                    else:
                        visit(child, prefix)

            visit(tree)
            if not functions:
                continue
            lines.extend(['## ' + path.relative_to(ROOT).as_posix(), '', '| 函数及参数 | 用途 | 源码行 |', '| --- | --- | --- |'])
            for number, signature, description in functions:
                lines.append(f'| `{cell(signature)}` | {cell(description)} | {number} |')
                total += 1
            lines.append('')
    lines.extend([f'共 {total} 个函数/方法（含内部辅助函数及文档生成脚本）。', ''])
    return '\n'.join(lines)


def export():
    """不连接数据库，依据路由、模型及函数注释导出独立文档。"""
    docs = ROOT/'docs'
    docs.mkdir(exist_ok=True)
    schema = create_app().openapi()
    (docs/'openapi.json').write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding='utf-8')
    definitions = schema['components']['schemas']
    operations = [(route, method, operation) for route, item in schema['paths'].items()
        for method, operation in item.items() if method in {'get','post','put','patch','delete'}]
    lines = ['# 独立接口参考', '', f'共 {len(operations)} 个 API 操作；由当前代码自动生成。', '',
        '- 本地地址：`http://127.0.0.1:8001`，接口前缀 `/api/v1`。',
        '- 调试入口：`http://127.0.0.1:8001/docs`；打开 Authorize 输入 accessToken 本身。',
        '- 管理路由使用 OpenAPI 的 AdminBearer，登录后提交专用管理令牌。',
        '- 普通请求头：`Authorization: Bearer <accessToken>`。注册、登录、体验入口和健康检查无需登录。',
        '- 除文件上传使用 multipart/form-data，其余写入使用 JSON。204 无正文。',
        '- 正式账号默认空数据；数据需要先通过创建接口保存，不能直接套用示例资源 ID。',
        '- PATCH：只发送要修改的字段，不能传 null 或空对象。',
        '- 列表返回 items/total/limit/offset，前端应取 result.items，而不是整个响应当数组。',
        '- 时间：返回 UTC ISO 8601；报告按天统计使用 Asia/Shanghai。', '',
        '## 接口目录', '', '| 方法 | 路径 | 用途 |', '| --- | --- | --- |']
    for route, method, operation in operations:
        lines.append(f'| {method.upper()} | `{route}` | {operation["summary"]} |')
    for route, method, operation in operations:
        lines.extend(['', f'## {method.upper()} {route}', '', operation['description'], '',
                      '权限：' + ('需要 Bearer 登录令牌。' if operation.get('security') else '公开入口，无需令牌。'), ''])
        parameters = operation.get('parameters', [])
        if parameters:
            lines.extend(['| 参数 | 位置 | 类型 | 必填 | 默认值 | 说明 |', '| --- | --- | --- | --- | --- | --- |'])
            for param in parameters:
                value = param['schema']
                lines.append('| ' + ' | '.join(map(cell,[param['name'],param['in'],render_type(value),
                    '是' if param.get('required') else '否', json.dumps(value.get('default'),ensure_ascii=False) if 'default' in value else '—',param['description']])) + ' |')
        body = operation.get('requestBody')
        if body:
            for mime, content in body['content'].items():
                value = content['schema']
                lines.extend(['', '请求体：`' + mime + '`，结构为 `' + render_type(value) + '`，字段见下文数据结构。'])
        lines.extend(['', '| 状态码 | 说明 | 返回结构 |', '| --- | --- | --- |'])
        for status, response in operation['responses'].items():
            kinds = [f'{mime}: {render_type(content.get("schema",{}))}' for mime,content in response.get('content',{}).items()]
            lines.append('| ' + ' | '.join(map(cell,[status,response['description'],'；'.join(kinds) or '无响应体'])) + ' |')
    lines.extend(['', '# 数据结构与参数 description', ''])
    for name, value in definitions.items():
        if not value.get('properties'):
            continue
        lines.extend(['## ' + name, '', '| 字段 | 类型 | 必填 | 默认值 / 示例 | description |', '| --- | --- | --- | --- | --- |'])
        for field, detail in value['properties'].items():
            example = detail.get('examples', [])
            sample = json.dumps(example[0], ensure_ascii=False) if example else json.dumps(detail['default'],ensure_ascii=False) if 'default' in detail else '—'
            lines.append('| ' + ' | '.join(map(cell,[field,render_type(detail),'是' if field in value.get('required',[]) else '否',sample,detail.get('description','见约束')])) + ' |')
        lines.append('')
    (docs/'API_REFERENCE.md').write_text('\n'.join(lines), encoding='utf-8')
    (docs/'FUNCTION_REFERENCE.md').write_text(function_docs(), encoding='utf-8')
    tables = ['# SQLAlchemy 数据表', '', '由 Base.metadata 生成。业务字段独立建模，MySQL 使用 InnoDB / utf8mb4。', '']
    for table in Base.metadata.sorted_tables:
        tables.extend(['## ' + table.name, '', '| 字段 | ORM 类型 | 可空 | 主键 |', '| --- | --- | --- | --- |'])
        for column in table.columns:
            tables.append(f'| {column.name} | {cell(column.type)} | {column.nullable} | {column.primary_key} |')
        tables.append('')
    (docs/'DATABASE_SCHEMA.md').write_text('\n'.join(tables), encoding='utf-8')
    migrations = ScriptDirectory.from_config(Config(str(ROOT / 'alembic.ini')))
    head = migrations.get_current_head()
    ddl = [f'-- 当前 ORM 结构（{head}），仅供审查；实际建表/升级请使用 Alembic，不要重复执行。']
    dialect = mysql_dialect()
    for table in Base.metadata.sorted_tables:
        ddl.append(str(CreateTable(table).compile(dialect=dialect)) + ';')
        ddl.extend(str(CreateIndex(index).compile(dialect=dialect)) + ';' for index in sorted(table.indexes, key=lambda index:index.name))
    (ROOT/'sql/schema-review.sql').write_text('\n\n'.join(ddl), encoding='utf-8')
    print(f'已生成 {len(operations)} 个操作的接口参考、OpenAPI、函数索引和 {len(Base.metadata.tables)} 张表的结构。')


if __name__ == '__main__':
    export()
