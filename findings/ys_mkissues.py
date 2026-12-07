"""Build issues-ys.json and comment files from findings/ys.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
link = lambda s: re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', s)
text = open('ys.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, com = {}, ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    body = link(body.strip())
    if n:
        sec[int(n.group(1))] = body
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
blks = {re.match(r'#(\d+)', b).group(1): b for b in re.split(r'^- \*\*', com, flags=re.M)[1:]}
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
b58 = re.sub(r'^\(closed\) ','', fix(blks['58'].split('**', 1)[1].lstrip(' :')))

issues = [
    {'key': 'ys1', 'fx': 'ys-min-deeppost', 'repro': V,
     'title': "(low) Posts of node actions in a composite nested 2+ levels deep: GitHub evaluates post-if and with: in the outermost composite's scope; lci uses the innermost one",
     'body': sec[1] + '\n\nSecond fixture: `ys-min-deeppost3`.'},
    {'key': 'ys2', 'fx': 'ys-min-prepost', 'repro': V,
     'title': 'Repository node action with pre inside a remote composite: pre runs, but its post does not run when the main step is skipped; GitHub runs the post',
     'body': sec[2] + '\n\nFirst seen in `ys-rpre2`.'},
    {'key': 'ys3', 'fx': 'ys-min-nestpost', 'repro': V,
     'title': "(low) Posts in nested composite actions: lci runs them in reverse main-step order; GitHub runs a nested composite's posts before the outer composite's own posts",
     'body': sec[3] + '\n\nRelated: #199 (post order with pre hooks).'},
    {'key': 'ys4', 'fx': 'ys-rem1', 'repro': V,
     'title': "(low) Remote composite run: step: GITHUB_ACTION_REPOSITORY and GITHUB_ACTION_REF are unset in lci; GitHub sets them to ''",
     'body': b58 + '\n\nSame family as #58 (closed; it was about other variables that GitHub sets to empty). '
             'A script with `set -u` fails in lci only.'},
]
json.dump(issues, open('issues-ys.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for num, key in (('162', '162'), ('199', '199'), ('233', '233')):
    open(f'ys_c{num}.md', 'w', encoding='utf-8').write(
        'More evidence from differential testing (YS, lci 5b2d0a9, Windows and WSL): '
        + re.sub(r'^[\s:/*#\d]+', '', fix(blks[key].split('**', 1)[1])) + '\n')
    print('comment', num)
print(len(issues), sorted(sec))
