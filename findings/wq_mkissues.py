"""Build issues-wq.json from findings/wq.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[789]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('wq.md', encoding='utf-8').read()
sec, title = {}, {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        h, body = p.split('\n', 1)
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
short = {1: "A comparison whose operand holds another comparison skips the GitHub compare rules: (1 == 1) == '+1' is false, ((1 == 1) && '_') < 'a' is true (lower-case order, expression number parsing)", 3: "(low) Object filters break object identity: contains(needs.*, needs.a), contains(steps.*, steps.s), contains(github.event.*, github.event.repository) are false; GitHub true", 2: "(low) Unicode case pairs newer than the runner tables match in lci (Go 1.27 = Unicode 17): ==, <, contains/startsWith/endsWith, property lookup, fromJSON key merge"}
fx = {1: 'wq-min-nestcmp', 2: 'wq-min-ucase', 3: 'wq-min-ident', 4: 'wq-min-rs'}
issues = []
for i in range(1, 5):
    t = short.get(i, title[i])
    issues.append({'key': f'wq{i}', 'fx': fx[i], 'repro': V, 'title': t, 'body': sec[i]})
json.dump(issues, open('issues-wq.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
