"""Build issues-yw.json and comment files (#104, #293) from findings/yw.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[78]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('yw.md', encoding='utf-8').read()
sec, title, com = {}, {}, ''
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    if n:
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
extra = {1: '\n\nRelated but different: #300 (there the inner if: fails at run time and GitHub runs the earlier inner steps).',
         2: '', 3: '\n\nRelated: #82.'}
fx = {1: 'yw-min-compif', 2: 'yw-min-compif', 3: 'yw-min-negzlit'}
issues = [{'key': f'yw{i}', 'fx': fx[i], 'repro': V, 'title': title[i], 'body': sec[i] + extra[i]} for i in (1, 2, 3)]
json.dump(issues, open('issues-yw.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
for b in re.split(r'^- \*\*', com, flags=re.M)[1:]:
    m = re.match(r'#(\d+)', b)
    if not m or m.group(1) not in ('104', '293'):
        continue
    rest = re.sub(r'^[\s*]*(\([^)]*\))?[\s:]*', '', b.split('**', 1)[1])
    open(f'yw_c{m.group(1)}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YW, lci 5b2d0a9, Windows and WSL): ' + fix(rest) + '\n')
    print('comment', m.group(1))
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
