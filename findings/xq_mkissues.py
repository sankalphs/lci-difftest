"""Build issues-xq.json from findings/xq.md (### F1 / ### F2 sections)."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xq.md', encoding='utf-8').read()
findings = text.split('## Findings', 1)[1].split('\n## ', 1)[0]
sec = {}
for p in re.split(r'^### ', findings, flags=re.M)[1:]:
    n = re.match(r'F(\d+):', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL, same result).\n'

issues = [
    {'key': 'xq2-tag-payload', 'fx': 'xq-min-tagtip',
     'title': '--tag replay payload: base_ref is always null (GitHub: the branch whose head is the tag), compare is commit/<sha> (GitHub: compare/<tag>), commits is [] for a tag on a new commit (GitHub: [head])',
     'body': sec[2] + '\n\nMore fixtures: `xq-min-tagmid`, `xq-names`, `xq-evt`. Tag pushes were made with `findings/xq_tag.py`.' + V},
    {'key': 'xq1-token-missing-hint', 'fx': 'xq-min-token',
     'title': '(enhancement) github.token is empty and result.missing_secrets does not name it: docker/metadata-action and action-junit-report fail with "Bad credentials" / "A token is required" and no hint',
     'body': sec[1] + V},
]
json.dump(issues, open('issues-xq.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
