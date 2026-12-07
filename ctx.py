"""Print DIFF:: markers that describe the shape of contexts and default env vars.

Env input: J_<name> = toJSON(<context>), X_<name> = an expression value (printed as is).
Argument: a label prefix.
"""
import json, os, re, sys

P = sys.argv[1] if len(sys.argv) > 1 else 'c'
SHA = re.compile(r'^[0-9a-f]{40}$')

VALUE_KEYS = {
    'github': {'event_name', 'ref', 'ref_name', 'ref_type', 'ref_protected', 'base_ref', 'head_ref',
               'repository', 'repository_owner', 'job', 'workflow', 'action', 'action_ref',
               'action_repository', 'action_path', 'server_url', 'api_url', 'graphql_url', 'run_attempt',
               'actor', 'triggering_actor', 'secret_source', 'retention_days', 'event_path_exists'},
    'runner': {'os', 'arch', 'environment', 'debug'},
    'job': {'status'},
    'strategy': {'fail-fast', 'job-index', 'job-total', 'max-parallel'},
}
ENV_VALUES = {'CI', 'GITHUB_ACTIONS', 'GITHUB_EVENT_NAME', 'GITHUB_REF', 'GITHUB_REF_NAME', 'GITHUB_REF_TYPE',
              'GITHUB_REF_PROTECTED', 'GITHUB_BASE_REF', 'GITHUB_HEAD_REF', 'GITHUB_REPOSITORY',
              'GITHUB_REPOSITORY_OWNER', 'GITHUB_JOB', 'GITHUB_WORKFLOW', 'GITHUB_ACTION', 'GITHUB_RUN_ATTEMPT',
              'GITHUB_SERVER_URL', 'GITHUB_API_URL', 'GITHUB_GRAPHQL_URL', 'RUNNER_OS', 'RUNNER_ARCH',
              'RUNNER_ENVIRONMENT', 'GITHUB_ACTOR', 'GITHUB_TRIGGERING_ACTOR', 'GITHUB_RETENTION_DAYS',
              'GITHUB_ACTION_REPOSITORY', 'GITHUB_ACTION_REF', 'RUNNER_DEBUG', 'GITHUB_ACTION_PATH'}


def shape(v):
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return 'bool:' + str(v).lower()
    if isinstance(v, (int, float)):
        return 'num'
    if isinstance(v, list):
        return 'arr[%d]' % len(v) if len(v) < 3 else 'arr[3+]'
    if isinstance(v, dict):
        return 'obj{' + ','.join(sorted(v)) + '}'
    if v == '':
        return 'empty'
    if SHA.match(v):
        return 'sha40'
    if v.isdigit():
        return 'digits'
    if re.match(r'^[A-Za-z]:\\', v):
        return 'winpath' + ('+fwd' if '/' in v else '')
    if re.match(r'^[A-Za-z]:/', v):
        return 'winpath-fwd'
    if v.startswith('/'):
        return 'posix'
    if re.match(r'^\d{4}-\d\d-\d\dT', v):
        return 'time' + ('Z' if v.endswith('Z') else '+off')
    if v.startswith('https://'):
        return 'url'
    return 'str'


def out(k, v):
    v = str(v).replace('\r', '\\r').replace('\n', '\\n')
    print(f'DIFF::{P}.{k}={v}', flush=True)


ctx = {}
for name, raw in sorted(os.environ.items()):
    if name.startswith('J_'):
        try:
            ctx[name[2:].lower()] = json.loads(raw)
        except ValueError as e:
            out('badjson.' + name, str(e)[:60])

for cname, val in sorted(ctx.items()):
    out(cname + '._shape', shape(val) if not isinstance(val, dict) else 'obj')
    if isinstance(val, dict):
        vk = VALUE_KEYS.get(cname, set())
        for k in sorted(val):
            v = val[k]
            if cname == 'event' and k in ('repository', 'sender', 'organization', 'enterprise'):
                continue
            if k in vk:
                out(f'{cname}.{k}', json.dumps(v))
            else:
                out(f'{cname}.{k}', shape(v))
            if isinstance(v, dict) and cname in ('event', 'needs', 'steps', 'inputs'):
                for k2 in sorted(v):
                    if isinstance(v[k2], (dict, list)) or cname in ('needs', 'steps', 'inputs'):
                        if cname in ('needs', 'steps') and k2 in ('result', 'outcome', 'conclusion'):
                            out(f'{cname}.{k}.{k2}', json.dumps(v[k2]))
                        else:
                            out(f'{cname}.{k}.{k2}', shape(v[k2]))
                    else:
                        out(f'{cname}.{k}.{k2}', shape(v[k2]))

