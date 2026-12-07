"""Build issues-xv.json and the #162 comment from findings/xv.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xv.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, ttl = {}, {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. (.*)', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body
        ttl[int(n.group(1))] = n.group(2).replace('`', '').strip()

V = '\n\nlci version: 5b2d0a9 (Windows and WSL, same result).\n'
I = lambda k, fx, n, title=None, extra='': {'key': k, 'fx': fx, 'title': title or ttl[n], 'body': sec[n] + extra + V}

issues = [
    I('xv4-conc-group-bad', 'xv-min-concgroup', 4,
      'A concurrency group that evaluates to null, an object, or 400+ characters: GitHub fails the run; lci runs it without a group and without a gap (false green)'),
    I('xv3-run-name-eval', 'xv-min-runname', 3),
    I('xv6-literal-expr-typecheck', 'xv-min-litexpr', 6,
      'Literal expressions of the wrong value or type (timeout-minutes: ${{ \'5\' }}, cancel-timeout-minutes, permissions ${{ \'bogus\' }}, id-token: ${{ \'read\' }}) pass lci\'s load check; GitHub folds the literal at load and refuses the file',
      '\n\nRelated: #106 and #70 (same mechanism in other keys).'),
    I('xv1-perm-new-scope-expr', 'xv-min-permexpr', 1),
    I('xv5-conc-queue', 'xv-min-concqueue', 5),
    I('xv7-env-name-len', 'xv-min-envlen', 7),
]
json.dump(issues, open('issues-xv.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('xv_c162.md', 'w', encoding='utf-8').write(
    'More null, missing and empty required values, with the shared root cause. Fixture `xv-min-nullconc`.\n\n' + sec[2] + V)
for i in issues:
    print(len(i['title']), i['title'][:110])
