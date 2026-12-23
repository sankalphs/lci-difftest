#!/usr/bin/env python3
"""Sequences that change the source repository between runs: pv_seq.py [case...]  (env as pv_tool.py)"""
import os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pv_tool as T  # noqa: E402


def wf(body, depth=1):
    return ('on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n        with: {fetch-depth: %s}\n'
            '      - shell: bash {0}\n        run: |\n' % depth) + ''.join('          ' + l + '\n' for l in body.strip().split('\n'))


def show(lab, r, **kw):
    for s in (True, False):
        p, o = r.run(slots=s, **kw)
        print('  %-28s slots=%-5s exit=%s out=%s' % (lab, s, p.returncode, o.strip().replace('\n', ' | ')[:400]))
        if p.returncode:
            print('      ', T.steps(p)[:900].replace('\n', '\n       '))


Q = 'exec >"$PV_OUT" 2>&1\n'
LOG = Q + 'git rev-parse --is-shallow-repository; git log --format=%s | head -5; git status --porcelain; cat a.txt'


def prune(depth=0):
    r = T.Repo('pv-seq-prune%s' % depth); r.commit({**T.BASE, '.github/workflows/w.yml': wf(LOG, depth)}); r.commit({'a.txt': 'l1\n'})
    show('first', r)
    r.write({'a.txt': 'l2\n'}); r.g('commit', '-qa', '--amend', '-m', 'amended'); show('amended', r)
    r.write({'a.txt': 'l3\n'}); r.g('commit', '-qa', '--amend', '-m', 'amended2'); r.g('reflog', 'expire', '--expire=now', '--all'); r.g('gc', '-q', '--prune=now')
    show('amended + gc --prune=now', r); show('again', r)
    r.commit({'a.txt': 'l4\n'}); show('next commit', r)


def reclone(depth=0):
    r = T.Repo('pv-seq-reclone%s' % depth); r.commit({**T.BASE, '.github/workflows/w.yml': wf(LOG, depth)}); r.commit({'a.txt': 'l1\n'}, 'pushed')
    b = r.d + '.git'; shutil.rmtree(b, ignore_errors=True); subprocess.run(['git', 'clone', '-q', '--bare', r.d, b], check=True)
    r.commit({'a.txt': 'l2\n'}, 'unpushed'); show('first', r)
    shutil.rmtree(r.d); subprocess.run(['git', 'clone', '-q', b, r.d], check=True); r.g('remote', 'set-url', 'origin', 'https://github.com/sankalphs/lci-difftest.git')
    r.commit({'a.txt': 'l3\n'}, 'new'); show('cloned again', r); show('again', r)


def partial(depth=0):
    r = T.Repo('pv-seq-partial%s' % depth); r.commit({**T.BASE, '.github/workflows/w.yml': wf(LOG, depth)}); r.commit({'a.txt': 'l1\n'}); r.commit({'a.txt': 'l2\n'})
    b = r.d + '.git'; shutil.rmtree(b, ignore_errors=True); subprocess.run(['git', 'clone', '-q', '--bare', r.d, b], check=True)
    subprocess.run(['git', '-C', b, 'config', 'uploadpack.allowFilter', 'true'], check=True)
    shutil.rmtree(r.d); subprocess.run(['git', 'clone', '-q', '--filter=blob:none', 'file://' + b, r.d], check=True)
    print('  missing objects:', r.g('rev-list', '--objects', '--all', '--missing=print').count('?'))
    show('partial clone', r); r.commit({'a.txt': 'l3\n'}); show('commit', r)


def shallowfetch():
    r = T.Repo('pv-seq-shallowfetch')
    r.commit({**T.BASE, '.github/workflows/w.yml': wf(Q + 'echo "shallow=$(git rev-parse --is-shallow-repository) commits=$(git rev-list --count HEAD)"; cat .git/shallow; git fetch -q --no-tags --depth=1 origin fx/ut-lib 2>&1 || git fetch -q --no-tags --depth=1 origin main; echo "after=$(git rev-parse --is-shallow-repository)"', 0)})
    r.commit({'a.txt': 'l1\n'}); show('run 1', r); r.commit({'a.txt': 'l2\n'}); show('run 2', r); show('run 3', r)


def linked(depth=1):
    r = T.Repo('pv-seq-main%s' % depth); r.commit({**T.BASE, '.github/workflows/w.yml': wf(LOG, depth)}); r.commit({'a.txt': 'l1\n'})
    d = r.d; w = os.path.join(r.env['DIFFTEST_WORK'], 'pv linked wt%s' % depth); shutil.rmtree(w, ignore_errors=True); r.g('worktree', 'prune')
    r.g('worktree', 'add', '-q', '-f', '-B', 'feat', w); r.d = w
    show('linked wt', r); r.commit({'a.txt': 'l2\n'}); show('commit', r); r.write({'a.txt': 'dirty\n', 'new.txt': 'n\n'}); show('dirty', r)
    r.g('checkout', '-q', '-f'); r.g('clean', '-qfd'); show('clean again', r)
    r.g('reflog', 'expire', '--expire=now', '--all'); r.write({'a.txt': 'l4\n'}); r.g('commit', '-qa', '--amend', '-m', 'am'); r.g('gc', '-q', '--prune=now'); show('amend+gc', r)


