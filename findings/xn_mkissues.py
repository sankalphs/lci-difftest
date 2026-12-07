"""Build issues-xn.json and comments (#91, #165) from findings/xn.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xn.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9.\n'
cand = re.search(r'^## Comment candidates.*?\n\n(.*?)(?=^## )', text, flags=re.M | re.S).group(1)
c91, c165 = re.split(r'^(?=- #165)', cand, flags=re.M)
fix = lambda s: re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)

issues = [
    {'key': 'xn1-linux-crlf-strip', 'fx': 'xn-min-cr',
     'title': 'Linux: lci removes the CR of every CRLF in a run script; GitHub keeps it, so bash/sh steps that fail on GitHub (set -u\\r, cd .\\r) pass in lci',
     'body': sec[1] + '\n\nHosts: WSL (Linux). The Windows runner converts line ends on purpose (ADR 0031).' + V},
    {'key': 'xn2a-cmd-path', 'fx': 'xn-min-shellpath',
     'title': 'Windows: shell: cmd always runs the host %ComSpec% and never looks up cmd on PATH (GITHUB_PATH); GitHub runs the first cmd on PATH',
     'body': 'This issue is the `cmd` part of the finding below (a bug: the fix for Sathvikar01/lci#842 uses the host `%ComSpec%`). '
             'The `bash`/`sh` part is a separate design question (ADR 0009), filed as its own issue.\n\n' + sec[2] + V},
    {'key': 'xn2b-bash-path', 'fx': 'xn-min-shellpath',
     'title': '(design question) Windows: shell: bash / sh always run Git for Windows bash/sh (ADR 0009); GitHub runs the first bash/sh on PATH (GITHUB_PATH)',
     'body': 'This issue is the `bash`/`sh` part of the finding below. ADR 0009 puts Git for Windows first on purpose; '
             'ADR 0031 and GitHub look the shell up on PATH. The `cmd` part is a separate bug issue.\n\n' + sec[2] + V},
]
json.dump(issues, open('issues-xn.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xn_c91.md', 'w', encoding='utf-8').write('Also for built-in `shell: bash` / `sh`:\n\n' + fix(c91).strip() + V)
open('xn_c165.md', 'w', encoding='utf-8').write('Also:\n\n' + fix(c165).strip() + V)
print(len(issues), sorted(sec))
