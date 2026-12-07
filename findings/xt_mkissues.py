"""Build issues-xt.json and the #152 comment from findings/xt.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xt.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL).\n'

issues = [
    {'key': 'xt1-node-pm-subdir', 'fx': 'xt-min-node-pm-subdir',
     'title': 'setup-node cache: yarn/pnpm runs the package-manager probe in the workspace root, not in the cache-dependency-path directory: a sub-project fails setup-node (false red)',
     'body': sec[1] + V},
]
json.dump(issues, open('issues-xt.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xt_c152.md', 'w', encoding='utf-8').write(
    'Same family for `cache: pip`: no probe runs, so a failing `pip cache dir` passes. Fixture `xt-min-py-pipcache-off`.\n\n' + sec[2] + V)
print(len(issues), sorted(sec))
