"""Build issues-ym.json and comment files from findings/ym.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('ym.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec, com = {}, ''
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    h, body = p.split('\n', 1)
    body = re.sub(r'(?<![\w/\[])(47[78]\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body.strip())
    if n:
        sec[int(n.group(1))] = body
    elif h.startswith('Comment candidates'):
        com = body

V = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
     'lci version: 5b2d0a9.\n')
issues = [
    {'key': 'ym1', 'fx': 'ym-min-badmatcher', 'repro': V,
     'title': '::add-matcher:: with a missing or invalid matcher file (bad JSON, bad regex, loop on one pattern, no message/owner) passes in lci; GitHub fails the step ("Unable to process command") (false green)',
     'body': sec[1] + '\n\nRelated: #96 (problem matchers are not applied).'},
    {'key': 'ym2', 'fx': 'ym-min-annpath', 'repro': V,
     'title': "(low) Annotation file under the workspace: lci cleans the path (./, .., //, trailing /); GitHub only cuts the workspace prefix as text, and on Windows turns \\ into /",
     'body': sec[2]},
    {'key': 'ym3', 'fx': 'ym-min-annmask', 'repro': V,
     'title': 'A masked value inside annotation properties changes the annotation in lci: the line is dropped, file/title are masked, a mask over , splits the properties; GitHub parses first and masks only the message',
     'body': sec[3]},
    {'key': 'ym4', 'fx': 'ym-min-compcap', 'repro': V,
     'title': '(low) Annotations of a composite action: GitHub keeps 10 per level for the whole composite step; lci keeps 10 per inner step',
     'body': sec[4] + '\n\nRelated: #203.'},
    {'key': 'ym5', 'fx': 'ym-min-unseccase', 'repro': V,
     'title': '(low, Windows) ACTIONS_ALLOW_UNSECURE_COMMANDS in another key case enables set-env on GitHub Windows; lci refuses',
     'body': sec[5]},
]
json.dump(issues, open('issues-ym.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

blks = re.split(r'^- #', com, flags=re.M)[1:]
c96 = [b for b in blks if b.startswith('96 (more')][0]
c99 = [b for b in blks if b.startswith('99')][0]
fix = lambda s: re.sub(r'\s*\n\s+', ' ', s).strip()
open('ym_c96.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (YM, lci 5b2d0a9, Windows and WSL): '
    + fix(c96.split(':', 1)[1].split('):', 1)[-1] if False else c96.split(' ', 1)[1]) + '\n\nAlso: #355 (invalid matcher files pass in lci; GitHub fails the step).\n')
open('ym_c99.md', 'w', encoding='utf-8').write(
    'More evidence from differential testing (YM, lci 5b2d0a9, Windows and WSL): ' + fix(c99.split(':', 1)[1]) + '\n')
print(len(issues), sorted(sec))
