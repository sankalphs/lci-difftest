"""Build issues-xd.json and comments from findings/xd.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xd.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL).\n'

issues = [
    {'key': 'xd1-compare-assoc', 'fx': 'xd-min-cmpchain',
     'title': 'Expressions: comparison operators are right-associative and share one precedence level (1 < 2 < 3 is false, if: 3 > 2 > 1 runs); GitHub uses left associativity and two levels',
     'body': sec[1] + V},
    {'key': 'xd2-hashfiles-operand', 'fx': 'xd-min-hfoperand',
     'title': "Expressions: an operand that contains the text hashFiles (even in a string) skips lci's GitHub-compat rewrites: act's compare and coercion are used ('_' < 'a', '.5' == 0.5, '(2)' == 2, 1e+21, array compare fails)",
     'body': sec[2] + V},
    {'key': 'xd45-paren-filter-runtime-parse', 'fx': 'xd-min-parenfilter',
     'title': '(low) Expressions: (X.*.name)[1] indexes the whole array (GitHub: per item, []); 0x100000000 and format(\'{0}\', 1,) refuse the whole file (GitHub fails only that step)',
     'body': '## Index after a parenthesized filter\n\n' + sec[4] + '\n\n## Runtime parse errors refused at load\n\n' + sec[5] + V},
]
json.dump(issues, open('issues-xd.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xd_c65.md', 'w', encoding='utf-8').write(
    'Related key-order case (low, ADR 0117 limitation): fromJSON objects.\n\n' + sec[3] + V)
open('xd_c82.md', 'w', encoding='utf-8').write(
    'More literals: GitHub evaluates `Infinity`, `-Infinity` and `NaN` in expressions; lci 5b2d0a9 refuses them '
    '(fixture `xd-fuzz1` / `xd-load1` in sankalphs/lci-difftest, see findings/xd.md "Known issues seen again").\n')
print(len(issues), sorted(sec))
