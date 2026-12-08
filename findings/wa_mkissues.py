"""Build issues-wa.json and comment files (#34, #66) from findings/wa.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(4[78]\d{9})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
text = open('wa.md', encoding='utf-8').read()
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
    'Matrix reusable call: a called job if: on an input whose with: reads strategy.job-index/job-total is decided at plan time; the job is skipped for every leg')
issues = [{'key': 'wa1', 'fx': 'wa-min-stratwith', 'repro': V, 'title': t1,
           'body': sec[1] + '\n\nSecond fixture: `wa-min-stratwith2` (job-total).'}]
json.dump(issues, open('issues-wa.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for b in re.split(r'^- \*\*', com, flags=re.M)[1:]:
    m = re.match(r'#(\d+)', b)
    if not m:
        continue
    rest = re.sub(r'^[\s*]*(\([^)]*\))?[\s:]*', '', b.split('**', 1)[1])
    open(f'wa_c{m.group(1)}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (WA, lci 5b2d0a9, Windows and WSL): ' + link(fix(rest)) + '\n')
    print('comment', m.group(1))
print(len(t1), re.findall(r'(?<![\w/])#\d+', issues[0]['body']))
