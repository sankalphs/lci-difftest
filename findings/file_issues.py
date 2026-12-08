#!/usr/bin/env python3
"""File findings as issues on sankalphs/lci. Usage: file_issues.py <issues.json>
issues.json: [{"key": "...", "title": "...", "body": "..."}]. Records numbers in filed.json."""
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILED = os.path.join(HERE, 'filed.json')
REPRO = ('\n\n## Reproduce\n\n'
         '1. `git clone -b fx/{fx} https://github.com/sankalphs/lci-difftest && cd lci-difftest`\n'
         '2. `lci run --json --os-policy strict --no-cache`\n'
         '3. Compare the job names, conclusions and `DIFF::` lines in the step logs with the GitHub run above.\n\n'
         'Or, with the harness on the `main` branch of that repository: `python harness/difftest.py all {fx}`.\n\n'
         'Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
         'lci `0.0.0-dev+1bd0c06` (main `bfbcbe4`).\n')

filed = json.load(open(FILED)) if os.path.exists(FILED) else {}
for it in json.load(open(sys.argv[1], encoding='utf-8')):
    if it['key'] in filed:
        print('skip', it['key'], filed[it['key']]); continue
    body = it['body'] + (it['repro'] if 'repro' in it else REPRO.format(fx=it['fx']))
    # "Sathvikar01 #N" / "Sathvikar01#N" would link to sankalphs/lci#N; point it at the other repo.
    body = re.sub(r'Sathvikar01(?:/lci)? ?#(\d+)', r'Sathvikar01/lci#\1', body)
    with tempfile.NamedTemporaryFile('w', delete=False, suffix='.md', encoding='utf-8') as f:
        f.write(body)
    url = subprocess.run(['gh', 'issue', 'create', '-R', 'sankalphs/lci', '--title', it['title'], '--label', it.get('label', 'bug'),
                          '--body-file', f.name], check=True, capture_output=True, text=True).stdout.strip()
    os.unlink(f.name)
    filed[it['key']] = url
    json.dump(filed, open(FILED, 'w'), indent=1)
    print(it['key'], url)
