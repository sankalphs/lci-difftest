"""Build issues-zv.json from findings/zv.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zv.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'F(\d+)[. ]', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL).\n'

issues = [
    {'key': 'zv4-shared-run-id', 'fx': 'zv-min-runid',
     'title': 'All workflows of one lci run share one github.run_id: concurrency groups with ${{ github.head_ref || github.run_id }} cancel sibling workflows, lci exits 1 (false red); GitHub passes',
     'body': sec[4] + V},
    {'key': 'zv1-deadlock-wf-job', 'fx': 'zv-min-deadlock',
     'title': 'Same concurrency group at workflow and job level: GitHub fails the job (deadlock detected); lci runs it, exit 0, no gap (false green)',
     'body': sec[1] + V},
    {'key': 'zv23-called-wf-concurrency', 'fx': 'zv-min-calledwf',
     'title': 'Reusable workflows: concurrency of the uses: caller job and of the called workflow is ignored (no deadlock failure; two calls in one run both run where GitHub cancels one)',
     'body': '## Caller and called group equal: deadlock on GitHub\n\n' + sec[2]
     + '\n\n## Workflow-level group of a called workflow\n\n' + sec[3] + V},
    {'key': 'zv5-par1-no-note', 'fx': 'zv-min-par1',
     'title': '(low) With the default --parallel 1, job-level concurrency groups never wait or cancel and lci gives no note; exit 0 where GitHub cancels jobs',
     'body': sec[5] + V},
]
json.dump(issues, open('issues-zv.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
