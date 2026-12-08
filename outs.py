"""Print DIFF::s.<id>=outcome|aid|url|dig|dp for every step with an id, from toJSON(steps) in STEPS."""
import json
import os
import re

steps = json.loads(os.environ['STEPS'])
ws = os.path.normcase(os.path.normpath(os.environ['GITHUB_WORKSPACE']))
home = os.path.normcase(os.path.normpath(os.path.expanduser('~')))
pre = os.environ.get('PFX', '')


def norm(p):
    if not p:
        return ''
    n = os.path.normcase(os.path.normpath(p))
    for tag, base in (('WS', ws), ('HOME', home)):
        if n == base or n.startswith(base):
            return tag + n[len(base):].replace('\\', '/')
    return 'ABS'


for sid, s in sorted(steps.items()):
    o = s.get('outputs', {})
    aid = o.get('artifact-id', '')
    url = o.get('artifact-url', '')
    dig = o.get('artifact-digest', '')
    v = [s.get('outcome', ''),
         'aid=' + ('n' if re.fullmatch(r'\d+', aid) else aid),
         'url=' + ('gh' if re.fullmatch(r'https://github\.com/[^/]+/[^/]+/actions/runs/\d+/artifacts/\d+', url) else ('set' if url else '')),
         'dig=' + ('hex' if re.fullmatch(r'[0-9a-f]{64}', dig) else dig),
         'dp=' + norm(o.get('download-path', ''))]
    print(f"DIFF::s.{pre}{sid}=" + '|'.join(v))
