"""Build issues-yj.json and comment files from findings/yj.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yj.md', encoding='utf-8').read()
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
     'lci version: 5b2d0a9. Only dummy secret values were used.\n')
issues = [
    {'key': 'yj1', 'fx': 'yj-min-qerr', 'repro': V,
     'title': 'Secret leak: a secret that holds " or \\ is printed unmasked in lci error text (step log, result.json, run --json failures[].error/tail) because %q quoting escapes it and the mask does not match',
     'body': sec[1] + '\n\nRelated: #32 (GitHub also masks the JSON-escaped form).'},
    {'key': 'yj2', 'fx': 'yj-min-cp437', 'repro': V,
     'title': 'Secret leak (Windows): a non-ASCII secret printed by pwsh or cmd is not masked when lci starts from an OEM code page (437) console',
     'body': sec[2] + '\n\nRoot cause: #144 (console code page).'},
]
json.dump(issues, open('issues-yj.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

for blk in re.split(r'^- #', com, flags=re.M)[1:]:
    num = re.match(r'(\d+)', blk).group(1)
    if num == '99':
        continue
    txt = re.sub(r'\s*\n\s+', ' ', blk.split(':', 1)[1]).strip()
    open(f'yj_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YJ, lci 5b2d0a9, dummy secrets only):\n\n' + txt + '\n')
    print('comment', num)
print(len(issues), sorted(sec))
