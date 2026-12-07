"""Build issues-xh.json and the #58 comment from findings/xh.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xh.md', encoding='utf-8').read()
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
    {'key': 'xh3-env-whole-expr', 'fx': 'xh-min-envexpr',
     'title': 'A whole env: given as one expression (env: ${{ matrix.cfg }}) sets nothing at step and job level with no error; at workflow level lci refuses the file. GitHub sets the variables',
     'body': sec[3] + '\n\nSecond fixture: `xh-min-envexpr-wf` (workflow level).' + V},
    {'key': 'xh1-pathext', 'fx': 'xh-min-pathext',
     'title': 'Windows: a PATHEXT value in env: or GITHUB_ENV stops lci from finding the step shell (python, powershell, node); GitHub uses the runner PATHEXT',
     'body': sec[1] + V},
    {'key': 'xh2-defaults-env-per-step', 'fx': 'xh-min-dfltenv',
     'title': 'Job defaults.run with ${{ env.X }} is evaluated again for each step (step env:, GITHUB_ENV); GitHub evaluates it once from the job env',
     'body': sec[2] + V},
    {'key': 'xh4-composite-output-env', 'fx': 'xh-min-compout',
     'title': '(low) Composite outputs.*.value sees GITHUB_ENV writes made inside the composite; GitHub uses the env from when the composite started',
     'body': sec[4] + V},
]
json.dump(issues, open('issues-xh.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xh_c58.md', 'w', encoding='utf-8').write('Related: runner variables that lci does not set can be set by the user.\n\n' + sec[5] + V)
print(len(issues), sorted(sec))
