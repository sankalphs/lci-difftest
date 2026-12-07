"""Build issues-zs.json from findings/zs.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zs.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'F(\d+)[. ]', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = ('\n\nlci version: 5b2d0a9 (Windows and WSL). Note: the harness always runs `--os-policy strict`; '
     'the `host` and `all` cases were run by hand in scratch repositories with no remote.\n')

issues = [
    {'key': 'zs1-strict-osmismatch-nogap', 'fx': 'zs-min-strict-nogap',
     'title': 'os_policy strict: a job skipped as skip:os-mismatch (macOS, arm, self-hosted) is not a gap, so lci push posts green for a commit whose job GitHub fails; downstream needs/aggregators differ',
     'body': sec[1]
     + '\n\n## Related design question (low): covered legs under the default `host` policy\n\n' + sec[3]
     + '\n\nRelated: #178 (skip:needs-unsupported gets no gap), #179.' + V},
    {'key': 'zs2-runs-on-group', 'fx': 'zs-min-group',
     'title': 'runs-on: {group: nosuchgroup} runs on the host as a full match with no gap; GitHub fails the job (Required runner group not found)',
     'body': sec[2] + '\n\nRelated: #163 (`group: \'\'`).' + V},
]
json.dump(issues, open('issues-zs.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
