"""Build issues-xj.json and the #97 comment from findings/xj.md."""
import json
import re

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
text = open('xj.md', encoding='utf-8').read()
parts = re.split(r'^## ', text, flags=re.M)
sec = {}
for p in parts[1:]:
    n = re.match(r'(\d+)\. ', p)
    if n:
        body = p.split('\n', 1)[1].strip().rstrip('-').strip()
        body = re.sub(r'^- Worth an issue:.*\n?', '', body, flags=re.M).strip()
        body = re.sub(r'(?<![\w/\[])(477\d{8})(?!\d)', lambda mm: f'[{mm.group(1)}]({R}{mm.group(1)})', body)
        sec[int(n.group(1))] = body

V = '\n\nlci version: 5b2d0a9 (Windows and WSL, same result).\n'

issues = [
    {'key': 'xj1-stop-commands-steps', 'fx': 'xj-min-stop-steps',
     'title': '::stop-commands:: state carries into the next steps in lci; on GitHub every step starts with commands on',
     'body': sec[1] + '\n\nNote: this contradicts the assumption in ADR 0033 and the change for Sathvikar01/lci#596; the GitHub runs above show the per-step behavior.' + V},
    {'key': 'xj9-job-output-object', 'fx': 'xj-min-jobobj',
     'title': 'A job output that evaluates to an object or array: GitHub fails the job, lci passes and gives the JSON text',
     'body': sec[9] + V},
    {'key': 'xj2-lone-cr', 'fx': 'xj-min-cr',
     'title': 'A lone carriage return ends a line on GitHub but not in lci: commands after a progress bar are lost, values keep \\r, masks and annotations differ',
     'body': sec[2] + V},
    {'key': 'xj7-late-output', 'fx': 'xj-min-late',
     'title': 'Output written by a child after the step process exits: GitHub reads it for about 5 s, lci for 2 s (output and commands lost)',
     'body': sec[7] + '\n\nMore fixtures: `xj-min-late2` (matches), `xj-min-late3`.' + V},
    {'key': 'xj3-prop-double-eq', 'fx': 'xj-min-propeq',
     'title': '(low) Command properties key==value: GitHub reads name==x as x, lci as =x',
     'body': sec[3] + V},
    {'key': 'xj4-unicode-fold', 'fx': 'xj-min-fold',
     'title': '(low) Unicode case folding: lci treats Kelvin sign, long s, capital sharp s, Angstrom sign as k, s, ss/sharp s, a-ring; GitHub OrdinalIgnoreCase does not (output names, command names, stop tokens)',
     'body': sec[4] + V},
    {'key': 'xj5-mask-adjacent', 'fx': 'xj-min-maskadj',
     'title': '(low) Adjacent mask matches: GitHub writes one ***, lci writes one *** per match',
     'body': sec[5] + V},
    {'key': 'xj8-echo-bogus', 'fx': 'xj-min-echo2',
     'title': '(low) ::echo:: with a value other than on/off fails the step on GitHub; lci ignores it',
     'body': sec[8] + V},
    {'key': 'xj6-big-command', 'fx': 'xj-min-bigcmd',
     'title': '(low, design) ::set-output (or any held command) longer than 1 MiB is dropped in lci; GitHub sets it',
     'body': sec[6] + '\n\nNote: ADR 0033 documents the 1 MiB limit; GitHub has no such limit here.' + V},
    {'key': 'xj10-summary-dir', 'fx': 'xj-min-sumdir',
     'title': '(low) GITHUB_STEP_SUMMARY replaced by a directory: lci fails the step, GitHub ignores it',
     'body': sec[10] + V},
    {'key': 'xj11-annotation-int32', 'fx': 'xj-min-annline',
     'title': '(low) Annotation line numbers above int32: GitHub drops the line property, lci keeps it',
     'body': sec[11] + V},
]
json.dump(issues, open('issues-xj.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
c97 = re.search(r'^- Refused stop tokens.*?(?=^- `::add-mask)', text, flags=re.M | re.S).group(0)
open('xj_c97.md', 'w', encoding='utf-8').write(
    'Every runner command name behaves the same as a stop token, not only empty and pause-logging. Fixture `xj-fuzz1`.\n\n'
    + c97.replace('This is #97 (which names empty and\n  pause-logging); worth a comment on #97 that every command name behaves the same. ', '') + V)
print(len(issues), sorted(sec))
