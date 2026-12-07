"""Build issues-xu.json and the #69 comment from findings/xu.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xu.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'Finding (\d+)', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9.\n'

issues = [
    {'key': 'xu1-lfs-smudge-isolate', 'fx': 'xu-min-lfs-iso',
     'title': 'Windows: --isolate checkout with lfs: false (the default) smudges LFS pointer files to real content when the host has git-lfs; GitHub gives the pointer (false green)',
     'body': sec[1] + '\n\nSecond fixture: `xu-min-lfs`. With `GIT_LFS_SKIP_SMUDGE=1` lci matches GitHub.' + V},
    {'key': 'xu2-symlink-workflow', 'fx': 'xu-min-wflink',
     'title': 'Linux: a workflow file that is a symlink runs in lci, and a dangling one is dropped silently; GitHub fails that workflow file with no jobs',
     'body': sec[2] + '\n\nNote: commit eecbc30 (fix for Sathvikar01/lci#614) kept symlinks to regular files on purpose; GitHub refuses them.' + V},
    {'key': 'xu3-workflows-dir-case', 'fx': 'xu-min-wfcase',
     'title': '(low) Windows: workflows under .github/Workflows/ (other case) run in lci; GitHub ignores them',
     'body': sec[3] + V},
]
json.dump(issues, open('issues-xu.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xu_c69.md', 'w', encoding='utf-8').write(
    'Also `core.symlinks`: isolated legs on Windows get `core.symlinks=false` from the host, but the GitHub windows image has `true`. '
    'Committed symlinks are plain text files in lci and real links on GitHub. The host can make symlinks (Developer Mode), so this is lci\'s choice for its own clone. '
    'Fixture `xu-co-opts-iso` (sankalphs/lci-difftest, `findings/xu.md`).' + V)
print(len(issues), sorted(sec))
