"""Build issues-yq.json and the #274 comment file from findings/yq.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yq.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
    if n:
        sec[int(n.group(1))] = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9. Repro scripts are in `findings/` of sankalphs/lci-difftest (main).\n')
issues = [
    {'key': 'yq1', 'fx': 'yq-min-linkroot', 'repro': V,
     'title': "Run started from a path through a symlink or junction: every hashFiles() returns '' (ok: true, no warning); on Windows actions/cache restores nothing",
     'body': sec[1] + '\n\nRelated: #274 (a link inside the pattern path; same walk code).'},
    {'key': 'yq2', 'fx': 'yq-paths', 'repro': V,
     'title': '(low) Linux: a local node action fails when the clone path holds a double quote; lci drops the quote from the script path (Cannot find module)',
     'body': sec[2]},
    {'key': 'yq3', 'fx': 'yq-min-owner', 'repro': V,
     'title': 'A repository git refuses (safe.directory "dubious ownership", e.g. a UNC path) runs green as a non-git folder with empty github.sha/ref; --isolate and status say "not a git repository"',
     'body': sec[3] + '\n\nRelated but different: #301, #225.'},
]
json.dump(issues, open('issues-yq.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('yq_c274.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (YQ, lci 5b2d0a9, Windows and WSL): when the run starts from a path '
    'through a symlink or junction (the repository root itself is reached through a link), every hashFiles() '
    "returns '' with ok: true, and on Windows actions/cache restores nothing. This is the same walk code "
    '(`walkStarts` / `filepath.WalkDir` do not follow a link). Filed as a separate issue; a fix here may cover both.\n')
print(len(issues), sorted(sec))
