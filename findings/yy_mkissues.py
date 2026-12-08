"""Build issues-yy.json (finding 2) and comment files (#254 from finding 1, #144, #391-#393) from findings/yy.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[78]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
text = open('yy.md', encoding='utf-8').read()
sec, title, com = {}, {}, ''
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    if n:
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 against GitHub-hosted runners). lci version: 5b2d0a9.\n')
issues = [{'key': 'yy2', 'fx': 'yy-min-cmdline', 'repro': V, 'title': title[2], 'body': sec[2]}]
json.dump(issues, open('issues-yy.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

H = 'More evidence from differential testing (YY, lci 5b2d0a9, Windows): '
open('yy_c254.md', 'w', encoding='utf-8').write(
    H + 'the same rule for `shell: pwsh`. ' + title[1] + '\n\n' + sec[1] + '\n')
for b in re.split(r'^- \*\*', com, flags=re.M)[1:]:
    m = re.match(r'#(\d+)', b)
    if m and m.group(1) == '144':
        rest = re.sub(r'^[\s*]*(\([^)]*\))?[\s:]*', '', b.split('**', 1)[1])
        open('yy_c144.md', 'w', encoding='utf-8').write(H + fix(rest) + '\n')
L = {'391': 'yx-min-coenull', '392': 'yx-min-iferrrt', '393': 'yx-min-notsuccess'}
for num, fx in L.items():
    open(f'yy_c{num}.md', 'w', encoding='utf-8').write(
        f'Linux check (WSL Ubuntu 26.04, lci 5b2d0a9): `{fx}` gives the same diffs on Linux as on Windows. '
        'The bug does not depend on the OS. Run with `python findings/yx_tool.py wsl ' + fx + '` in sankalphs/lci-difftest.\n')
print(issues[0]['title'][:100], re.findall(r'(?<![\w/])#\d+', issues[0]['body']))
