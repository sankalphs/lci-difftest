"""Build issues-xy.json from findings/xy.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xy.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body


def steps(fx):
    return ('Steps to reproduce:\n\n```\n'
            f'git clone -b fx/{fx} https://github.com/sankalphs/lci-difftest.git p && cd p\n'
            f'git update-ref -d refs/remotes/origin/fx/{fx}\n'
            'lci run --json --os-policy strict --no-cache\n'
            'lci logs\n```')


for k, fx in ((2, 'xy-min-streambom'), (3, 'xy-min-badutf8-cmd')):
    sec[k] = re.sub(r'Steps to reproduce: as in finding 1, with branch `fx/[\w-]+`\.', steps(fx), sec[k])
    assert 'as in finding 1' not in sec[k], k

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9 (Windows and WSL, same result).\n')

issues = [
    {'key': 'xy1-shared-pipe', 'fx': 'xy-min-sharedpipe', 'repro': V,
     'title': 'stdout and stderr share one pipe: a partial line on one stream joins a workflow command on the other, so lci drops ::set-output, ::error and ::add-mask:: (the unmasked value goes into the log)',
     'body': sec[1]},
    {'key': 'xy2-stream-bom', 'fx': 'xy-min-streambom', 'repro': V,
     'title': "A byte order mark at the start of a step's stdout/stderr is kept raw; GitHub drops a UTF-8 BOM and decodes UTF-16/32, so lci loses the first workflow command",
     'body': sec[2]},
    {'key': 'xy3-stream-bad-utf8', 'fx': 'xy-min-badutf8-cmd', 'repro': V,
     'title': '(low) Invalid UTF-8 in stdout workflow commands stays raw; GitHub replaces it with U+FFFD (set-output values differ, add-mask does not match) (stdout side of #122)',
     'body': sec[3]},
]
json.dump(issues, open('issues-xy.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
