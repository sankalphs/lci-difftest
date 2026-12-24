#!/usr/bin/env python3
"""Writes fixtures/ms-cat-* and findings/ms_catalogue.json from the entry files. Usage: ms_build.py [fixture...]"""
import json, os, re, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
import dsl, e_inv, e_main, e_state
WF = '.github/workflows/'
FX = {
 'ms-cat-inv': (e_inv.EXTRA, {}),
 'ms-cat-main': (e_main.EXTRA, e_main.CFG),
 'ms-cat-state': (e_state.EXTRA, e_state.CFG),
 'ms-cat-ctr': (e_state.CTR_EXTRA, {}),
 'ms-cat-gh': ({}, {}),
}


def limit(t):  # every job gets a time limit
    out = []
    for l in t.split('\n'):
        out.append(l)
        m = re.match(r'^(\s*(?:- )?)runs-on: ', l)
        if m and 'timeout-minutes' not in t.split('steps:')[0]:
            out.append(' ' * len(m.group(1)) + 'timeout-minutes: 5')
    return '\n'.join(out)


def build(only=None):
    import yaml
    for fx, (extra, cfg) in FX.items():
        if only and fx not in only: continue
        d = os.path.join(ROOT, 'fixtures', fx)
        files = {k: limit(v) if k.startswith(WF) else v for k, v in extra.items()}
        packs = {}
        for e in dsl.ENTRIES:
            if e['fixture'] != fx: continue
            for k, v in e['files'].items():
                files[k] = limit(v) if k.startswith(WF) else v
            if e['kind'] == 'file':
                files[WF + e['id'] + e.get('ext', '.yml')] = limit(e['fragment'])
            else:
                packs.setdefault(e['wf'], []).append(e)
        for wf, es in packs.items():
            t = 'on: push\n' + getattr(e_main, 'WFTOP', {}).get(wf, '') + 'jobs:\n'
            for e in es:
                f = '\n'.join(limit(x) for x in [e['fragment']])
                t += '  # ' + e['id'] + ': ' + e['text'] + '\n' + '\n'.join('  ' + l if l else l for l in f.rstrip('\n').split('\n')) + '\n'
            y = yaml.safe_load(t)  # a packed file must load
            for j, v in y['jobs'].items():
                assert 'uses' in v or 'timeout-minutes' in v, j
            files[WF + wf + '.yml'] = t
        for sub in ('.github', ):  # old files of an earlier build go
            for r, _, fs in os.walk(os.path.join(d, sub)):
                for f in fs: os.remove(os.path.join(r, f))
        for k, v in files.items():
            p = os.path.join(d, k); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', newline='').write(v)
        json.dump(cfg, open(os.path.join(d, 'difftest.json'), 'w'), indent=1)
        print(fx, len(files), 'files', sum(e['fixture'] == fx for e in dsl.ENTRIES), 'entries')
    json.dump([{k: v for k, v in e.items() if k != 'want'} for e in dsl.ENTRIES], open(os.path.join(ROOT, 'findings', 'ms_catalogue.json'), 'w'), indent=1, ensure_ascii=False)
    print(len(dsl.ENTRIES), 'entries')


if __name__ == '__main__':
    build(sys.argv[1:])
