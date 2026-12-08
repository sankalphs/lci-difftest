"""Build issues-wk.json from findings/wk.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('wk.md', encoding='utf-8').read()
sec, title = {}, {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
short = {2: '--isolate: the shallow checkout reads every object of the local repo (alternates); git diff <before> HEAD / cat-file / log <sha> outside fetch-depth pass, GitHub fails with bad object (false green)'}
fx = {1: 'wk-pc', 2: 'wk-min-before', 3: 'wk-min-cone', 4: 'wk-min-cone', 5: 'wk-min-cone'}
issues = []
for i in range(1, 6):
    t = short.get(i, title[i])
    issues.append({'key': f'wk{i}', 'fx': fx[i], 'repro': V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-wk.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
