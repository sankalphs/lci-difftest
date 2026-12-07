"""Build issues-yk.json from findings/yk.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yk.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip()
        body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
issues = [
    {'key': 'yk1', 'fx': 'yk-min-steps', 'repro': V,
     'title': '(low) A job with 1000 or more run: steps without id runs in lci; GitHub refuses the file ("Unable to create a unique name") (false green)',
     'body': sec[1]},
    {'key': 'yk2', 'fx': 'yk-min-nodes', 'repro': V,
     'title': 'GitHub refuses a workflow file with more than about 50,000 YAML nodes ("Maximum YAML nodes exceeded"); lci accepts up to 1,000,000 (false green, a 617-byte file with aliases)',
     'body': sec[2] + '\n\nRelated: #134 (expression limits).'},
    {'key': 'yk3', 'fx': 'yk-min-cdepth', 'repro': V,
     'title': 'Local composite actions nested more than 10 deep fail in lci; GitHub runs them (80 levels tested) (false red)',
     'body': sec[3] + '\n\nRelated: #136 (reusable workflow depth).'},
    {'key': 'yk4', 'fx': 'yk-min-timeout', 'repro': V,
     'title': "(low) A step timeout-minutes over 71582 (2^32-2 ms) runs in lci; GitHub fails the job (Parameter 'delay') and the step does not run (false green)",
     'body': sec[4]},
]
json.dump(issues, open('issues-yk.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
