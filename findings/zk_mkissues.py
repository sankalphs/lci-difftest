"""Build issues-zk.json from findings/zk.md (sections are reused as issue bodies)."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zk.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    m = re.match(r'(\d+)\. ', p)
    if m:
        body = p.split('\n', 1)[1].strip()
        # bare run ids -> links
        body = re.sub(r'(?<![\w/])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(m.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL give the same verdict).\n'

issues = [
    {'key': 'zk13-empty-values', 'fx': 'zk-min-concurrency',
     'title': "Workflow validation: empty values pass in lci (concurrency '' / {} / {group: ''}, shell '', step id '', uses '', container: {}, matrix include: [{}]); GitHub refuses the file",
     'body': '## Empty strings\n\n' + sec[1] + '\n\n## Empty mappings\n\n' + sec[3] + V},
    {'key': 'zk2-runs-on-empty', 'fx': 'zk-min-runsonempty',
     'title': "Empty runs-on label or group is checked only for a job that runs (if: false skips it), and a literal runs-on: {group: ''} always passes; GitHub refuses the file",
     'body': sec[2] + V},
    {'key': 'zk4-max-parallel', 'fx': 'zk-min-maxpar',
     'title': 'strategy.max-parallel 0, -1 or 1.5 makes lci refuse the workflow (and with #49 the whole repository); GitHub runs it',
     'body': sec[4] + V},
    {'key': 'zk5-shell-unknown', 'fx': 'zk-min-shellperl',
     'title': 'A shell that is not a built-in name and has no {0} (perl, bogus) makes lci refuse the workflow at load; GitHub fails only that step at run time',
     'body': sec[5] + V},
    {'key': 'zk6-service-shorthand', 'fx': 'zk-min-svcimage',
     'title': "services: {s: redis:7} (image shorthand) makes lci refuse the workflow: cannot unmarshal !!str into model.ContainerSpec; GitHub starts the service",
     'body': sec[6] + V},
    {'key': 'zk7-error-line', 'fx': 'zk-bad',
     'title': '(low) Wrong-typed step key (env: [A=1], name: {a: b}, timeout-minutes: \'5\'): lci error says "Unknown Property run" on the next line; GitHub names the real key and line',
     'body': sec[7] + V},
]
json.dump(issues, open('issues-zk.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), [len(i['body']) for i in issues])
