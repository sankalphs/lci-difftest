"""Build issues-zl.json from findings/zl.md (sections are reused as issue bodies)."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('zl.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    m = re.match(r'(\d+)\. ', p)
    if m:
        body = p.split('\n', 1)[1].strip()
        body = body.rstrip('-').strip()
        sec[int(m.group(1))] = body


def tail(fx):
    return (f'\n\nlci version: 5b2d0a9 (Windows and WSL).\n\n'
            f'**This fixture is a commit graph, not a single push.** Publish it with '
            f'`python findings/zl_gen.py` then `python harness/zl_pub.py all {fx}` '
            f'(from the lci-difftest checkout), then read `out/{fx}/report.md`. '
            f'A workflow file that GitHub refuses makes a failed run with no jobs; '
            f'the harness does not list it as a diff, so check `gh.json` `runs`.\n')


issues = [
    {'key': 'zl1-force-push-base', 'fx': 'zl-force2',
     'title': 'paths on a forced push: lci diffs the old tip against the new tip; GitHub diffs from the merge base (files only the old tip changed do not count)',
     'body': sec[1] + tail('zl-force2')},
    {'key': 'zl2-head-file', 'fx': 'zl-min-headfile',
     'title': "A root file or directory named HEAD (on Windows also head/) empties github.event.head_commit and makes new-branch paths filters unknown (git: ambiguous argument 'HEAD')",
     'body': sec[2] + tail('zl-min-headfile')},
    {'key': 'zl3-newbranch-known-commit', 'fx': 'zl-newsame',
     'title': 'New branch pushed at a commit another remote branch already has: lci runs every paths-filtered workflow as unknown; GitHub runs none',
     'body': sec[3] + tail('zl-newsame')},
    {'key': 'zl45-invalid-patterns', 'fx': 'zl-min-cls',
     'title': 'paths patterns GitHub refuses ([!ab], non-ASCII in [..], [z-a], [], [\\]c], unterminated [, c??, trailing \\) run or skip in lci without an error; \\a matches a',
     'body': '## Refused patterns\n\n' + sec[4] + '\n\n## Backslash before an ordinary character (low)\n\n' + sec[5] + tail('zl-min-cls')},
    {'key': 'zl6-newbranch-two-lines', 'fx': 'zl-newml2',
     'title': '(low) New branch with two lines of new commits: lci paths diff base depends on commit dates; GitHub uses the deeper base',
     'body': sec[6] + tail('zl-newml2')},
]
json.dump(issues, open('issues-zl.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), [len(i['body']) for i in issues])
