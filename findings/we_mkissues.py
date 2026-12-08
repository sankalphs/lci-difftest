"""Build issues-we.json (findings 1, 2, 4; finding 3 is ADR 0077 design) and the #168 comment from findings/we.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('we.md', encoding='utf-8').read()
sec, title, com = {}, {}, ''
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    if n:
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\n## Repro\n\nThe pushes need a special history; the steps above use branches `fx/{fx}` of '
     '[sankalphs/lci-difftest](https://github.com/sankalphs/lci-difftest) (helpers `findings/we_skip.py`, `findings/we_gen.py`, '
     '`findings/we_plan.sh` on its main branch).\n\n'
     'Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (code still present on main a3405dea).\n')
fx = {1: 'we-sk', 2: 'we-min-c21', 4: 'we-min-orphan'}
issues = [{'key': f'we{i}', 'fx': fx[i], 'repro': V.format(fx=fx[i]), 'title': title[i], 'body': sec[i]} for i in (1, 2, 4)]
json.dump(issues, open('issues-we.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for b in re.split(r'^- \*\*(?=#\d+)', com, flags=re.M)[1:]:
    num = re.match(r'#(\d+)', b).group(1)
    body = re.sub(r'^\s*\([^)]*\)\s*:?\s*', '', b.split('**', 1)[1])
    body = link(re.sub(r'^  ', '', body, flags=re.M).strip())
    open(f'we_c{num}.md', 'w', encoding='utf-8').write(
        'From differential testing (WE, lci 5b2d0a9, before PR #426; worth a check with the fix): ' + body + '\n')
    print('comment', num)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
