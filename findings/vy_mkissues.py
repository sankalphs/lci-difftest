"""Build issues-vy.json from findings/vy.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('vy.md', encoding='utf-8').read()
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
fx = {1: 'vy-min-matrixmap', 2: 'vy-min-anchorcomment', 3: 'vy-min-unibreak', 4: 'vy-min-trim', 5: 'vy-min-laterdoc', 6: 'vy-min-ltwf', 7: 'vy-min-actcp1252', 8: 'vy-min-calleecp1252', 9: 'vy-min-actsigned'}
issues = []
V2 = V.replace("lci version: 5b2d0a9.", "lci version: main 19bae3c2 (5b2d0a9 matches GitHub here; regression on main, confirmed on Windows).")
for i in range(1, 10):
    t = short.get(i, title[i])
    issues.append({'key': f'vy{i}', 'fx': fx[i], 'repro': V2 if i in (8, 9) else V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-vy.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
