"""Path filter: which areas have files, as outputs in the shapes that real actions use."""
import json, os, pathlib, re
areas = {'backend': '**/*.go', 'frontend': '**/*.js', 'docs': '**/*.rst'}
hit = {k: sorted(p.as_posix() for p in pathlib.Path('.').glob(g) if '.git/' not in p.as_posix()) for k, g in areas.items()}
with open(os.environ['GITHUB_OUTPUT'], 'a') as o:
    for k, v in hit.items():
        o.write(f'{k}={str(bool(v)).lower()}\n{k}_count={len(v)}\n{k}_files={json.dumps(v)}\n')
    o.write('changes=%s\n' % json.dumps([k for k, v in hit.items() if v]))
    o.write('none=[]\nversion=1.10.0\nprev=1.9.0\n')
    o.write('meta<<JSON\n%s\nJSON\n' % json.dumps({'targets': [{'os': 'linux', 'arch': a, 'flags': ['-v'] if a == 'amd64' else []} for a in ('amd64', 'arm64')], 'build': {'number': 7, 'pre': False, 'tag': None}}, indent=2))
