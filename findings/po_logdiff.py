#!/usr/bin/env python3
"""Compare the step log lines of GitHub and lci, job by job (after harness/linux_host.py all <fixture>).

Usage: python3 findings/po_logdiff.py <fixture>...
Paths, times, hashes and durations are normalized; lines are compared as a multiset per job.
"""
import collections, glob, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?')
ANSI = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')
SUB = [(re.compile(p), r) for p, r in [
    (r'/home/runner/work/_temp', 'TEMP'), (r'/home/runner/work/([\w.-]+)/\1', 'WS'), (r'/home/runner', 'HOME'),
    (r'\d+\.\d+( ?)(ms|s|seconds?|sec)\b', r'N\1\2'), (r'\b\d+ (wallclock secs|ms|seconds?)', r'N \1'),
    (r'\b[0-9a-f]{12,64}\b', 'HEX'), (r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d[.\d]*(Z| [+-]\d{4})?', 'TIME'), (r'\d+\.\d+', 'F')]]


NOISE = re.compile(r"^(Current runner|Secret source|Cache mode|Prepare |Getting action|Download action|Complete job name|\(node:|\(Use `node|Cleaning up orphan|Post job cleanup|##\[(end)?group\]|##\[(start|end)-action|##\[warning\]Node.js|Deleting the contents|Initialized empty|From https|Working directory is|Switched to a new|branch '| \* \[new ref|HEX$|http\.https|checkout: |##\[notice\]persist-|\[command\]|hint:|Syncing|git |Evaluate and set|Set output|Picked up |Artifact |SHA256|Finalizing|Finished upl|Beginning up|Uploaded by|With the prov|Root dir|Starting downl|Redirecting|Preparing to down|- .*Expected Dig|Total of|Download artifact|Found \d|Downloading single|Filtering art|downloaded |stored |Received |Cache (Size|restored|hit|saved)|Sent |\(cd |'\S+/git'|Adding rep|Temporarily|Runner|##\[error\]Process completed)")


def norm(s):
    s = ANSI.sub('', TS.sub('', s.rstrip('\r\n')))
    for p, r in SUB:
        s = p.sub(r, s)
    return s.rstrip()


def main():
    for n in sys.argv[1:]:
        d = os.path.join(HERE, 'out', n)
        g, l = json.load(open(d + '/gh.json')), json.load(open(d + '/linux.json'))
        run = sorted(glob.glob(l['work'] + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)[-1]
        res, rdir = json.load(open(run)), os.path.dirname(run)
        logs = {}
        for job in res['jobs']:
            for leg in job.get('legs') or []:
                t = []
                for st in leg.get('steps') or []:
                    p = os.path.join(rdir, st.get('log') or '-')
                    if os.path.isfile(p):
                        t += open(p, encoding='utf-8', errors='replace').read().split('\n')
                logs[job['key'].split('/')[0] + '/' + leg.get('name', job['id'])] = t
        for k, j in sorted(g['jobs'].items()):
            p = d + '/gh-' + j['url'].split('/')[-1] + '.log'
            if not os.path.exists(p) or k not in logs:
                print('?', k)
                continue
            keep, grp = [], False
            for s in open(p, encoding='utf-8', errors='replace'):
                s = TS.sub('', s.rstrip('\r\n'))
                if s.startswith('##[group]Run ') or s.startswith('##[group]Runner') or s.startswith('##[group]Operating') or s.startswith('##[group]GITHUB_TOKEN'):
                    grp = True
                if not grp:
                    keep.append(s)
                if s == '##[endgroup]':
                    grp = False
            a = collections.Counter(x for x in map(norm, keep) if x and not NOISE.match(x))
            tmp = re.compile(r'/tmp/claude[^\s"\']*?/_temp|' + re.escape(l['work']) + r'/\.git/lci/[^\s"\']*?/temp')
            slot = re.compile(r'/tmp/lci-slots/[0-9a-f]+/w/[^\s/"\']+')
            b = collections.Counter(x for x in map(norm, (slot.sub('WS', tmp.sub('TEMP', x)).replace(l['work'], 'WS') for x in logs[k])) if x and not NOISE.match(x))
            print('==', n, k)
            for x, c in (a - b).items():
                print('  G', c, x[:220])
            for x, c in (b - a).items():
                print('  L', c, x[:220])


main()
