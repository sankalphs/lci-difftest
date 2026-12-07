"""Build issues-yh.json and comment files from findings/yh.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yh.md', encoding='utf-8').read()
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
    {'key': 'yh1', 'fx': 'yh-min-ref', 'repro': V,
     'title': 'actions/checkout ref: passes for a short SHA and for git revision expressions (HEAD, @, <sha>^{commit}, <branch>~0); GitHub fails the step (false green; ADR 0040 item 4)',
     'body': sec[1]},
    {'key': 'yh2', 'fx': 'yh-min-ref', 'repro': V,
     'title': 'Windows: actions/checkout ref: with the branch name in another letter case passes (case-insensitive ref files); GitHub fails',
     'body': sec[2]},
    {'key': 'yh3', 'fx': 'yh-min-ref', 'repro': V,
     'title': 'actions/checkout token: empty (unset secret) passes with no note or gap; GitHub fails "Input required and not supplied: token" (false green)',
     'body': sec[3] + '\n\nRelated: #272.'},
    {'key': 'yh4', 'fx': 'yh-min-ref', 'repro': V,
     'title': '(low) actions/checkout github-server-url: is ignored; GitHub fetches from that server (and fails for a bad host)',
     'body': sec[4]},
    {'key': 'yh5', 'fx': 'yh-min-depth', 'repro': V,
     'title': '(low) --isolate: checkout fetch-depth is parsed with Go ParseFloat, not JavaScript Number(): 0x2/0b10 give full history, Infinity passes',
     'body': sec[5]},
]
json.dump(issues, open('issues-yh.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

for blk in re.split(r'^- \*\*#', com, flags=re.M)[1:]:
    num = re.match(r'(\d+)\*\*', blk).group(1)
    if num == '120':
        continue
    txt = re.sub(r'\s*\n\s+', ' ', blk.split('**', 1)[1]).strip()
    open(f'yh_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YH, lci 5b2d0a9, Windows and WSL):\n\n' + txt + '\n')
    print('comment', num)
print(len(issues), sorted(sec))
