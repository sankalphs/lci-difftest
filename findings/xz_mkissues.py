"""Build issues-xz.json and comment files from findings/xz.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xz.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body
    elif p.startswith('Comments for existing issues'):
        com = p.split('\n', 1)[1].strip()


def repro(*fxs):
    s = '\n\n## Reproduce\n\n'
    for fx in fxs:
        s += ('```\n'
              f'git clone -b fx/{fx} https://github.com/sankalphs/lci-difftest.git p && cd p\n'
              f'git update-ref -d refs/remotes/origin/fx/{fx}\n'
              'lci run --json --os-policy strict --no-cache\n'
              '```\n\n')
    s += ('Compare the `DIFF::` lines in the step logs with the GitHub run above.\n\n'
          'Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
          'lci version: 5b2d0a9 (Windows and WSL, same result).\n')
    return s


issues = [
    {'key': 'xz1-object-filter-entries', 'fx': 'xz-min-ctxfilter', 'repro': repro('xz-min-flatten', 'xz-min-ctxfilter'),
     'title': 'Object filters on steps/needs entries: steps.*.outputs.* and needs.*.outputs.* give objects, steps.<id>.* gives the object, needs.*.result[0] indexes the array (GitHub flattens values)',
     'body': sec[1]},
    {'key': 'xz2-fromjson-depth', 'fx': 'xz-min-jsondepth', 'repro': repro('xz-min-jsondepth'),
     'title': "fromJSON accepts JSON nested deeper than 64 levels; GitHub fails with \"The reader's MaxDepth of 64 has been exceeded\" (false green)",
     'body': sec[2]},
    {'key': 'xz3-fromjson-dupkeys', 'fx': 'xz-min-dupkeys', 'repro': repro('xz-min-dupkeys'),
     'title': '(low) fromJSON with an exact duplicate key and a case-variant key: {"a":1,"A":2,"a":3} gives a=3 in lci; GitHub gives 2',
     'body': sec[3]},
    {'key': 'xz4-fromjson-bigint', 'fx': 'xz-min-bigint', 'repro': repro('xz-min-bigint'),
     'title': '(low) fromJSON integers above the 64-bit range: GitHub truncates toward zero when it makes a double; lci rounds to nearest',
     'body': sec[4]},
    {'key': 'xz5-server-side-rules', 'fx': 'xz-min-servertojson', 'repro': repro('xz-min-servertojson'),
     'title': 'Expressions that GitHub evaluates on the server (job if:, job name:, strategy.matrix, job continue-on-error) follow server rules; lci uses runner rules everywhere (toJSON escapes <, >, & on GitHub)',
     'body': sec[5] + '\n\nRelated: #229 (the same server rule for case-duplicate keys in a fromJSON matrix).'},
]
json.dump(issues, open('issues-xz.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# comments: split the "Comments for existing issues" bullets by issue number
for blk in re.split(r'^- \*\*#', com, flags=re.M)[1:]:
    num = re.match(r'(\d+)\*\*', blk).group(1)
    txt = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', blk.split('**', 1)[1])
    open(f'xz_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (XZ, lci 5b2d0a9, Windows and WSL):\n\n' + txt.lstrip(' :').strip() + '\n')
    print('comment', num)
print(len(issues), sorted(sec))
