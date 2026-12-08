"""Build issues-wb.json from findings/wb.md (finding 5 is ADR 0097 design: not filed)."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('wb.md', encoding='utf-8').read()
sec, title = {}, {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())

V = ('\n\n## Repro\n\nThe steps above use the fixture branch `fx/{fx}` of '
     '[sankalphs/lci-difftest](https://github.com/sankalphs/lci-difftest); helper: `findings/wb_tool.py` on its main branch. '
     'The GitHub side uses `gh workflow run` / "Re-run failed jobs" / a pushed tag as described.\n\n'
     'Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
fx = {1: 'wb-min-inputs', 2: 'wb-min-legs', 3: 'wb-min-coe', 4: 'wb-min-dep2', 6: 'wb-disp', 7: 'wb-tag', 8: 'wb-tag', 9: 'wb-runid'}
short = {8: 'A workflow_dispatch on a tag cannot be replayed: --tag is refused with --event workflow_dispatch; on a detached tag checkout github.ref is empty and a tag-gated job is skipped (green)'}
extra = {7: '\n\nRelated: #271 (closed; other --tag payload fields).', 5: ''}
issues = []
for i in (1, 2, 3, 4, 6, 7, 8, 9):
    t = short.get(i, title[i])
    it = {'key': f'wb{i}', 'fx': fx[i], 'repro': V.format(fx=fx[i]), 'title': t, 'body': sec[i] + extra.get(i, '')}
    if i == 8:
        it['label'] = 'enhancement'
    issues.append(it)
json.dump(issues, open('issues-wb.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']), it.get('label', ''))
