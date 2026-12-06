"""Build issues-zp.json from findings/zp.md (sections are reused as issue bodies)."""
import json
import re

text = open('zp.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    m = re.match(r'(\d+)\. ', p)
    if m:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        # drop the orchestrator-only line
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        sec[int(m.group(1))] = body

V = ('\n\nlci version: 5b2d0a9 (Windows and WSL). The test secrets and variables (`ZP_*`, dummy values) were deleted '
     'from sankalphs/lci-difftest after the runs; to rerun on GitHub, set them again with the values shown above.\n')

issues = [
    {'key': 'zp1-call-secret-map-empty', 'fx': 'zp-min-call-secret-map',
     'title': 'Reusable workflow call: secrets: {token: ${{ secrets.X }}} gives the called workflow an empty secret (mapping applied twice); literal values and secrets: inherit work',
     'body': sec[1] + V},
    {'key': 'zp2-mask-trim', 'fx': 'zp-min-mask-trim',
     'title': 'Secret masks are not trimmed: a padded secret, an indented line of a multi-line secret, or ::add-mask:: with trailing blanks leaks to the log and to needs.*.outputs',
     'body': sec[2] + V},
    {'key': 'zp3-call-secret-mask', 'fx': 'zp-min-call-secret-mask',
     'title': 'Secrets that a reusable-workflow call passes (literal or expression) are not masked in the called jobs, and job outputs that hold them still pass',
     'body': sec[3] + '\n\nRelated: the issue for `secrets: {token: ${{ secrets.X }}}` giving an empty secret (same call path); fix both together.' + V},
    {'key': 'zp5-unref-secret-output', 'fx': 'zp-min-unref-secret',
     'title': '(low) A job output that equals a secret the job does not read is dropped by lci; GitHub passes it (lci masks every secret in every job)',
     'body': sec[5] + V},
]
json.dump(issues, open('issues-zp.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('zp_c99.md', 'w', encoding='utf-8').write(
    'Two more runner warnings that lci does not make (lci 5b2d0a9, Windows and WSL):\n\n' + sec[4] + '\n')
print(len(issues), [len(i['body']) for i in issues])
