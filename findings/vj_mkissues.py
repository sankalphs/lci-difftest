"""Build issues-vj.json from findings/vj.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('vj.md', encoding='utf-8').read()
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
fx = {1: 'vj-min-inmeta', 2: 'vj-min-inmeta', 3: 'vj-min-mainexpr', 4: 'vj-min-postreload', 5: 'vj-min-planrecheck', 6: 'vj-min-pwdmask'}
issues = []
for i in range(1, 7):
    t = short.get(i, title[i])
    issues.append({'key': f'vj{i}', 'fx': fx[i], 'repro': V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-vj.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

cm = text.split('## Comment candidates')[1]
m = re.search(r'- \*\*#107\*\* \(closed; YAML tags\), or a new low issue: (.*?)(?=\n- \*\*#)', cm, re.S)
issues.append({'key': 'vj7', 'fx': 'vj-meta', 'repro': V,
  'title': "(low) action.yml with a YAML tag (`default: !!str 010`): GitHub's action reader refuses every tag and fails the step; lci runs the action",
  'body': link('Related: #107 (closed; YAML tags in workflow files). ' + m.group(1).strip())})
json.dump(issues, open('issues-vj.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
