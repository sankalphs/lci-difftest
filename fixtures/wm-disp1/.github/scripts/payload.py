"""Print the shape of the event payload as DIFF markers: key names and JSON types, never tokens."""
import hashlib
import json
import os


def t(v):
    return {dict: 'object', list: 'array', str: 'string', int: 'number', float: 'number',
            bool: 'boolean', type(None): 'null'}[type(v)]


def show(v):
    if isinstance(v, str) and len(v) > 200:
        h = hashlib.sha256(v.encode('utf-8', 'surrogatepass')).hexdigest()[:12]
        return f'len{len(v)}-sha{h}'
    return json.dumps(v, ensure_ascii=True)


p = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8'))
print('DIFF::keys=' + ' '.join(f'{k}/{t(p[k])}' for k in sorted(p)))
ins = p.get('inputs')
if isinstance(ins, dict):
    print('DIFF::in_types=' + ' '.join(f'{k}/{t(v)}' for k, v in sorted(ins.items())))
    for k, v in sorted(ins.items()):
        print(f'DIFF::in.{k}={show(v)}')
else:
    print('DIFF::in_types=' + t(ins))
print('DIFF::ref=' + str(p.get('ref')))
print('DIFF::workflow=' + str(p.get('workflow')))
print('DIFF::repo_full=' + str((p.get('repository') or {}).get('full_name')))
print('DIFF::sender=' + t(p.get('sender')))
v = os.environ.get('S_ENV')
if v is not None:
    print('DIFF::s_env=' + show(v))
