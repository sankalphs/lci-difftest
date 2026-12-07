"""Build issues-zt.json from findings/zt.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zt.md', encoding='utf-8').read()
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
    {'key': 'zt1-event-file-review', 'fx': 'zt-min-review',
     'title': '--event-file takes any payload with a pull_request object as a pull_request event: a real pull_request_review payload runs on: pull_request workflows and skips on: pull_request_review ones, exit 0',
     'body': sec[1] + '\n\nRelated: #177 (other `--event-file` pull_request payload problems).' + V},
    {'key': 'zt2-other-events', 'fx': 'zt-events', 'label': 'enhancement',
     'title': 'Events release, create, delete, issues, issue_comment, label, milestone, pull_request_review cannot be run, planned or replayed (--event / --event-file refuse them)',
     'body': sec[2] + '\n\nRelated: #113 (repository_dispatch), #160 (schedule), #48 (`on: create` on a branch-creating push).' + V},
]
json.dump(issues, open('issues-zt.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
