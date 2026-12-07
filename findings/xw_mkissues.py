"""Build issues-xw.json from findings/xw.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xw.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL, same result).\n'

issues = [
    {'key': 'xw4-composite-coe-steps', 'fx': 'xw-min-compcoe',
     'title': 'continue-on-error: ${{ steps.<id>... }} on a step that uses a composite action reads the job steps; GitHub reads the composite inner steps (false green)',
     'body': sec[4] + V},
    {'key': 'xw1-plan-time-if-error', 'fx': 'xw-min-iferr',
     'title': 'A step or job if: that lci evaluates at plan time and that fails (fromJSON(\'x\') == 1) stops the whole run with config.expression_invalid; GitHub fails only that step, or skips the job (false red)',
     'body': sec[1] + '\n\nSecond fixture: `xw-min-iferrjob` (job level).' + V},
    {'key': 'xw2-post-stale-inputs', 'fx': 'xw-min-comppost',
     'title': 'Post steps of node actions: with:/env: see a stale job.status when the last main step failed; inside a composite, with:/env: are not evaluated again for the post',
     'body': sec[2] + '\n\nNote: part (b) is how ADR 0043 describes the composite post; GitHub evaluates them again.' + V},
    {'key': 'xw3-composite-if-error', 'fx': 'xw-min-comperr',
     'title': '(low) An if: that fails to evaluate inside a composite action fails only that inner step; GitHub stops the composite (later inner steps, also if: always(), do not run)',
     'body': sec[3] + V},
]
json.dump(issues, open('issues-xw.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
