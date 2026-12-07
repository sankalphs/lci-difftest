"""Build issues-zq.json from findings/zq.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zq.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^Comment on #173 or file new\.\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL).\n'

issues = [
    {'key': 'zq1-call-with-twice', 'fx': 'zq-min-call-with-twice',
     'title': "Reusable workflow call: with: values that read inputs.* are evaluated again on the called scope (x-${{ inputs.s }} gives x-x-); also input defaults, workflow_call outputs, nested and matrix calls",
     'body': sec[1] + '\n\n## Same double pass: `github.job` in a call\'s `with:` (low)\n\n' + sec[4] + V},
    {'key': 'zq2-call-runtime-type', 'fx': 'zq-min-call-typed-runtime',
     'title': "Reusable workflow call: a run-time with: value of the wrong type ('7' into number, 'true' or null into boolean, object into string) runs; GitHub fails the call job (false green)",
     'body': sec[2] + V},
    {'key': 'zq3-string-input-type', 'fx': 'zq-min-call-typed-runtime',
     'title': 'Reusable workflow call: a string input keeps the type of a non-string value (toJSON(inputs.s) is 7, false, null; GitHub "7", "false", "")',
     'body': sec[3] + V},
]
json.dump(issues, open('issues-zq.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
