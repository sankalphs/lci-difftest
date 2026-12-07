"""Build issues-xi.json and comments (#162, #80, #204, #78) from findings/xi.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xi.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL, same result).\n'

issues = [
    {'key': 'xi1-pattern-match', 'fx': 'xi-min-mx-partial',
     'title': 'Matrix include/exclude match object and array values as patterns on GitHub (key subset, case-insensitive keys, array prefix, {} and [] match all); lci needs equal values',
     'body': sec[1] + V},
    {'key': 'xi2-splice', 'fx': 'xi-min-mx-splice',
     'title': 'An expression in a matrix sequence that gives an array is spliced into the sequence on GitHub; lci keeps one nested value, and refuses it in include/exclude (exit 2)',
     'body': sec[2] + V},
    {'key': 'xi3-keyword-case', 'fx': 'xi-min-mx-keyword',
     'title': 'Include / Exclude / INCLUDE (not lowercase) are plain matrix keys on GitHub; lci takes them as the include/exclude keywords',
     'body': sec[3] + '\n\nNote: this reverses Sathvikar01/lci#637, which had no GitHub run as evidence.' + V},
    {'key': 'xi6-fromjson-dupkey', 'fx': 'xi-min-mx-dupkey',
     'title': '(low) A fromJSON matrix with two keys that differ only in case: GitHub keeps the first value, lci keeps the last',
     'body': sec[6] + V},
]
json.dump(issues, open('issues-xi.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xi_c162.md', 'w', encoding='utf-8').write(
    'Also `exclude: [{}]` (YAML or fromJSON), and fromJSON `include: [{}]`. Fixture `xi-min-mx-emptyfilter`.\n\n' + sec[4] + V)
open('xi_c80.md', 'w', encoding='utf-8').write(
    'Also the key order in the name of a leg that include adds. Fixture `xi-min-mx-incname`.\n\n' + sec[5] + V)
open('xi_c204.md', 'w', encoding='utf-8').write(
    'Also a name that is only one string literal. Fixture `xi-min-mx-namelit`.\n\n' + sec[7] + V)
open('xi_c78.md', 'w', encoding='utf-8').write(
    'New data: `exclude: {a: false}` also removes a leg with `a: 0` on GitHub '
    '(fixture xi-fuzz2, case q035, run ' + R + '47740014654): GitHub runs 5 legs, lci runs 6.' + V)
print(len(issues), sorted(sec))
