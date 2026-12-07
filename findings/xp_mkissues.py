"""Build issues-xp.json and comments (#182, #109, #111) from findings/xp.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xp.md', encoding='utf-8').read()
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
    {'key': 'xp1-dispatch-yaml11', 'fx': 'xp-min-dispdef',
     'title': 'workflow_dispatch input defaults and choice options: GitHub reads plain scalars with YAML 1.1 rules (017 -> 15, 1_000 -> 1000, ON -> true, 1:30 -> 5400); lci uses YAML 1.2 canonical text and refuses/accepts other choice options',
     'body': sec[1] + '\n\nRelated: #111 (boolean defaults yes/off), #109 (number inputs).' + V},
    {'key': 'xp3-called-inputs-dispatch', 'fx': 'xp-min-callin',
     'title': '(low) A called workflow under a dispatched caller: GitHub inputs also holds the caller dispatch inputs (declared call inputs win); lci gives only the declared inputs',
     'body': sec[3] + '\n\nSecond fixture: `xp-min-callname`.' + V},
]
json.dump(issues, open('issues-xp.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
w = lambda f, s: open(f, 'w', encoding='utf-8').write(s + V)
w('xp_c182.md', 'More data: a dispatch input passed to a reusable workflow under another input name is lost with no error. Fixture `xp-min-callname`.\n\n' + sec[2])
w('xp_c109.md', 'Consequences seen with dispatch runs: two false greens and one false red. Fixture `xp-min-tmo`.\n\n' + sec[4])
w('xp_c111.md', 'Also quoted typed defaults. Fixture `xp-min-boolsp`. The plain-scalar YAML 1.1 part is a new issue (see the cross-reference).\n\n' + sec[5])
print(len(issues), sorted(sec))
