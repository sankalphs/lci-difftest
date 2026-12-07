"""Build issues-zx.json from findings/zx.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zx.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'Finding (\d+)', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9.\n'

issues = [
    {'key': 'zx1-devtty-sigttin', 'fx': 'zx-min-devtty',
     'title': 'Linux: a step that reads /dev/tty (e.g. a sudo password prompt from an action) stops with SIGTTIN and the run hangs until the timeout; on GitHub /dev/tty fails at once (No such device or address)',
     'body': sec[1] + V},
    {'key': 'zx2-global-gitconfig', 'fx': 'zx-min-gitglobal', 'label': 'enhancement',
     'title': "Steps write the user's global git config (~/.gitconfig) and it stays: tj-actions/changed-files leaves diff.relative=true and core.quotepath=on; later jobs, runs and the user's own git see it, no note",
     'body': sec[2] + '\n\nRelated: #45 (steps write into the shared tool cache), ADR 0087 (HOME shared between jobs).' + V},
]
json.dump(issues, open('issues-zx.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
