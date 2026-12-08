"""Build issues-yu.json and comment files (#134, #309) from findings/yu.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[78]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
text = open('yu.md', encoding='utf-8').read()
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
short1 = 'A legacy ##[command] in a line over 64 KiB is lost when ##[name is cut at the 64 KiB point: set-output sets nothing, add-mask masks nothing'
issues = [
    {'key': 'yu1', 'fx': 'yu-min-legacy', 'repro': V, 'title': short1 if len(title[1]) > 200 else title[1],
     'body': sec[1] + '\n\nSecond fixture: `yu-min-cut2`. Same code as the next issue (`internal/runner/output.go`, `pendingCommand` and the 64 KiB flush in `Write`).'},
    {'key': 'yu2', 'fx': 'yu-min-cut', 'repro': V, 'title': title[2],
     'body': sec[2] + '\n\nSame code as the `##[command]` issue filed with it (`internal/runner/output.go`).'},
]
json.dump(issues, open('issues-yu.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for b in re.split(r'^- \*\*', com, flags=re.M)[1:]:
    m = re.match(r'#(\d+)', b)
    if not m:
        continue
    rest = re.sub(r'^[\s*]*(\([^)]*\))?[\s:]*', '', b.split('**', 1)[1])
    open(f'yu_c{m.group(1)}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YU, lci 5b2d0a9, Windows and WSL): ' + link(fix(rest)) + '\n')
    print('comment', m.group(1))
for it in issues:
    print(it['key'], len(it['title']), re.findall(r'(?<![\w/])#\d+', it['body']))
