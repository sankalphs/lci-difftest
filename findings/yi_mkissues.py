"""Build issues-yi.json and the #177 comment from findings/yi.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yi.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip()
        body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result). The fixture branches `fx/yi-min-merged` and '
     '`fx/yi-min-unmerged` (with their `-base` branches) and their closed PRs in sankalphs/lci-difftest are kept as evidence.\n')
issues = [
    {'key': 'yi1', 'fx': 'yi-min-merged', 'repro': V,
     'title': '(low) --isolate checkout of a merged pull request replay (closed, merged: true) detaches HEAD; GitHub checks out the base branch',
     'body': sec[1]},
    {'key': 'yi2', 'fx': 'yi-min-unmerged', 'repro': V,
     'title': '(low) Closed, unmerged pull request replay: lci fetches the merge commit only from refs/pull/N/merge (deleted on close), never by SHA, and the hint names the deleted ref',
     'body': sec[2]},
    {'key': 'yi3', 'fx': 'yi-min-merged', 'repro': V, 'label': 'question',
     'title': '(low, design question) --pr <n> on a merged or closed pull request replays synchronize and pairs refs/pull/N/merge with the real merge commit, with no warning',
     'body': sec[3] + '\n\nRelated: ADR 0111.'},
]
json.dump(issues, open('issues-yi.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
m = re.search(r'- Comment on #177 \(scope\): (.*?)\n- ', text, flags=re.S)
open('yi_c177.md', 'w', encoding='utf-8').write(
    'Scope note from differential testing (YI, lci 5b2d0a9, Windows and WSL): '
    + re.sub(r'\s*\n\s+', ' ', m.group(1)).strip() + '\n')
print(len(issues), sorted(sec))
