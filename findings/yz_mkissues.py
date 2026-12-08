"""Build issues-yz.json and comment files (#34, #59) from findings/yz.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[78]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('yz.md', encoding='utf-8').read()
sec, title, com = {}, {}, ''
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    if n:
        title[int(n.group(1))] = h[len(n.group(0)):].strip()
        sec[int(n.group(1))] = link(body.strip())
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
t1 = title[1] if len(title[1]) <= 200 else (
    'Job if:, continue-on-error, runs-on, name, strategy.matrix and step name: see github.job and github.workspace; GitHub evaluates them as null (job if: can flip)')
issues = [
    {'key': 'yz1', 'fx': 'yz-min-srvjob', 'repro': V, 'title': t1, 'body': sec[1]},
    {'key': 'yz2', 'fx': 'yz-min-ctxloc', 'repro': V, 'title': title[2], 'body': sec[2]},
]
json.dump(issues, open('issues-yz.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
# Comment blocks keep their markdown (tables, code); only drop the "**#N** (...):" lead-in.
blocks = re.split(r'^- \*\*(?=#\d+)', com, flags=re.M)[1:]
for b in blocks:
    num = re.match(r'#(\d+)', b).group(1)
    body = b.split('**', 1)[1]
    body = re.sub(r'^\s*\([^)]*\)\s*:?\s*', '', body)
    body = re.sub(r'^- Fork \(Sathvikar01/lci\).*', '', body, flags=re.M | re.S)  # drop fork-search note
    body = re.sub(r'^  ', '', body, flags=re.M)
    open(f'yz_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YZ, lci 5b2d0a9, Windows and WSL): ' + body.strip() + '\n')
    print('comment', num)
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
