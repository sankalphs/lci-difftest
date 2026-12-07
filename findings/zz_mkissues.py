"""Build issues-zz.json from findings/zz.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zz.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'F(\d+)[. ]', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL; default mode, `--isolate`, `--parallel 3`).\n'

issues = [
    {'key': 'zz1-artifacts-shared-across-workflows', 'fx': 'zz-min-artifact2',
     'title': "Artifacts are shared by all workflows of one lci run: workflow B downloads workflow A's artifacts (by name, pattern, merge-multiple), and an upload of a name A used fails (already exists)",
     'body': sec[1] + '\n\nRelated: #194 (all workflows share one `github.run_id`), #85 (same upload check inside one workflow).' + V},
]
json.dump(issues, open('issues-zz.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
