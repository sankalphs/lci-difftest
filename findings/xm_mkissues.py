"""Build issues-xm.json and comments (#159, #171, #47, #46, #158) from findings/xm.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xm.md', encoding='utf-8').read()
link = lambda s: re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
api = ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    body = p.split('\n', 1)[1].strip().rstrip('-').strip()
    body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
    if n:
        sec[int(n.group(1))] = link(body)
    elif p.startswith('API evidence'):
        api = '\n\n### API evidence for "did not run"\n\n' + link(body)

V = '\n\nlci version: 5b2d0a9 (Windows and WSL, same result). Compared with `lci plan --json`.\n'

issues = [
    {'key': 'xm7-doublestar-boundary', 'fx': 'xm-min-ds',
     'title': 'Filter patterns: **/ needs a / boundary in lci; on GitHub it does not (**/b1.txt matches r/xb1.txt, k/**/ matches k/a.txt): lci skips workflows that GitHub runs',
     'body': sec[7] + V},
    {'key': 'xm1-null-filter', 'fx': 'xm-min-null',
     'title': 'A null filter value (branches: ~, paths: ~, tags: ~, ...) is refused by lci; GitHub reads it as no filter',
     'body': sec[1] + '\n\nNote: Sathvikar01/lci#553 made null an error. The empty-list part extends #159.' + V},
    {'key': 'xm2-regex-escapes', 'fx': 'xm-min-pat',
     'title': 'Filter patterns: \\d, \\D, \\w, \\x31 are regex escapes on GitHub; lci reads them as literal letters and skips workflows GitHub runs',
     'body': sec[2] + '\n\nRelated: #171 (other escapes and refused patterns).' + V},
    {'key': 'xm3-number-pattern', 'fx': 'xm-min-pat',
     'title': '(low) A plain YAML number as a filter pattern (paths: [1.10], [0x10], [1e3], [010]) is changed to its number text; GitHub matches the source text',
     'body': sec[3] + V},
    {'key': 'xm8-1000-commits', 'fx': 'xm-min-many',
     'title': '(low) A push of more than 1000 commits: lci runs every path-filtered workflow; GitHub still applies the path filters',
     'body': sec[8] + '\n\nNote: the rule came from the GitHub docs via Sathvikar01/lci#183; the runs show GitHub does not apply it.' + api + V},
]
json.dump(issues, open('issues-xm.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
w = lambda f, s: open(f, 'w', encoding='utf-8').write(s + V)
w('xm_c159.md', 'Also: `tags: []`, `tags-ignore: []`, `paths: []`, `branches-ignore: []` match nothing in lci; GitHub runs them. Full section (the null part is a new issue):\n\n' + sec[1])
w('xm_c171.md', 'More patterns GitHub refuses. Fixture `xm-min-bad`.\n\n' + sec[4])
w('xm_c47.md', 'Also for `paths` and `tags`. Fixture `xm-min-bad`.\n\n' + sec[5] + api)
w('xm_c46.md', 'Also `!` in `tags-ignore`. Fixture `xm-min-bad`.\n\n' + sec[5] + api)
w('xm_c158.md', 'Also `types:` under `on.push`. Fixture `xm-min-null`.\n\n' + sec[6] + api)
print(len(issues), sorted(sec), len(api))
