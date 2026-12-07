"""Build issues-yd.json and comment files from findings/yd.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yd.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    head, body = p.split('\n', 1)
    body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
    m = re.match(r'(\d+)\. ', head)
    c = re.search(r'Comment on #(\d+): (.*)', head)
    if c:
        sec['c' + c.group(1)] = (c.group(2), body)
    elif m:
        sec[int(m.group(1))] = (head, body)

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
issues = [
    {'key': 'yd1-oidc-no-gap', 'fx': 'yd-min-oidc', 'repro': V,
     'title': 'permissions: id-token: write gives no ACTIONS_ID_TOKEN_REQUEST_URL/TOKEN and lci reports no gap; OIDC steps fail only at run time (red locally, green on GitHub)',
     'body': sec[1][1] + '\n\nRelated: #272 (same class: a hosted-only service with no gap).'},
]
json.dump(issues, open('issues-yd.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for k in ('c94', 'c58'):
    h, b = sec[k]
    open(f'yd_{k}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YD, lci 5b2d0a9, Windows and WSL).\n\n### ' + h + '\n\n' + b + '\n')
print(len(issues), list(sec))
