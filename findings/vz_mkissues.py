"""Build issues-vz.json from findings/vz.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('vz.md', encoding='utf-8').read()
sec, title = {}, {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9. Each case matched GitHub with `--no-cache` (control run). The stock harness passes '
     '`--no-cache`, which turns reuse off; the multi-commit driver is `findings/vz_tool.py` in sankalphs/lci-difftest.\n')
short = {}
fx = {1: 'vz-hk', 2: 'vz-hksnap', 3: 'vz-nest', 4: 'vz-keys2', 5: 'vz-keys2', 6: 'vz-keys2', 7: 'vz-keys2'}
issues = []
for i in range(1, 8):
    t = short.get(i, title[i])
    issues.append({'key': f'vz{i}', 'fx': fx[i], 'repro': V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-vz.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
