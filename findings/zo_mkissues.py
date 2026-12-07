"""Build issues-zo.json and the #171 comment from findings/zo.md."""
import json
import re

text = open('zo.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    m = re.match(r'(?:\(scope for #171\) )?.*?', p)
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL).\n'

issues = [
    {'key': 'zo1-event-file-merge-sha', 'fx': 'zo-min-payload',
     'title': '--event-file with a real pull_request payload: opened is refused (merge_commit_sha null), synchronize names the previous merge commit and can silently test the previous head',
     'body': sec[1] + V},
]
json.dump(issues, open('issues-zo.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('zo_c171.md', 'w', encoding='utf-8').write(
    'Same root cause also hits `branches:` (and on `pull_request`, not only `push`):\n\n' + sec[2] + V)
print(len(issues), len(sec[1]), len(sec[2]))
