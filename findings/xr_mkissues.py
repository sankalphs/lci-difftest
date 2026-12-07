"""Build issues-xr.json and comments from findings/xr.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xr.md', encoding='utf-8').read()
link = lambda s: re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
comments = ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    body = p.split('\n', 1)[1].strip().rstrip('-').strip()
    body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
    if n:
        sec[int(n.group(1))] = link(body)
    elif p.startswith('Comment items'):
        comments = link(body)

V = '\n\nlci version: 5b2d0a9 (Windows and WSL, same result).\n'

issues = [
    {'key': 'xr3b-null-key', 'fx': 'xr-min-nullkey',
     'title': 'A null mapping key (env: {NULL: v}, ~, null; matrix key ~) is dropped by lci and the run passes; GitHub refuses the file (false green)',
     'body': 'This issue is the null-key part of the section below; the typed-key part is a separate issue.\n\n' + sec[3] + V},
    {'key': 'xr3-typed-keys', 'fx': 'xr-min-typedkeys2',
     'title': 'Plain mapping keys are not typed: env/outputs/with:/action.yml input keys 0x1F, 1.50, TRUE, 0o10 keep their text (GitHub 31, 1.5, true, 8); action inputs that collide after typing pass in lci (GitHub: already defined)',
     'body': 'This issue is the typed-key part (including the action input collision, fixture `xr-min-typedkeys`, a false green); the null-key part is a separate issue.\n\n' + sec[3] + V},
    {'key': 'xr1-alias-canon', 'fx': 'xr-min-aliascanon',
     'title': 'An alias of a matrix scalar or of a mapping key keeps its source text: X: *n with &n 0x10 is 0x10 in lci, 16 on GitHub',
     'body': sec[1] + V},
    {'key': 'xr4-signed-hex', 'fx': 'xr-min-signedhex',
     'title': '(low) Plain scalars -0x10, +0x10, 0X10, 0O17, -0o17, +0o17 are strings in lci; GitHub refuses the file (invalid int)',
     'body': sec[4] + V},
    {'key': 'xr5-cp1252', 'fx': 'xr-min-cp1252',
     'title': '(low) A workflow file that is not valid UTF-8 is refused by lci; GitHub reads it as Windows-1252 and runs it',
     'body': sec[5] + V},
    {'key': 'xr2-merge-key', 'fx': 'xr-min-mergekey',
     'title': '(low) lci refuses every << key; GitHub reads << as a plain key in env and matrix and runs the file',
     'body': sec[2] + V},
]
json.dump(issues, open('issues-xr.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
items = re.split(r'^(?=- \*\*#)', comments, flags=re.M)
out = {}
for it in items:
    m = re.match(r'- \*\*#(\d+)', it)
    if m:
        out.setdefault(m.group(1), []).append(it.strip())
for n, its in out.items():
    open(f'xr_c{n}.md', 'w', encoding='utf-8').write('More cases from the YAML syntax fuzz (fixtures `xr-fuzz1`..`xr-fuzz4`):\n\n' + '\n'.join(its) + V)
print(len(issues), sorted(sec), sorted(out))