def dirty(depth=1):
    r = T.Repo('pv-seq dirty%s' % depth); r.commit({**T.BASE, '.github/workflows/w.yml': wf(LOG + '; ls; cat sub/c.txt; git ls-files -s | sha1sum; stat -c %a run.sh', depth)}); r.commit({'a.txt': 'l1\n'})
    show('clean', r); r.write({'a.txt': 'dirty\n', 'new.txt': 'n\n', 'sub/c.txt': None, 'build/x': '1'}); os.chmod(r.d + '/run.sh', 0o755); show('dirty', r); show('dirty again', r)
    r.g('checkout', '-q', '-f'); r.g('clean', '-qfd'); show('clean again', r); r.g('mv', 'a.txt', 'A.txt'); show('staged rename', r); r.g('commit', '-qm', 'mv'); show('committed', r)
    os.remove(r.d + '/b.txt'); r.write({'b.txt/x': 'dir\n'}); show('file to dir dirty', r); r.g('add', '-A'); r.g('commit', '-qm', 'dir'); show('file to dir', r)
    shutil.rmtree(r.d + '/b.txt'); os.symlink('sub', r.d + '/b.txt'); r.g('add', '-A'); r.g('commit', '-qm', 'link'); show('dir to link', r)
    shutil.rmtree(r.d + '/sub'); os.symlink('nowhere', r.d + '/sub'); r.g('add', '-A'); r.g('commit', '-qm', 'sublink'); show('sub to link', r)
    os.remove(r.d + '/sub'); r.write({'sub/c.txt': 'back\n'}); r.g('add', '-A'); r.g('commit', '-qm', 'back'); show('link to sub', r)


def partial_new(depth=1, flt='blob:none'):
    r = T.Repo('pv-seq-pn%s%s' % (depth, flt[0])); r.commit({**T.BASE, '.github/workflows/w.yml': wf(LOG, depth)}); r.commit({'a.txt': 'l1\n'}); r.commit({'a.txt': 'l2\n'})
    b = r.d + '.git'; shutil.rmtree(b, ignore_errors=True); subprocess.run(['git', 'clone', '-q', '--bare', r.d, b], check=True)
    subprocess.run(['git', '-C', b, 'config', 'uploadpack.allowFilter', 'true'], check=True)
    shutil.rmtree(r.d); subprocess.run(['git', 'clone', '-q', '--filter=' + flt, 'file://' + b, r.d], check=True)
    r.commit({'a.txt': 'l3\n'}); show('first run, commit not pushed', r); r.commit({'a.txt': 'l4\n'}); show('next', r)
    r.g('push', '-q', 'origin', 'main'); show('pushed', r)


def remote(r, name):  # a local bare repository that stands for GitHub (url.insteadOf in the private HOME)
    b = r.d + '.git'; shutil.rmtree(b, ignore_errors=True); subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', b], check=True)
    for h in (r.env['HOME'], r.env['HOME'] + '0'):
        subprocess.run(['git', 'config', '--file', h + '/.gitconfig', 'url.file://' + b + '.insteadOf', 'https://github.com/pvtest/' + name], check=True)
    r.g('remote', 'set-url', 'origin', 'https://github.com/pvtest/' + name)


def unshallow(cmd='git fetch --prune --unshallow', depth=1):
    r = T.Repo('pv-seq-unshallow'); remote(r, 'unshallow')
    r.commit({**T.BASE, '.github/workflows/w.yml': wf(Q + 'cat .git/shallow; ' + cmd + '; echo "rc=$?"; git rev-list --count HEAD', depth)}); r.commit({'a.txt': 'l1\n'})
    r.g('push', '-q', '-u', 'origin', 'main'); show('c2, pushed', r)
    r.commit({'a.txt': 'l2\n'}); show('c3, not pushed', r); r.g('push', '-q'); show('c3, pushed', r); r.commit({'a.txt': 'l3\n'}); r.g('push', '-q'); show('c4, pushed', r)


C = {'unshallow': unshallow, 'unshallow2': lambda: unshallow(depth=2), 'deepen': lambda: unshallow('git fetch --deepen=1'), 'fetchmain': lambda: unshallow('git fetch origin main; git fetch --depth=2 origin main; git fetch --tags'), 'pn1': partial_new, 'pn0': lambda: partial_new(0), 'pnt1': lambda: partial_new(1, 'tree:0'), 'pnt0': lambda: partial_new(0, 'tree:0'), 'prune0': prune, 'prune1': lambda: prune(1), 'reclone0': reclone, 'reclone1': lambda: reclone(1), 'partial0': partial, 'partial1': lambda: partial(1),
     'shallowfetch': shallowfetch, 'linked1': linked, 'linked0': lambda: linked(0), 'dirty1': dirty, 'dirty0': lambda: dirty(0)}
if __name__ == '__main__':
    for n in sys.argv[1:] or C:
        print('####', n, flush=True)
        try:
            C[n]()
        except subprocess.CalledProcessError as e:
            print('  ERROR', e, (e.stderr or '')[-300:])
