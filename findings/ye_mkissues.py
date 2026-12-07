"""Build issues-ye.json and the #99 comment from findings/ye.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('ye.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
        sec[int(n.group(1))] = (h[len(n.group(0)):].strip(), body)

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
issues = [
    {'key': 'ye1', 'fx': 'ye-min-canceltm', 'repro': V,
     'title': 'Job cancel-timeout-minutes is ignored: after a job timeout, if: always() cleanup steps run with no limit; GitHub kills the job cancel-timeout-minutes after the cancel (silent, gaps: [])',
     'body': sec[1][1] + '\n\nRelated: #216, #293.'},
]
json.dump(issues, open('issues-ye.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
h, b = sec[2]
open('ye_c99.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (YE, lci 5b2d0a9, Windows and WSL).\n\n### '
    + h.replace('(comment on #99) ', '') + '\n\n' + b + '\n')
print(len(issues), sorted(sec))
