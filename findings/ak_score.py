#!/usr/bin/env python3
"""Score the answers of ak_run.py/ak_solo.py. Usage: ak_score.py <folder of answers> [gh]
For each case: are file, line and message of the planted bug in the answer? complete = all that the bug has, part = some,
misleading = a `code`/`fix` that names another cause, nothing = none. With gh: also GitHub (annotations + last 30 lines of the step)."""
import glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = json.load(open(os.path.join(ROOT, 'findings', 'ak_cases.json')))
ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?')


def score(at, msg, text, anns):
    """text = lines that the reader sees; anns = [(file, line, message)]"""
    t = ANSI.sub('', text)
    have = {'message': bool(re.search(msg, t) or any(re.search(msg, a[2] or '') for a in anns))}
    if at and at[0]:
        b = os.path.basename(at[0])
        have['file'] = b in t or any(b in (a[0] or '') + (a[2] or '') for a in anns)
        if at[1]:
            ok = any(b in (a[0] or '') and a[1] == at[1] for a in anns)
            for l in t.split('\n'):
                if re.search(r'(?<![\d.])' + str(at[1]) + r'(?!\d)', l) and (b in l or re.search(r'(?i)\bline \d', l)) or re.match(rf'\s*{at[1]}\s*[|:│]', l) or re.search(rf'at .*:{at[1]}[:)]', l):
                    ok = ok or bool(re.search(rf'{re.escape(b)}\D{{0,14}}{at[1]}(?!\d)|\bline {at[1]}\b|^\s*>?\s*{at[1]}[:\s]|L{at[1]}\b', l)) or bool(re.match(rf'\s*[>❯]?\s*{at[1]}\s*[|:│]', l))
            have['line'] = ok
    elif at:
        have['line'] = bool(re.search(rf'line {at[1]}\b', t))
    n = sum(have.values())
    s = 'complete' if n == len(have) else 'part' if n else 'nothing'
    return s, [k for k, v in have.items() if not v]


def lci_text(r, cid):
    fs = [f for f in r['failures'] if f['job'].split('/')[1] == cid]
    t = '\n'.join(f['error'] + '\n' + '\n'.join(f['tail']) for f in fs)
    a = [(x.get('file'), x.get('line'), x.get('message')) for x in r.get('annotations') or [] if x['job'].split('/')[1] == cid]
    return fs, t, a


def github(fx):
    d = os.path.join(ROOT, 'out', fx)
    g = json.load(open(d + '/gh.json'))
    cache = d + '/ak_ann.json'
    ann = json.load(open(cache)) if os.path.exists(cache) else {}
    out = {}
    for k, j in g['jobs'].items():
        jid = j['url'].split('/')[-1]
        if jid not in ann:
            ann[jid] = json.loads(subprocess.run(['gh', 'api', f'repos/sankalphs/lci-difftest/check-runs/{jid}/annotations?per_page=100'], check=True, capture_output=True, text=True).stdout)
        p = d + f'/gh-{jid}.log'
        L = [TS.sub('', l) for l in open(p, encoding='utf-8', errors='replace').read().split('\n')] if os.path.exists(p) else []
        for n in [n for n, l in enumerate(L) if l.startswith('##[group]Run ')]:  # the echo of the script is no output
            while n < len(L) and not L[n].startswith('##[endgroup]'):
                L[n] = ''
                n += 1
        i = next((n for n, l in enumerate(L) if '##[error]Process completed with exit code' in l), None)
        if i is None:
            i = max([n for n, l in enumerate(L) if '##[error]' in l] or [len(L) - 1]) + 1
        out.setdefault(('chars' if '/test ' in k else k.split('/')[1].split(' ')[0]), []).append((j['conclusion'], '\n'.join(L[max(0, i - 30):i + 1]), [(a['path'], a['start_line'], a['message']) for a in ann[jid]], '\n'.join(L), k))
    json.dump(ann, open(cache, 'w'))
    return out


if __name__ == '__main__':
    base, gh = sys.argv[1], 'gh' in sys.argv[2:]
    G = {}
    tally = {}
    for c in CASES:
        fx = 'ak-' + c['group']
        p = f'{base}/{fx}/{c["id"]}.json'
        if not os.path.exists(p):
            continue
        e = json.load(open(p))
        r = e.get('result')
        row = [c['tool'], str(c['at'] and ':'.join(str(x) for x in c['at'] if x))]
        if not r:
            print(row, 'ERROR', e['error']['message'][:200])
            continue
        fs, t, a = lci_text(r, c['id'])
        s, miss = score(c['at'], c['msg'], t, a)
        if any(f['code'] or f['fix'] for f in fs):
            row.append('code=' + ','.join(sorted({f['code'] for f in fs})))
        tx = p[:-5] + '.txt'
        ts = score(c['at'], c['msg'], '\n'.join(l for l in open(tx, errors='replace').read().split('\n') if not l.startswith('failed ')), [])[0] if os.path.exists(tx) else '-'
        gs = '-'
        if gh:
            G.setdefault(fx, None)
            G[fx] = G[fx] or github(fx)
            best = [x for x in G[fx].get(c['id'], []) if x[0] in ('failure', 'cancelled')] or [('green', '', [], '', '')]
            gs = best[0][0] + '/' + score(c['at'], c['msg'], best[0][1], best[0][2])[0] + '/ann' + str(sum(1 for z in best[0][2] if score(c['at'], c['msg'], '', [z])[0] != 'nothing')) + '/log ' + score(c['at'], c['msg'], best[0][3], best[0][2])[0]
        tally[s] = tally.get(s, 0) + 1
        print(f"{fx[3:]:5} {c['id']:13} {s:9} miss={','.join(miss):18} text={ts:9} gh={gs:32} tail={sum(len(f['tail']) for f in fs):2} nf={len(fs)} ann={len(a)} omit={r.get('annotations_omitted')},{r['failures_omitted']} {' '.join(row[2:])}")
    print(tally)
