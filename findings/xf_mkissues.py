"""Build issues-xf.json and the #36 comment from findings/xf.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xf.md', encoding='utf-8').read()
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
    {'key': 'xf1-cancel-signal', 'fx': 'xf-min-cancel-signal',
     'title': 'A timeout or cancel kills the step at once (SIGKILL / TerminateJobObject); GitHub sends SIGINT/SIGTERM or Ctrl-C first, so bash trap handlers and pwsh finally blocks do not run in lci',
     'body': sec[1] + '\n\nNote: ADR 0030 documents the immediate kill; GitHub behaves differently.' + V},
    {'key': 'xf2-always-step-cancelled', 'fx': 'xf-min-always-running',
     'title': 'A job timeout or fail-fast cancels a running if: always() step; GitHub lets it finish (cleanup steps cut off)',
     'body': sec[2] + '\n\nNote: ADR 0035 says a job timeout kills the running step; GitHub behaves differently.' + V},
    {'key': 'xf3-composite-job-status', 'fx': 'xf-min-comp-jobstatus',
     'title': '(low) job.status inside a composite action stays success after the job timeout; GitHub gives cancelled',
     'body': sec[3] + V},
]
json.dump(issues, open('issues-xf.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xf_c36.md', 'w', encoding='utf-8').write('Also for a called job that times out:\n\n' + sec[4] + V)
print(len(issues), sorted(sec))
