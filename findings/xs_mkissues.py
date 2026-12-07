"""Build issues-xs.json and the #239 comment from findings/xs.md (### N. sections)."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xs.md', encoding='utf-8').read()
findings = text.split('## Findings', 1)[1].split('\n## ', 1)[0]
sec, ttl = {}, {}
for p in re.split(r'^### ', findings, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. (.*)', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body
        ttl[int(n.group(1))] = n.group(2).replace('`', '').strip()

V = '\n\nlci version: 5b2d0a9.\n'
I = lambda k, fx, n, pre='': {'key': k, 'fx': fx, 'title': pre + ttl[n], 'body': sec[n] + V}

issues = [
    I('xs3-unreadable-dir', 'xs-min-perm', 3),
    I('xs1-link-literal', 'xs-min-linkpfx', 1),
    I('xs2-win-junction-follow', 'xs-min-linkpfx', 2),
    I('xs4-bad-pattern', 'xs-min-badclass', 4),
    I('xs5-tilde', 'xs-min-tilde', 5, '(low) '),
    I('xs6-root-doublestar', 'xs-min-rootdir', 6, '(low) '),
    I('xs7-utf16', 'xs-min-astral', 7, '(low) '),
    {'key': 'xs9-10-pattern-text', 'fx': 'xs-min-trim',
     'title': '(low) hashFiles pattern text edge cases: trim set (U+FEFF, U+0085), lone CR, NUL; disguised ./.. segments ([.][.], \\.\\.) fail on GitHub, lci returns empty',
     'body': '### ' + ttl[9] + '\n\n' + sec[9] + '\n\n### ' + ttl[10] + '\n\nFixture `xs-min-dots`.\n\n' + sec[10] + V},
]
json.dump(issues, open('issues-xs.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xs_c239.md', 'w', encoding='utf-8').write(
    'Also in hashFiles on Windows. Fixtures `xs-min-winfold`, `xs-min-badclass`.\n\n' + sec[8] + V)
for i in issues:
    print(len(i['title']), i['title'][:120])
