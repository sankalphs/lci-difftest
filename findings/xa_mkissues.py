"""Build issues-xa.json and the #135 comment from findings/xa.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xa.md', encoding='utf-8').read()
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
    {'key': 'xa1-default-step-name-raw', 'fx': 'xa-min-stepname-fail',
     'title': 'Default step names "Run <script>" keep the raw ${{ }} text (also in failures[].step_name and lci logs); GitHub shows the evaluated script',
     'body': sec[1] + V},
    {'key': 'xa4-annotation-caps', 'fx': 'xa-min-annot',
     'title': 'Annotation caps: no 50-per-job cap and no 4096-char message cut; lci run --json keeps 50 for the whole run, so one noisy job hides another job\'s annotations',
     'body': sec[4] + V},
    {'key': 'xa236-name-edge-cases', 'fx': 'xa-min-stepname',
     'title': '(low) Name edge cases: empty/failing step name expression (GitHub "run" + warning), trailing spaces, job.status in a step name, job names over 100 chars not cut, caller job with a skipped if-false leg and raw name',
     'body': '## Step name edge cases\n\n' + sec[2] + '\n\n## Job names over 100 characters\n\n' + sec[3]
     + '\n\n## Reusable-workflow caller job\n\n' + sec[6] + V},
]
json.dump(issues, open('issues-xa.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xa_c49.md', 'w', encoding='utf-8').write(
    'Another load-time stop of the whole run (low): a job `name:` expression that fails at run time.\n\n' + sec[5] + V)
print(len(issues), sorted(sec))
