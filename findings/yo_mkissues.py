"""Build issues-yo.json from findings/yo.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yo.md', encoding='utf-8').read()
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
    {'key': 'yo1', 'fx': 'yo-min-vars', 'repro': V,
     'title': 'vars.X with no local value reads as "" with no report: a job or step gated on a repository variable is skipped and lci reports parity complete, gaps [] (GitHub runs it and fails)',
     'body': sec[1] + '\n\nRelated: #272 (same kind of silent empty value). ADR 0021 names `.lci.yml` `vars:` as the only source; there is no `missing_vars` field like `missing_secrets`.'},
    {'key': 'yo2', 'fx': 'yo-min-labels-lin', 'repro': V,
     'title': 'runs-on labels that no GitHub-hosted runner serves (retired ubuntu-20.04/windows-2019, hosted label + extra label, padded expression label) run as a full match in lci; GitHub queues the job forever',
     'body': sec[2] + '\n\nRelated: #190 (the multi-label case has the same cause, `os.go:117`). Second fixture: `yo-min-labels-win`.'},
]
json.dump(issues, open('issues-yo.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
