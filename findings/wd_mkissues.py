"""Build issues-wd.json (findings 1, 2 and the #239 leftover) and the #243 comment from findings/wd.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('wd.md', encoding='utf-8').read()
sec, title, com = {}, {}, ''
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    if n:
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())
    elif h.startswith('Comment candidates'):
        com = body

blk = {}
for b in re.split(r'^- \*\*(?=#\d+)', com, flags=re.M)[1:]:
    num = re.match(r'#(\d+)', b).group(1)
    body = re.sub(r'^\s*\([^)]*\)\s*:?\s*', '', b.split('**', 1)[1])
    blk[num] = link(re.sub(r'^  ', '', body, flags=re.M).strip())

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (still present on main a3405dea).\n')
issues = [
    {'key': 'wd1', 'fx': 'wd-min-addpath-empty', 'repro': V, 'title': title[1], 'body': sec[1]},
    {'key': 'wd2', 'fx': 'wd-min-pathculture', 'repro': V, 'title': title[2], 'body': sec[2]},
    {'key': 'wd3', 'fx': 'wd-fc1', 'repro': V,
     'title': '(low) GITHUB_ENV blocked names use Unicode case folding (EqualFold): NODE_OPTIONſ (long s) is refused in lci; GitHub sets it',
     'body': blk['239'] + '\n\nLeftover of #239 (closed): the same folding rule in `blockedEnv`.'},
]
json.dump(issues, open('issues-wd.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('wd_c243.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (WD, lci 5b2d0a9, Windows and WSL): ' + blk['243'] + '\n')
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))

