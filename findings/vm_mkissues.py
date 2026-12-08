"""Build issues-vm.json from findings/vm.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('vm.md', encoding='utf-8').read()
sec, title = {}, {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n\nWarning: these fixtures change the tool cache. Run them only with an empty private cache '
     '(`LCI_TOOL_CACHE`, or `findings/vm_tool.py` in sankalphs/lci-difftest).\n')
short = {1: "A setup action that uses @actions/tool-cache (buildjet/setup-node) overwrites lci's node/<v>/x64 entry; later jobs and runs refuse it (shim fails, node actions fall back)", 2: "Parallel legs share one RUNNER_TOOL_CACHE: two legs that install the same tool on a cold cache delete each other's install (exit 127)"}
fx = {1: 'vm-nodefork2', 2: 'vm-race'}
issues = []
for i in range(1, 3):
    t = short.get(i, title[i])
    issues.append({'key': f'vm{i}', 'fx': fx[i], 'repro': V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-vm.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
