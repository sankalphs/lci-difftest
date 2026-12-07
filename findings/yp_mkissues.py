"""Build issues-yp.json from findings/yp.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yp.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip()
        body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body
    elif p.startswith('Documented limits'):
        lim = p.split('\n', 1)[1].strip()

V = ('\n\n## Reproduce\n\nThe repro script is `findings/yp_1_ignored.sh` in '
     'https://github.com/sankalphs/lci-difftest (main branch); the GitHub side is branch `fx/yp-min-ignored`.\n\n'
     'Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
issues = [
    {'key': 'yp1', 'fx': 'yp-min-ignored', 'repro': V,
     'title': 'Workflow files, callees and local actions that git ignores are planned and run from disk: --isolate/lci push get a green guard for a commit that fails on GitHub, and edits to them reuse the cached pass',
     'body': sec[1] + '\n\nRelated: #289, #223.\n\nDoc note: ADR 0037 "Consequences" does not name host env vars as a cache limit, and still says that secret values and the run number are not in the key (#88 and ADR 0108 changed that).'},
]
json.dump(issues, open('issues-yp.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
