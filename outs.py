import json, os, re
steps = json.loads(os.environ['STEPS'])
ws = os.environ.get('GITHUB_WORKSPACE', '').replace('\\', '/')
home = (os.environ.get('USERPROFILE') if os.name == 'nt' else os.environ.get('HOME', '')).replace('\\', '/')
def norm_path(v):
    v = v.replace('\\', '/')
    if ws and v.lower().startswith(ws.lower()):
        return 'WS' + v[len(ws):]
    if home and v.lower().startswith(home.lower()):
        return 'HOME' + v[len(home):]
    return 'abs:' + os.path.basename(v)
for sid in sorted(steps):
    s = steps[sid]
    parts = [s.get('outcome', '?')]
    for k, v in sorted((s.get('outputs') or {}).items()):
        if k == 'artifact-id':
            v = 'digits' if v.isdigit() else repr(v)
        elif k == 'artifact-url':
            v = 'gh' if re.match(r'^https://github\.com/[^/]+/[^/]+/actions/runs/\d+/artifacts/\d+$', v) else 'other'
        elif k == 'artifact-digest':
            v = 'hex64' if re.match(r'^[0-9a-f]{64}$', v) else repr(v)
        elif k == 'download-path':
            v = norm_path(v)
        parts.append(f'{k}={v}')
    print(f'DIFF::s.{sid}=' + '|'.join(parts))
