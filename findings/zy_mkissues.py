"""Build issues-zy.json from findings/zy.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zy.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = ('\n\nlci version: 5b2d0a9 (Windows and WSL). GitHub runs `runs.pre` only for repository actions, so the fixtures call '
     'their own action as `sankalphs/lci-difftest/.github/actions/x@fx/<fixture>` with `remote_actions: true`.\n')

issues = [
    {'key': 'zy1-pre-plan-if', 'fx': 'zy-min-pre-skip',
     'title': 'JavaScript action pre hook (and its post) does not run for a step skipped by a plan-time if: (if: false, if: github.ref == ...); GitHub runs pre (only pre-if decides) and post',
     'body': sec[1] + V},
    {'key': 'zy2-post-order', 'fx': 'zy-min-post-order',
     'title': 'Post steps run in reverse main-step order; GitHub uses reverse registration order (a pre hook registers its post at job start), so mixed pre/no-pre actions post in another order',
     'body': sec[2] + V},
    {'key': 'zy3-composite-post-steps', 'fx': 'zy-min-comp-post',
     'title': '(low) Posts of node actions inside a composite are separate "Post Run <inner action>" steps; GitHub has one "Post Run <composite>" step',
     'body': sec[3] + V},
]
json.dump(issues, open('issues-zy.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