for name, raw in sorted(os.environ.items()):
    if name.startswith('X_'):
        out('x.' + name[2:].lower(), raw)

env = os.environ
for name in sorted(env):
    if re.match(r'^(GITHUB_|RUNNER_|ACTIONS_|CI$|ImageOS$|ImageVersion$|AGENT_)', name):
        out('env.' + name, env[name] if name in ENV_VALUES else shape(env[name]))

g = ctx.get('github')
if isinstance(g, dict):
    def eq(label, a, b):
        out('eq.' + label, str(a == b).lower())
    norm = lambda p: os.path.normcase(os.path.normpath(p)) if p else p
    eq('workspace', g.get('workspace'), env.get('GITHUB_WORKSPACE'))
    eq('cwd_workspace', norm(os.getcwd()), norm(env.get('GITHUB_WORKSPACE')))
    eq('event_path', g.get('event_path'), env.get('GITHUB_EVENT_PATH'))
    eq('env', g.get('env'), env.get('GITHUB_ENV'))
    eq('path', g.get('path'), env.get('GITHUB_PATH'))
    eq('sha', g.get('sha'), env.get('GITHUB_SHA'))
    eq('workflow_sha', g.get('workflow_sha'), env.get('GITHUB_WORKFLOW_SHA'))
    eq('workflow_ref', g.get('workflow_ref'), env.get('GITHUB_WORKFLOW_REF'))
    for k in ('run_id', 'run_number', 'run_attempt', 'actor_id', 'repository_id', 'repository_owner_id',
              'triggering_actor', 'actor', 'job', 'action', 'ref', 'ref_name', 'ref_type', 'base_ref', 'head_ref',
              'event_name', 'retention_days', 'server_url', 'api_url', 'graphql_url', 'repository',
              'repository_owner', 'workflow', 'action_path', 'action_repository', 'action_ref'):
        gv = g.get(k)
        ev = env.get('GITHUB_' + k.upper())
        out('eqenv.' + k, 'ctxmissing' if k not in g else ('envunset' if ev is None else str(str(gv) == ev or (gv is None and ev == '')).lower()))
    out('eqenv.ref_protected', str(str(g.get('ref_protected')).lower() == env.get('GITHUB_REF_PROTECTED')).lower())
    wr = g.get('workflow_ref') or ''
    out('workflow_ref_tail', re.sub(r'^[^/]+/[^/]+/', '', wr))
    out('workflow_ref_prefix_repo', str(wr.startswith((g.get('repository') or '?') + '/')).lower())
    ep = g.get('event_path')
    if ep and os.path.exists(ep):
        f = json.load(open(ep, encoding='utf-8'))
        ev = ctx.get('event')
        if isinstance(ev, dict):
            out('event_file_eq_ctx', str(f == ev).lower())
            out('event_file_only', ','.join(sorted(set(f) - set(ev))) or '-')
            out('event_ctx_only', ','.join(sorted(set(ev) - set(f))) or '-')
    else:
        out('event_file', 'missing')
    r = ctx.get('runner') or {}
    if isinstance(r, dict):
        eq('runner_temp', r.get('temp'), env.get('RUNNER_TEMP'))
        eq('runner_tool_cache', r.get('tool_cache'), env.get('RUNNER_TOOL_CACHE'))
        eq('runner_name', r.get('name'), env.get('RUNNER_NAME'))
        eq('runner_workspace', r.get('workspace'), env.get('RUNNER_WORKSPACE'))
        eq('runner_os', r.get('os'), env.get('RUNNER_OS'))
        eq('runner_arch', r.get('arch'), env.get('RUNNER_ARCH'))
        eq('runner_environment', r.get('environment'), env.get('RUNNER_ENVIRONMENT'))
        ws, rws = g.get('workspace') or '', r.get('workspace') or ''
        out('runner_ws_is_parent', str(bool(rws) and norm(os.path.dirname(ws)) == norm(rws)).lower())
        t = r.get('temp')
        if t:
            out('temp_exists', str(os.path.isdir(t)).lower())
            for k in ('GITHUB_ENV', 'GITHUB_PATH', 'GITHUB_OUTPUT', 'GITHUB_STATE', 'GITHUB_STEP_SUMMARY'):
                p = env.get(k)
                out('under_temp.' + k, str(bool(p) and norm(p).startswith(norm(t))).lower())
                out('exists.' + k, str(bool(p) and os.path.isfile(p)).lower())
