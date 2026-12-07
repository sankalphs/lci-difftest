"""Build issues-yv.json from findings/yv.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yv.md', encoding='utf-8').read()
sec = {}
for p in re.split(r'^## ', text, flags=re.M)[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip()
        sec[int(n.group(1))] = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)

V = ('\n\n## Repro\n\nThe fixtures need an uncommitted change on top of the pushed branch. In a clone of '
     '[sankalphs/lci-difftest](https://github.com/sankalphs/lci-difftest) (main): '
     '`python findings/yv_pub.py all {fx}` (the setup is in `fixtures/{fx}/yv.json`; it makes the working-tree change and '
     'runs `lci run --isolate --json`).\n\n'
     'Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
issues = [
    {'key': 'yv1', 'fx': 'yv-min-subbump', 'repro': V.format(fx='yv-min-subbump'),
     'title': '--isolate: an uncommitted submodule change (moved, added or removed gitlink) is not applied; the leg tests HEAD\'s submodule with no note (false red and false green)',
     'body': sec[1] + '\n\nOther fixtures: `yv-min-subback` (false green), `yv-min-subadd` (new submodule), `yv-dirty2` (removed). '
             'Related but different: Sathvikar01/lci#854, Sathvikar01/lci#915, Sathvikar01/lci#306.'},
    {'key': 'yv2', 'fx': 'yv-min-attr', 'repro': V.format(fx='yv-min-attr'),
     'title': '--isolate: an uncommitted .gitattributes change is applied only to files whose content also changed; other files keep HEAD\'s line endings',
     'body': sec[2]},
]
json.dump(issues, open('issues-yv.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
