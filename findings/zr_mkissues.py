"""Build issues-zr.json and the #162 comment from findings/zr.md."""
import json
import re

text = open('zr.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'F(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL).\n'

issues = [
    {'key': 'zr2-needs-unsupported-no-gap', 'fx': 'zr-min-needsgap',
     'title': 'A job skipped as skip:needs-unsupported gets no gap: after the unsupported (container/services) job\'s gap is accepted, lci push posts green while the dependent job never ran',
     'body': sec[2] + V},
    {'key': 'zr1-container-on-windows', 'fx': 'zr-min-ctrwin',
     'title': 'container, services and docker:// on a windows-latest job: GitHub always fails the job; lci lists an acceptable gap (no job/OS in the gap id) and the docker-step job is green',
     'body': sec[1] + V},
    {'key': 'zr4-matrix-image', 'fx': 'zr-min-ctrmatrix',
     'title': '(low) Container or service image from the matrix: lci marks the whole job unsupported; GitHub runs the leg with an empty image on the host',
     'body': sec[4] + V},
]
json.dump(issues, open('issues-zr.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
open('zr_c162.md', 'w', encoding='utf-8').write(
    'The services form of `container: {}` also passes (not in the list above):\n\n' + sec[3] + V)
print(len(issues), sorted(sec))
