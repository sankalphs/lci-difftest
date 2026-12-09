"""Build issues-uf.json from findings/uf.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('uf.md', encoding='utf-8').read()
sec, title = {}, {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
short = {}
fx = {1: 'uf-min-emptyvf', 2: 'uf-min-pkgfields', 3: 'uf-min-devengines', 4: 'uf-min-cachefail'}
issues = []
for i in range(1, 5):
    t = short.get(i, title[i])
    issues.append({'key': f'uf{i}', 'fx': fx[i], 'repro': V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-uf.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
