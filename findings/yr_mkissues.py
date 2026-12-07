"""Build issues-yr.json and comment files from findings/yr.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yr.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, com = {}, ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
    if n:
        sec[int(n.group(1))] = body
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
issues = [
    {'key': 'yr1', 'fx': 'yr-min-dotgit', 'repro': V,
     'title': 'uses: owner/repo.git[/path]@ref runs green in lci (also inside a remote composite); GitHub fails the job "repository not found" (false green)',
     'body': sec[1]},
    {'key': 'yr2', 'fx': 'yr-min-pkgat', 'repro': V,
     'title': 'A remote action ref that holds @ (uses: owner/repo/path@pkg@1.0): GitHub refuses the workflow file at startup; lci runs it green with no gap',
     'body': sec[2] + '\n\nSecond fixture: `yr-min-pkgat2`. Related: #206, #318.'},
    {'key': 'yr3', 'fx': 'yr-min-export', 'repro': V,
     'title': "Remote action files come from git checkout, not GitHub's archive: export-ignore / export-subst are not applied, LFS files are smudged on Windows (GitHub: pointer files)",
     'body': sec[3] + '\n\nSecond fixture: `yr-min-lfs`. Related: #148 (same function).'},
    {'key': 'yr4', 'fx': 'yr-min-spaces', 'repro': V,
     'title': '(low) uses: forms that GitHub runs become gaps in lci: blanks around the value, owner/repo/@ref, owner/repo//path@ref',
     'body': sec[4] + '\n\nRelated: #318 (the local reusable-workflow case).'},
    {'key': 'yr5', 'fx': 'yr-min-dotgit', 'repro': '\n\nThis is a hand test on Windows with a local file server for the action repository (see the steps above); there is no separate GitHub run. ' + V.strip() + '\n',
     'title': "A remote action repository that is gone still runs green from lci's saved ref: the server's \"not found\" counts as offline (offline: true, no gap)",
     'body': sec[5]},
]
json.dump(issues, open('issues-yr.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
blks = re.split(r'^- \*\*', com, flags=re.M)[1:]
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
for b in blks:
    m = re.match(r'#(\d+)', b)
    if not m:
        print('skip', b[:60])
        continue
    num = m.group(1)
    open(f'yr_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YR, lci 5b2d0a9, Windows and WSL): ' + fix(b.split('**', 1)[1].lstrip(' :')) + '\n')
    print('comment', num)
print(len(issues), sorted(sec))
