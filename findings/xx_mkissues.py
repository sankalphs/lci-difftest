"""Build issues-xx.json from findings/xx.md (lci CLI contract audit; no GitHub fixture)."""
import json
import re

text = open('xx.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, ttl = {}, {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. (.*)', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        sec[int(n.group(1))] = body
        ttl[int(n.group(1))] = n.group(2).replace('`', '').strip()

REPRO = ('\n\n## Reproduce\n\nRun the script `findings/{s}` from https://github.com/sankalphs/lci-difftest '
         '(main branch) with an lci binary on PATH, in a scratch folder outside any git work tree.\n\n'
         'Found by a contract audit of lci\'s machine interface (`lci help --json`, `lci schema`, docs/agents.md, '
         'docs/cli-contract.md) on Windows 11 and WSL Ubuntu 26.04, lci 5b2d0a9. Same result on both hosts.\n')
I = lambda k, n, script, title=None: {'key': k, 'fx': '', 'title': title or ttl[n], 'body': sec[n], 'repro': REPRO.format(s=script)}

issues = [
    I('xx1-bare-repo', 1, 'xx_bare.sh',
      'status, post and push in a bare repository exit 10 with internal.error ("a bug in lci"); init there writes AGENTS.md into the git directory'),
    I('xx5-shell-missing-code', 5, 'xx_bash_override.sh'),
    I('xx2-replay-exit-codes', 2, 'xx_replay_exit.sh'),
    I('xx3-json-budget', 3, 'xx_budget_min.sh'),
    I('xx4-json-parse-error-text', 4, 'xx_json_value.sh'),
    I('xx6-gaps-type', 6, 'xx_gaps.sh'),
    I('xx7-hints', 7, 'xx_hints.sh'),
]
json.dump(issues, open('issues-xx.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for i in issues:
    print(len(i['title']), i['title'][:110])
