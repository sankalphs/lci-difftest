"""Print DIFF markers for the contexts in CTX_<NAME> env vars (JSON).
For each context: sorted keys, the JSON type of each key, and the values of
keys that must be equal on GitHub and lci."""
import json, os

VALUES = {
    'GITHUB': {'event_name', 'job', 'workflow', 'run_attempt', 'action_repository', 'action_ref',
               'action_path', 'action_status', 'repository', 'repository_owner', 'ref', 'ref_name',
               'ref_type', 'ref_protected', 'base_ref', 'head_ref', 'server_url', 'api_url',
               'graphql_url', 'retention_days', 'secret_source', 'sha', 'workflow_sha', 'workflow_ref',
               'artifact_cache_size_limit', 'repositoryUrl', 'repository_visibility', 'action',
               'repository_id', 'repository_owner_id', 'event_path_set'},
    'RUNNER': {'os', 'arch', 'environment', 'debug'},
    'JOB': None, 'STRATEGY': None, 'STEPS': None, 'ENV': None, 'VARS': None, 'INPUTS': None,
    'SECRETS': set(), 'EVENT': {'ref', 'base_ref', 'deleted', 'forced', 'after'},
    'HEAD_COMMIT': {'id', 'message', 'tree_id', 'distinct'},
    'REPO': {'name', 'full_name', 'private', 'default_branch', 'master_branch', 'visibility', 'fork',
             'archived', 'html_url', 'url', 'clone_url', 'git_url', 'ssh_url', 'id', 'node_id',
             'is_template', 'has_issues', 'topics', 'disabled', 'language'},
}
SKIP_VALUE = {'check_run_id'}


def typ(v):
    return {dict: 'object', list: 'array', str: 'string', bool: 'bool', type(None): 'null',
            int: 'number', float: 'number'}[type(v)]


def one(v):
    return json.dumps(v, sort_keys=True, separators=(',', ':'))


for name in sorted(k[4:] for k in os.environ if k.startswith('CTX_')):
    raw = os.environ['CTX_' + name]
    try:
        d = json.loads(raw)
    except Exception as e:
        print(f'DIFF::{name}.parse=error')
        continue
    if not isinstance(d, dict):
        print(f'DIFF::{name}.type={typ(d)}')
        continue
    print(f'DIFF::{name}.keys=' + ','.join(sorted(d)))
    want = VALUES.get(name, set())
    for k in sorted(d):
        print(f'DIFF::{name}.{k}.type={typ(d[k])}')
        if (want is None or k in want) and k not in SKIP_VALUE:
            print(f'DIFF::{name}.{k}={one(d[k])}')
