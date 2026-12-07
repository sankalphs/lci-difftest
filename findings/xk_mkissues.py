"""Build issues-xk.json and the #36 comment from findings/xk.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xk.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL, same result).\n'

issues = [
    {'key': 'xk1-call-ancestors', 'fx': 'xk-min-callanc',
     'title': 'Job status functions stop at a reusable-workflow call: a failed or skipped job above the call is not seen by failure() or the implicit success() of a job below it',
     'body': sec[1] + '\n\nNote: the walk stops at the call on purpose for Sathvikar01/lci#67; a fix must keep that case.' + V},
    {'key': 'xk2-early-skip-parallel', 'fx': 'xk-min-earlyskip',
     'title': 'With --parallel 2 or more, a job whose needs were all skipped at plan time starts before its other ancestors finish: failure() / !failure() read a still-running ancestor',
     'body': sec[2] + V},
]
json.dump(issues, open('issues-xk.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xk_c36.md', 'w', encoding='utf-8').write(
    'Related: an empty `workflow_call` output is dropped from `needs.<call>.outputs` also when the called job succeeds. Fixture `xk-min-calloutskip`.\n\n' + sec[3] + V)
print(len(issues), sorted(sec))
