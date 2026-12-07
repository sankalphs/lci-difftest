"""Build issues-xg.json from findings/xg.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xg.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL). Scripts: findings/xg_*.sh in sankalphs/lci-difftest.\n'
FX = 'xg-gate'

issues = [
    {'key': 'xg2-push-refspec-branch', 'fx': FX,
     'title': 'lci push -- origin HEAD:refs/heads/<other> plans for the current branch, not the pushed ref: workflows filtered to the destination branch never run, status green',
     'body': sec[2] + V},
    {'key': 'xg3-skip-jobs-not-gap', 'fx': FX,
     'title': 'skip_jobs (skip:config) is not a gap: a failing job listed in .lci.yml gives a green lci status with parity complete, also with --strict',
     'body': sec[3] + V},
    {'key': 'xg5-change-restore-during-run', 'fx': FX,
     'title': 'A tracked file changed and restored during lci push is not detected (tree checked only at start and end); green status, and the leg cache keeps the false pass',
     'body': sec[5] + V},
    {'key': 'xg4-skip-worktree-deleted', 'fx': FX,
     'title': 'A deleted tracked file with the skip-worktree flag (no sparse checkout) counts as a clean tree: lci run + lci post green for a commit whose CI fails',
     'body': sec[4] + V},
    {'key': 'xg6-refspec-src-moves', 'fx': FX,
     'title': 'lci push -- origin <branch>:<dst> checks <branch> == HEAD before the run but pushes it by name after: a commit made on <branch> during the run is pushed untested',
     'body': sec[6] + V},
    {'key': 'xg7-ignored-lci-yml', 'fx': FX,
     'title': '(low) accept_skips is read from a .lci.yml that git ignores (.git/info/exclude): a gap is accepted with nothing committed (ADR 0090 says the file is committed)',
     'body': sec[7] + V},
    {'key': 'xg1-event-status-text', 'fx': FX,
     'title': '(design question) lci status of a run with --event workflow_dispatch looks like a push run: green for a commit whose push workflows fail, and the description does not name the event',
     'body': sec[1] + V},
    {'key': 'xg8-shallow-clone', 'fx': FX,
     'title': '(low) In a shallow clone every isolated leg fails at checkout, so every lci push fails (fails closed)',
     'body': sec[8] + V},
]
json.dump(issues, open('issues-xg.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues), sorted(sec))
