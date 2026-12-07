"""Build issues-xl.json and the #99 comment from findings/xl.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xl.md', encoding='utf-8').read()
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
    {'key': 'xl1-empty-with-key', 'fx': 'xl-min-emptykey',
     'title': 'An empty-string key in step with:, action.yml inputs: or a composite step with: passes in lci; GitHub refuses the file or fails the step (false green)',
     'body': sec[1] + '\n\nSecond fixture: `xl-min-emptykey2`. Related: #162 (other empty values).' + V},
    {'key': 'xl2-inputs-lowercase', 'fx': 'xl-min-inputcase',
     'title': '(low) inputs context keys are lower-cased in toJSON(inputs); GitHub keeps the case of the with: key or the declared name. The "Unexpected input(s)" warning text also differs',
     'body': sec[2] + V},
    {'key': 'xl3-composite-output-novalue', 'fx': 'xl-min-outnoval',
     'title': '(low) A composite output declared without value: is set to ""; GitHub leaves the key out',
     'body': sec[3] + V},
    {'key': 'xl5-absolute-main', 'fx': 'xl-min-absmain',
     'title': '(low) An absolute runs.main is joined under the action directory and the step fails; GitHub runs the absolute path',
     'body': sec[5] + V},
    {'key': 'xl4-using-case', 'fx': 'xl-min-usingcase',
     'title': '(low) runs.using is case-insensitive in lci; GitHub on Linux fails using: Node24 (node path built with the original case)',
     'body': sec[4] + V},
]
json.dump(issues, open('issues-xl.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xl_c99.md', 'w', encoding='utf-8').write(
    'Also missing for local actions: the input `deprecationMessage` warning and the `pre` warnings. Fixture `xl-min-deprmsg`.\n\n' + sec[6] + V)
print(len(issues), sorted(sec))
