"""Build issues-zn.json and the #57 comment from findings/zn.md."""
import json
import re

text = open('zn.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL).\n'

issues = [
    {'key': 'zn1-uv-v5-venv', 'fx': 'zn-min-uv-v5-venv',
     'title': 'setup-uv@v5 with python-version does not create and activate .venv (no VIRTUAL_ENV, venv not on PATH); uv pip install then fails, no note',
     'body': sec[1] + V},
]
json.dump(issues, open('issues-zn.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('zn_c57.md', 'w', encoding='utf-8').write(
    'Same class for setup-uv (post-step cache save):\n\n' + sec[2] + V)
print(len(issues), sorted(sec))
