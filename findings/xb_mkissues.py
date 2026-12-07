"""Build issues-xb.json from findings/xb.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xb.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'Finding (\d+)', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = ('\n\nlci version: 5b2d0a9 (Windows and WSL). The called workflows were hosted on xb-* refs of sankalphs/lci-difftest; '
     'they are deleted. `findings/xb.md` has the recipe to recreate them (`findings/xb_host/`, `xb_gen.py`).\n')

issues = [
    {'key': 'xb1-called-permissions', 'fx': 'xb-min-perm',
     'title': 'Reusable workflow: a called job that asks for more permissions than the caller job grants runs green; GitHub gives startup_failure (nested job is requesting contents: write, but is only allowed contents: read)',
     'body': sec[1] + V},
    {'key': 'xb2-remote-call-refused', 'fx': 'xb-min-refheads',
     'title': 'Remote reusable workflow that GitHub refuses at startup (missing file, YAML error, unknown ref, short SHA, @refs/heads/...) is only a gap in lci with ok: true and a false "GitHub runs it" warning',
     'body': sec[2] + V},
    {'key': 'xb3-tojson-unknown-key', 'fx': 'xb-min-tojson-missing',
     'title': '(low) toJSON(github.<unknown key>) and toJSON(job.<unknown key>) give "" (also github.job_workflow_sha); GitHub gives null',
     'body': sec[3] + V},
]
json.dump(issues, open('issues-xb.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
