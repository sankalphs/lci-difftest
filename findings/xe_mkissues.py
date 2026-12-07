"""Build issues-xe.json from findings/xe.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xe.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'Finding XE-(\d+)', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = ('\n\nlci version: 5b2d0a9. The harness runs WSL lci on an ext4 clone; this needs a clone under /mnt '
     '(helpers `harness/xe_mnt.py`, `harness/xe_guard.py` in sankalphs/lci-difftest).\n')

issues = [
    {'key': 'xe1-mnt-noexec', 'fx': 'xe-min-noexec', 'label': 'enhancement',
     'title': 'WSL with the repository on /mnt (drvfs): a 100644 script run as ./x.sh passes with no warning (GitHub fails, exit 126); the Windows parity warning is skipped on Linux',
     'body': sec[1] + V},
    {'key': 'xe2-cross-host-lock', 'fx': 'xe-min-crosslock',
     'title': '(low) Windows lci and WSL lci on one repository (/mnt) do not share concurrency groups: flock and LockFileEx on the same file do not exclude each other, both legs run at once',
     'body': sec[2] + V},
]
json.dump(issues, open('issues-xe.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
