#!/usr/bin/env python3
"""Damage one file of the lci state at a time (empty, zeros, cut in half, garbage), then check the next runs.

Usage: lb_damage.py <worker> <mode: default|isolate> <topic,topic> [max files per topic]   results: $LB/dmg-<worker>.jsonl
Read-only commands (status, logs, trace, cache info, tools list) run before the next lci run.
"""
import json, os, random, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lb_crash as C


def files(w, d):
    out = []
    for base in (os.path.join(d, '.git', 'lci'), os.path.join(w.dir, 'tmp'), os.path.join(w.dir, 'actions'), os.path.join(d, 'node_modules')):
        for r, ds, fs in os.walk(base):
            for f in fs:
                p = os.path.join(r, f)
                if os.path.realpath(p).startswith(w.dir) and not os.path.islink(p) and os.path.getsize(p) > 0:
                    out.append(p)
    return out


def kind(p, d, w):
    q = p.replace(d, 'R').replace(w.dir, 'W')
    q = re.sub(r'[0-9a-f]{40,64}', 'SHA', q)
    q = re.sub(r'\d{8}T\d{6}Z-[0-9a-f]{4}', 'RUN', q)
    q = re.sub(r'[0-9a-f]{16,38}', 'HEX', q)
    q = re.sub(r'objects/[0-9a-f]{2}/', 'objects/XX/', q)
    q = re.sub(r'entry-\d+', 'entry-N', q)
    q = re.sub(r'dist/n\d+', 'dist/nN', q)
    q = re.sub(r'(node_modules/)(?!\.).*', r'\1...', q)
    return re.sub(r'files/.*', 'files/...', q)


def main():
    name, mode, topics = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
    w = C.Worker(name)
    a = ['--isolate'] if mode == 'isolate' else []
    out = open(os.path.join(C.LB, f'dmg-{name}.jsonl'), 'a')
    for t in topics:
        base = os.path.join(w.dir, 'base')
        for k in ('r', 'tmp'):
            shutil.rmtree(os.path.join(w.dir, k), ignore_errors=True)
            os.makedirs(os.path.join(w.dir, k))
        d = w.clone(t)
        w.lci(d, 'run', '--json', *a)
        shutil.rmtree(base, ignore_errors=True)
        os.makedirs(base)
        for k in ('r', 'tmp', 'actions'):
            shutil.copytree(os.path.join(w.dir, k), os.path.join(base, k), symlinks=True)
        seen = {}
        for p in sorted(files(w, d)):
            seen.setdefault(kind(p, d, w), p)
        todo = [(k, p, m) for k, p in seen.items() for m in ('empty', 'zeros', 'half', 'garbage')]
        for k, p, m in todo:
            for x in ('r', 'tmp', 'actions'):
                shutil.rmtree(os.path.join(w.dir, x))
                shutil.copytree(os.path.join(base, x), os.path.join(w.dir, x), symlinks=True)
            b = open(p, 'rb').read()
            os.chmod(p, 0o644)
            open(p, 'wb').write({'empty': b'', 'zeros': bytes(len(b)), 'half': b[:len(b) // 2], 'garbage': b'\xff{[' + b[3:][::-1]}[m])
            rec = {'topic': t, 'mode': mode, 'kind': k, 'how': m, 'cmd': [], 'bad': []}
            job = next(iter(C.expected(t, 'g'))).split('/')[1].split(' ')[0]
            for c in (['status', '--local'], ['logs', job], ['trace'], ['cache', 'info']):
                rc, o, e = w.lci(d, *c)
                if rc or C.BADTXT.search(o + e):
                    rec['cmd'].append([c, rc, (o[-200:] + e[-250:]).replace(w.dir, 'W')])
            for n in (1, 2):
                rc, o, e = w.lci(d, 'run', '--json', *a, *(['--no-cache'] if n == 2 else []))
                jobs, err = C.got(o)
                x = C.compare(C.expected(t, 'g'), jobs, err)
                if x or rc:
                    rec['bad'].append([n, rc, [y.replace(w.dir, 'W') for y in x], e[-200:]])
            out.write(json.dumps(rec) + '\n')
            out.flush()


main()
