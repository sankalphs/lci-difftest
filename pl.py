"""Print the push payload fields as DIFF markers (one line each, ASCII-escaped JSON)."""
import hashlib, json, os

ev = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8'))


def j(v):
    return json.dumps(v, ensure_ascii=True, sort_keys=True, separators=(',', ':'))


def p(k, v):
    print(f'DIFF::{k}={v}', flush=True)


M = 'MISSING'
for k in ('ref', 'before', 'after', 'created', 'deleted', 'forced', 'base_ref', 'compare'):
    p('ev.' + k, j(ev.get(k, M)))
# sender is a token-only field (ADR 0085, ruled out in findings/e.md)
p('ev.keys', j(sorted(k for k in ev if k != 'sender')))
pu = ev.get('pusher') or {}
p('pusher.keys', j(sorted(pu)))
r = ev.get('repository') or {}
for k in ('name', 'full_name', 'default_branch', 'master_branch', 'html_url', 'url', 'clone_url'):
    p('repo.' + k, j(r.get(k, M)))
p('repo.owner.login', j((r.get('owner') or {}).get('login', M)))


def commit(prefix, c):
    if not isinstance(c, dict):
        p(prefix, j(c))
        return
    p(prefix + '.keys', j(sorted(c)))
    for k in ('id', 'tree_id', 'distinct', 'timestamp', 'url', 'added', 'removed', 'modified'):
        p(prefix + '.' + k, j(c.get(k, M)))
    for who in ('author', 'committer'):
        w = c.get(who) or {}
        # username: "" vs missing is ruled out in findings/e.md
        p(f'{prefix}.{who}', j({k: v for k, v in w.items() if k != 'username'}))
    m = c.get('message')
    p(prefix + '.msg', j(m))
    p(prefix + '.msg_sha', hashlib.sha256((m or '').encode('utf-8')).hexdigest()[:16])


commit('head', ev.get('head_commit'))
cs = ev.get('commits')
p('commits.n', len(cs) if isinstance(cs, list) else j(cs))
for i, c in enumerate(cs or []):
    commit(f'c{i}', c)

for k in ('E_HEAD_MSG', 'E_IDS', 'E_DISTINCT', 'E_AUTHORS', 'E_ADDED', 'E_TS', 'E_WIP', 'E_FIRST_MSG'):
    p('expr.' + k, j(os.environ.get(k, M)))
