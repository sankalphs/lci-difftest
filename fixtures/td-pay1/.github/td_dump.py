"""Print push payload fields as DIFF:: markers (types, shapes, own commit data only)."""
import datetime, json, os, re

ev_path = os.environ['GITHUB_EVENT_PATH']
raw = open(ev_path, 'rb').read()
ev = json.loads(raw.decode('utf-8'))


def out(k, v):
    print(f'DIFF::{k}={v}', flush=True)


def jt(v):
    if v is None:
        return 'null'
    return {bool: 'bool', int: 'number', float: 'number', str: 'string', list: 'array', dict: 'object'}[type(v)]


def shape(s):
    s = re.sub(r'[0-9a-f]{40}', 'H40', s)
    s = re.sub(r'[0-9a-f]{12}', 'H12', s)
    return s


def tshape(s):
    return re.sub(r'[0-9]', '9', s) if isinstance(s, str) else jt(s)


def epoch(s):
    try:
        return int(datetime.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp())
    except Exception as e:
        return 'bad:' + type(e).__name__


# raw file shape
out('raw_bom', raw.startswith(b'\xef\xbb\xbf'))
lines = raw.split(b'\n')
out('raw_line2_indent', len(lines[1]) - len(lines[1].lstrip(b' ')) if len(lines) > 1 else -1)
out('raw_crlf', b'\r\n' in raw)
out('raw_ends_nl', raw.endswith(b'\n'))
for name, pat in (('esc_lt', b'\\u003c'), ('esc_gt', b'\\u003e'), ('esc_amp', b'\\u0026'), ('esc_2028', b'\\u2028'),
                  ('esc_fffd', b'\\ufffd'), ('raw_lt', b'<b>'), ('raw_amp', b'&amp;'), ('raw_2028', ' '.encode()),
                  ('raw_fffd', '�'.encode()), ('esc_7f', b'\\u007f'), ('raw_7f', b'\x7f')):
    out('raw_' + name, raw.count(pat))

# top level
core = sorted(k for k in ev if k not in ('sender', 'repository', 'pusher'))
out('keys_core', ','.join(core))
out('has_sender', 'sender' in ev)
out('pusher_keys', ','.join(sorted(ev.get('pusher') or {})))
for k in ('before', 'after', 'ref', 'base_ref', 'created', 'deleted', 'forced'):
    v = ev.get(k, '<missing>')
    out('t_' + k, jt(v) if k in ev else 'missing')
    out('v_' + k, v[:12] if isinstance(v, str) and re.fullmatch(r'[0-9a-f]{40}', v) else json.dumps(v))
out('compare_shape', shape(ev.get('compare') or ''))


def commit(prefix, c):
    out(prefix + '_keys', ','.join(sorted(c)))
    out(prefix + '_id', (c.get('id') or '')[:12])
    out(prefix + '_tree', (c.get('tree_id') or '')[:12])
    out(prefix + '_msg', json.dumps(c.get('message'), ensure_ascii=True))
    out(prefix + '_distinct', json.dumps(c.get('distinct')))
    out(prefix + '_ts_shape', tshape(c.get('timestamp')))
    out(prefix + '_ts_raw', c.get('timestamp'))
    out(prefix + '_ts_epoch', epoch(c.get('timestamp') or ''))
    out(prefix + '_url_shape', shape(c.get('url') or '<none>'))
    for who in ('author', 'committer'):
        p = c.get(who) or {}
        out(f'{prefix}_{who}_keys', ','.join(sorted(p)))
        out(f'{prefix}_{who}_name', json.dumps(p.get('name'), ensure_ascii=True))
        out(f'{prefix}_{who}_email', p.get('email'))
    for k in ('added', 'removed', 'modified'):
        if k in c:
            out(f'{prefix}_{k}', json.dumps(c[k]))


commits = ev.get('commits') or []
out('commits_t', jt(ev.get('commits')))
out('commits_n', len(commits))
out('commits_order', ','.join(((c.get('message') or '').strip() or "''")[:2] for c in commits))
for i, c in enumerate(commits):
    commit(f'c{i}', c)
commit('hc', ev.get('head_commit') or {})

repo = ev.get('repository') or {}
for k in ('id', 'name', 'full_name', 'default_branch', 'private', 'html_url', 'owner', 'node_id', 'fork'):
    out('repo_t_' + k, jt(repo[k]) if k in repo else 'missing')
out('repo_full_name', repo.get('full_name'))
out('repo_default_branch', repo.get('default_branch'))

# github.event expression = file
try:
    e = json.loads(os.environ['E_EVENT'])
    out('expr_event_eq', e == ev)
    out('expr_event_diffkeys', ','.join(sorted(k for k in set(e) | set(ev) if e.get(k) != ev.get(k))) or '-')
except Exception as x:
    out('expr_event_eq', 'error ' + type(x).__name__)
out('expr_hc_msg_eq', json.loads(os.environ['E_HC_MSG']) == (ev.get('head_commit') or {}).get('message'))

# run identity
for k in ('RUN_NUMBER', 'RUN_ID', 'RUN_ATTEMPT', 'RETENTION_DAYS', 'ACTOR_ID', 'REPOSITORY_ID', 'REPOSITORY_OWNER_ID',
          'JOB_WORKFLOW_SHA', 'REPOSITORYURL', 'EVENT_NAME', 'WORKFLOW', 'WORKFLOW_REF', 'SERVER_URL', 'API_URL',
          'GRAPHQL_URL', 'WORKFLOW_SHA', 'TRIGGERING_ACTOR', 'ACTOR'):
    v = json.loads(os.environ['G_' + k])
    out('g_t_' + k.lower(), jt(v))
    if k in ('RUN_ATTEMPT', 'EVENT_NAME', 'WORKFLOW', 'WORKFLOW_REF', 'SERVER_URL', 'API_URL', 'GRAPHQL_URL',
             'REPOSITORYURL'):
        out('g_v_' + k.lower(), v)
    if isinstance(v, str) and k in ('RUN_NUMBER', 'RUN_ID', 'ACTOR_ID', 'REPOSITORY_ID', 'REPOSITORY_OWNER_ID'):
        out('g_digits_' + k.lower(), v.isdigit())
out('g_workflow_sha_is_sha', json.loads(os.environ['G_WORKFLOW_SHA']) == os.environ['GITHUB_SHA'])
for k in ('GITHUB_RUN_NUMBER', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_ACTOR_ID', 'GITHUB_REPOSITORY_ID',
          'GITHUB_REPOSITORY_OWNER_ID', 'GITHUB_RETENTION_DAYS'):
    v = os.environ.get(k)
    out('env_' + k.lower(), 'unset' if v is None else ('digits' if v.isdigit() else 'other:' + json.dumps(v)))
for k in ('GITHUB_EVENT_NAME', 'GITHUB_WORKFLOW', 'GITHUB_WORKFLOW_REF', 'GITHUB_SERVER_URL', 'GITHUB_API_URL',
          'GITHUB_GRAPHQL_URL', 'GITHUB_REF', 'GITHUB_REF_NAME', 'GITHUB_REF_TYPE', 'GITHUB_REF_PROTECTED'):
    out('env_' + k.lower(), os.environ.get(k, 'unset'))
out('env_workflow_sha_is_sha', os.environ.get('GITHUB_WORKFLOW_SHA') == os.environ['GITHUB_SHA'])
out('env_event_path_name', os.path.basename(ev_path))
