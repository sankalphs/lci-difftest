"""Build issues-yb.json and comment files from findings/yb.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yb.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
com = ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8}|478\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body
    elif p.startswith('Comments for known issues'):
        com = p.split('\n', 1)[1].strip()

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
issues = [
    {'key': 'yb1-required-with-default', 'fx': 'yb-min-reqdef', 'repro': V,
     'title': 'Reusable call: a required: true input that also has a default: can be omitted in lci; GitHub refuses the workflow (startup_failure, false green)',
     'body': sec[1]},
    {'key': 'yb2-malformed-local-uses', 'fx': 'yb-min-baduses', 'repro': V,
     'title': 'Malformed local uses: of a reusable workflow (./x.yml@ref, no ./, //, .YML, outside .github/workflows) becomes a gap with ok: true and "GitHub runs it"; GitHub refuses the file (a leading blank: GitHub runs it, lci skips)',
     'body': sec[2] + '\n\nRelated: #206 (remote reusable calls).'},
]
json.dump(issues, open('issues-yb.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

for blk in re.split(r'^- \*\*Comment on #', com, flags=re.M)[1:]:
    num = re.match(r'(\d+)', blk).group(1)
    txt = re.sub(r'\s*\n\s+', ' ', blk.split('**', 1)[1]).lstrip(' :').strip()
    open(f'yb_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YB, lci 5b2d0a9, Windows and WSL):\n\n' + txt + '\n')
    print('comment', num)
print(len(issues), sorted(sec))
