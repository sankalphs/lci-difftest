"""Build issues-yl.json and comment files from findings/yl.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('yl.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, com = {}, ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
    if n:
        sec[int(n.group(1))] = body
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
issues = [
    {'key': 'yl1', 'fx': 'yl-min-bun-vfile', 'repro': V,
     'title': 'setup-bun shim fails the step for a bun-version-file that setup-bun only warns about (missing file, no version, invalid JSON) (false red)',
     'body': sec[1] + '\n\nRelated: #51 (the same kind of bug in the setup-node shim).'},
    {'key': 'yl2', 'fx': 'yl-min-bun-spec', 'repro': V,
     'title': 'setup-bun shim accepts version requests that setup-bun v2 rejects (*, ==1.4.5, ~>1.4, # comment lines, packageManager: bun@X+hash) (false green)',
     'body': sec[2]},
    {'key': 'yl3', 'fx': 'yl-min-bun-spec', 'repro': V,
     'title': '(low) setup-bun shim does not read no-cache as a YAML boolean: no-cache: maybe passes; GitHub fails',
     'body': sec[3]},
    {'key': 'yl4', 'fx': 'yl-min-bun-out', 'repro': V,
     'title': '(low) setup-bun shim: bun-download-url output is always empty, and registry-url/scope are ignored with no note (GitHub writes bunfig.toml) (two causes)',
     'body': sec[4]},
]
json.dump(issues, open('issues-yl.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for blk in re.split(r'^- \*\*#', com, flags=re.M)[1:]:
    num = re.match(r'(\d+)\*\*', blk).group(1)
    txt = re.sub(r'\s*\n\s+', ' ', blk.split('**', 1)[1]).strip()
    open(f'yl_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YL, lci 5b2d0a9):\n\n' + txt + '\n')
    print('comment', num)
print(len(issues), sorted(sec))
