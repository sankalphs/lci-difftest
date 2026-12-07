"""Build issues-yg.json and comment files from findings/yg.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yg.md', encoding='utf-8').read()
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
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
issues = [
    {'key': 'yg1', 'fx': 'yg-min-maindir', 'repro': V,
     'title': 'Local node action: runs.main / runs.post that is not a file (a directory, or a name without .js) runs through node module resolution; GitHub fails the step with File not found (false green)',
     'body': sec[1] + '\n\nSecond fixture: `yg-min-mainext` (main without .js).'},
    {'key': 'yg2', 'fx': 'yg-min-inputcoll', 'repro': V,
     'title': '(low) Two input names that map to one INPUT_ variable (a b and a_b): lci picks the value in Go map order; GitHub uses the with: order, then the defaults',
     'body': sec[2]},
]
json.dump(issues, open('issues-yg.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

for blk in re.split(r'^- \*\*#', com, flags=re.M)[1:]:
    num = re.match(r'(\d+)\*\*', blk).group(1)
    if num == '130':
        continue
    txt = re.sub(r'\s*\n\s+', ' ', blk.split('**', 1)[1]).strip()
    open(f'yg_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YG, lci 5b2d0a9, Windows and WSL):\n\n' + txt + '\n')
    print('comment', num)
print(len(issues), sorted(sec))
