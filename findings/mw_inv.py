#!/usr/bin/env python3
"""mw_inv.py [ids,...]  lci's text for each refused workflow file of ms-cat-inv: one file alone per run. Prints id, mistake, fragment with line numbers, error, hint."""
import json, os, subprocess, sys
import mw_run as M
cat = [e for e in json.load(open(M.ROOT + '/findings/ms_catalogue.json')) if e['fixture'] == 'ms-cat-inv']


def main(ids=None):
    e = M.env(); w = M.clone('ms-cat-inv', e)
    g = lambda *a: subprocess.run(['git', '-C', w] + list(a), check=True, env=e, capture_output=True, text=True).stdout
    base = g('rev-parse', 'HEAD').strip(); wd = w + '/.github/workflows/'; res = {}
    for x in cat:
        if x['github'] not in ('refused', 'failure') or ids and x['id'] not in ids.split(','): continue
        g('checkout', '-q', '-f', '-B', 'fx/ms-cat-inv', base); me = x['id'] + x.get('ext', '.yml')
        for f in os.listdir(wd):
            if f == me or os.path.isdir(wd + f) or f.startswith('_') and f in x['fragment']: continue
            os.remove(wd + f)
        g('add', '-A'); g('commit', '-q', '--amend', '--reset-author', '-m', 'one ' + x['id'])
        p = M.run(w, e, ['run', '--json', '--no-cache'], '60')
        try: d = json.loads(p.stdout)
        except ValueError: d = {'raw': p.stdout + p.stderr}
        r = d.get('result') or {}
        res[x['id']] = {'text': x['text'], 'src': open(wd + me).read(), 'exit': p.returncode, 'error': d.get('error'), 'failures': r.get('failures'), 'warnings': r.get('warnings'), 'raw': d.get('raw')}
    json.dump(res, open(M.MW + '/res/inv' + os.environ.get('TAG', '') + '.json', 'w'), indent=1)
    for k, v in res.items():
        print('=====', k, v['text'], 'exit', v['exit'])
        for i, l in enumerate(v['src'].split('\n'), 1): print(f'{i:3} {l}')
        er = v['error'] or {}
        print('  E', er.get('code'), '|', er.get('message'), '\n  H', er.get('hint'), '\n  D', json.dumps(er.get('details')))
        for f in v['failures'] or []: print('  F', f['job'], f['step'], f['code'], '|', f['error'], '| hint', f['hint'])


if __name__ == '__main__': main(*sys.argv[1:])
