"""Build issues-ya.json and comment files from findings/ya.md (YA was cut short by an API error)."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('ya.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    head, body = p.split('\n', 1)
    body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
    m = re.match(r'F(\d+): ', head)
    sec[f'F{m.group(1)}' if m else head.split(':')[0]] = (head, body)

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
fx = 'ya-min-wfname'
repro = ('\n\n## Reproduce\n\n```\n'
         f'git clone -b fx/{fx} https://github.com/sankalphs/lci-difftest.git p && cd p\n'
         f'git update-ref -d refs/remotes/origin/fx/{fx}\n'
         'python harness/difftest.py all ya-min-wfname   # or: lci run --json --os-policy strict --no-cache per workflow file\n'
         '```\n' + V)
issues = [
    {'key': 'ya2-workflow-name-text', 'fx': fx, 'repro': repro,
     'title': '(low) github.workflow / GITHUB_WORKFLOW keep blanks around the workflow name, and a non-string name (123.0, 0x1F, True, 1e3, 007) is canonicalized; GitHub uses the trimmed source text',
     'body': sec['F2'][1]},
]
json.dump(issues, open('issues-ya.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

h, b = sec['F1']
open('ya_c311.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (YA, lci 5b2d0a9, Windows and WSL). Same cause as this issue; '
    'it adds that the filter keeps entries without the property (`null`/`""`).\n\n### ' + h + '\n\n' + b + '\n')
h, b = sec['Comment on #207']
open('ya_c207.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (YA, lci 5b2d0a9, Windows and WSL).\n\n### '
    + h.split(': ', 1)[1] + '\n\n' + b + '\n')
print(len(issues), list(sec))
