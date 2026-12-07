"""Build issues-yn.json and comment files from findings/yn.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yn.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, head, com = {}, {}, ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
    if n:
        k = int(n.group(1))
        sec[k] = body
        head[k] = h[len(n.group(0)):].replace('`', '').strip()
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
fx = {1: 'yn-min-emptybool', 2: 'yn-min-emptybool', 3: 'yn-min-arch', 4: 'yn-min-bom', 5: 'yn-min-py-tv',
      6: 'yn-min-py-tilde', 7: 'yn-min-go-vfile', 8: 'yn-min-node-vfile', 9: 'yn-min-black', 10: 'yn-min-black',
      11: 'yn-min-black'}
low = {2, 4, 8, 10, 11}
extra = {1: '\n\nRelated: #262 (empty values).', 2: '\n\nRelated: #353 (setup-bun no-cache).', 9: '\n\nRelated: #52.'}
issues = []
for k in sorted(sec):
    t = head[k]
    if k == 9:
        t = '(Windows) ' + t
    if k in low:
        t = '(low) ' + t
    issues.append({'key': f'yn{k}', 'fx': fx[k], 'repro': V, 'title': t[:250], 'body': sec[k] + extra.get(k, '')})
json.dump(issues, open('issues-yn.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

blks = re.split(r'^- \*\*', com, flags=re.M)[1:]
fix = lambda s: s.strip()
c55 = [b for b in blks if b.startswith('#55')][0]
c50 = [b for b in blks if b.startswith('#50')][0]
others = [b for b in blks if not b.startswith('#5')]
open('yn_c55.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (YN, lci 5b2d0a9):\n\n- ' + fix(c55.split('**', 1)[1].lstrip(' :'))
    + '\n\nSame class (a "not checked" note in lci, a failed step on GitHub):\n\n'
    + '\n'.join('- **' + fix(b) for b in others) + '\n')
open('yn_c50.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (YN, lci 5b2d0a9): ' + fix(c50.split('**', 1)[1].lstrip(' :')) + '\n')
for i in issues:
    print(i['key'], len(i['title']), i['title'][:90])
