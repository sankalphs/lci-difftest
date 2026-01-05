import json, os
e = json.load(open(os.environ['GITHUB_EVENT_PATH']))
def p(k, v): print('DIFF::%s=%s' % (k, json.dumps(v, sort_keys=True)))
for k in ('ref', 'base_ref', 'created', 'deleted', 'forced', 'before', 'after', 'compare'):
    p(k, e.get(k))
p('commits', [c['message'].split('\n')[0] + ('' if c['distinct'] else '*') for c in e['commits']])
p('commitkeys', sorted({k for c in e['commits'] for k in c}))
p('times', [c['timestamp'] for c in e['commits']])
h = e['head_commit']
p('head', {k: h[k] for k in ('id', 'message', 'timestamp', 'distinct', 'tree_id', 'url')})
p('people', {k: {a: h[k].get(a) for a in ('name', 'email')} for k in ('author', 'committer')})
p('repo', {k: e['repository'].get(k) for k in ('full_name', 'name', 'default_branch')})
for k in ('REF', 'REF_NAME', 'REF_TYPE', 'HEAD_REF', 'BASE_REF', 'SHA', 'EVENT_NAME', 'REPOSITORY', 'REPOSITORY_OWNER', 'WORKFLOW_REF', 'WORKFLOW_SHA', 'SERVER_URL', 'API_URL', 'JOB'):
    p('env_' + k, os.environ.get('GITHUB_' + k))
p('ci', [os.environ.get(k) for k in ('CI', 'GITHUB_ACTIONS', 'RUNNER_OS')])
p('repokeys', sorted(e['repository']))
p('topkeys', sorted(e))
