#!/usr/bin/env python3
"""Fixtures ml-exec1 (steps in a job container: env, file commands, working-directory, shell, PATH) and ml-act1 (docker steps and actions)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
PY = 'python:3.12-alpine'
ENVSHOW = '''
import json,os
print("DIFF::%s="+json.dumps({k:v for k,v in sorted(os.environ.items()) if k.startswith("V_") or k in %s},ensure_ascii=False))
'''
VALS = {'q': 'a"b', 'sq': "a'b", 'qq': '"q"', 'bs': 'x\\', 'bsq': 'x\\"', 'bsm': 'a\\\\"b\\', 'dol': '$HOME', 'dolb': '${HOME}', 'tick': '`id`', 'sp': 'a b', 'lead': ' lead',
        'trail': 'trail ', 'eq': 'k=v=w', 'dash': '-x', 'shell': 'a,b;c&d|e>f', 'nl': 'l1\nl2', 'nlend': 'l1\n', 'tab': 't\tt', 'uni': 'größe 日本 😀', 'crlf': 'a\r\nb', 'esc': '\\n',
        'empty': '', 'num': 1.50, 'bool': True, 'null': None, 'xbool': '${{ 1 == 1 }}', 'xnull': '${{ null }}', 'xnum': '${{ 1.0 }}', 'xhex': '${{ 0x10 }}', 'long': 'y' * 9000, 'pct': '%0A %HOME%', 'glob': '*'}
NAMES = {'a.b': '1', 'a-b': '2', 'a b': '3', '1a': '4', 'ä': '5', '-e': '6', 'x=y': '7', 'a"b': '8', "a'c": '9', 'a\\': '10', 'a$b': '11', 'low': '12', 'a,b': '13', 'a:b': '14', '#h': '15', 'a\tb': '16'}


def show(key, extra='()'):
    return {'shell': 'python3 {0}', 'run': (ENVSHOW % (key, extra)).strip()}


def st(i, d, **k):
    s = {'id': i, 'continue-on-error': True, 'if': 'always()'}
    s.update(d); s.update(k)
    return s


def outcomes(ids):
    return {'if': 'always()', 'run': '\n'.join('echo "DIFF::oc_%s=${{ steps.%s.outcome }}"' % (i, i) for i in ids)}


def job(ctr, steps, **k):
    ids = [s['id'] for s in steps if 'id' in s]
    j = {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5}
    if ctr: j['container'] = ctr
    j.update(k)
    j['steps'] = steps + ([outcomes(ids)] if ids else [])
    return j


venv = {'V_' + k: v for k, v in VALS.items()}
names = 'dict.fromkeys(%s)' % json.dumps([k for k in NAMES] + ['FOO'])
DK = {'dhost': {'DOCKER_HOST': 'tcp://127.0.0.1:1'}, 'dctx': {'DOCKER_CONTEXT': 'nope'}, 'dapi': {'DOCKER_API_VERSION': '1.99'}, 'dapi2': {'DOCKER_API_VERSION': 'x'},
      'dtls': {'DOCKER_TLS_VERIFY': '1'}, 'dcert': {'DOCKER_CERT_PATH': '/nope'}, 'dcfg': {'DOCKER_CONFIG': '/nope'}, 'dplat': {'DOCKER_DEFAULT_PLATFORM': 'linux/arm64'},
      'dhdr': {'DOCKER_CUSTOM_HEADERS': 'x'}, 'dpath': {'PATH': '/nope'}, 'dpath2': {'PATH': '/nope:/usr/local/bin:/bin'}, 'dhome': {'HOME': '/nope'}, 'dpre': {'LD_PRELOAD': '/nope.so'},
      'dprox': {'HTTP_PROXY': 'http://127.0.0.1:1', 'HTTPS_PROXY': 'http://127.0.0.1:1', 'ALL_PROXY': 'x'}, 'dgod': {'GODEBUG': 'x', 'GOMAXPROCS': '0'}, 'dotel': {'OTEL_EXPORTER_OTLP_ENDPOINT': 'nope', 'DOCKER_CLI_OTEL_EXPORTER_OTLP_ENDPOINT': '::'},
      'dempty': {'DOCKER_HOST': ''}, 'dhostunix': {'DOCKER_HOST': 'unix:///var/run/docker.sock'}, 'dlower': {'docker_host': 'tcp://127.0.0.1:1'}, 'dbuildkit': {'DOCKER_BUILDKIT': '0'}, 'dtmp': {'TMPDIR': '/nope'}}
WDS = {'plain': 'sub', 'dot': './sub', 'slash': 'sub/', 'abs': '/tmp', 'tilde': '~', 'dollar': '$HOME', 'sq': "a'b", 'dq': 'a"b', 'bs': 'a\\b', 'tab': 'c\td', 'uni': 'größe', 'dash': '-x', 'dash2': '-w', 'trail': 'sub ', 'lead': ' sub',
       'missing': 'nosuch', 'up': 'sub/..', 'dqs': '"sub"', 'lnk': 'lnk', 'ws': '${{ github.workspace }}/sub', 'tmp': '${{ runner.temp }}', 'cur': '.', 'nl': 'sub\n', 'dbl': 'sub//', 'bsend': 'e\\', 'dol': 'a$b', 'file': 'f', 'wsenv': '${{ env.GITHUB_WORKSPACE }}/sub', 'num': 7, 'opts': 'sub -e V_INJ=1', 'user': 'sub -u 1:1', 'eq': 'k=v', 'comma': 'k,v', 'braces': '{0}'}
SHELLS = {'py': 'python3 {0}', 'q': 'sh "{0}"', 'sq': "sh '{0}'", 'args': 'sh {0} a "b c" d\\ e', 'empty': 'sh {0} "" x', 'env': 'env A=1 sh {0}', 'tab': 'sh\t{0}', 'lead': ' sh {0}', 'qprog': '"sh" {0}', 'abs': '/bin/sh {0}',
          'rel': './tools/run {0}', 'rel2': 'tools/run {0}', 'twice': 'sh {0} {0}', 'c': 'sh -c "cat {0}; echo $0"', 'dol': 'sh {0} $HOME', 'br': 'sh {0} {{x}}', 'cat': 'cat {0}', 'bb': 'busybox sh {0}', 'miss': 'perl {0}', 'bash': 'bash', 'sh': 'sh',
          'trail': 'sh {0} ', 'nl': 'sh {0} a\nb', 'x': 'sh -x {0}', 'comma': 'sh {0} a,b;c', 'uni': 'sh {0} größe', 'dash': 'sh -- {0}', 'plus': 'sh {0}x', 'bsq': 'sh {0} a\\"b', 'user': 'python3 -X utf8 {0}', 'python': 'python', 'pwsh': 'pwsh', 'envq': 'env "A=1 2" sh {0}'}


def shrun(k):
    if k in ('py', 'user', 'python'): return 'import sys;print("DIFF::sh_%s="+repr(sys.argv[1:]))' % k
    if k == 'cat' or k == 'c': return 'DIFF::sh_%s=text' % k
    return 'echo "DIFF::sh_%s=$#[${A-}]"; i=0; for a in "$@"; do i=$((i+1)); case "$a" in *.sh*|/__w/_temp*) a=script;; esac; echo "DIFF::sh_%s_$i=[$a]"; done' % (k, k)


co = {'uses': 'actions/checkout@v5'}
mk = {'run': '''mkdir -p sub "a'b" 'a"b' 'a\\b' "$(printf 'c\\td')" größe ./-x ./-w 'sub ' ' sub' 'e\\' 'a$b' 7 k=v k,v '{0}' '~' '$HOME' '"sub"' tools; ln -s sub lnk; : > f
printf '#!/bin/sh\\nexec sh "$@"\\n' > tools/run; chmod +x tools/run'''}
CASES = '''ws="$PWD"; '''


def exec1():
    jobs = {}
    e = [st('env', show('env'), env=venv), st('envn', show('envn', names), env=NAMES)]
    e.append(show('job', '("JV","JE","JQ")'))
    # GITHUB_ENV
    e.append(st('w', {'run': '\n'.join(['printf \'%s\\n\' \'G_Q=a"b\' "G_SQ=a\'b" \'G_BS=x\\\' \'G_DOL=$HOME\' \'G_SP= a b \' \'G_EMPTY=\' \'G_EQ=k=v\' \'G_UNI=größe\' >> "$GITHUB_ENV"',
                                             'printf \'G_ML<<E\\nl1\\n"l2\\\\\\n\\nE\\n\' >> "$GITHUB_ENV"', 'printf \'a b=1\\na.b=2\\n-e=3\\n\' >> "$GITHUB_ENV"'])}))
    e.append(st('g', {'shell': 'python3 {0}', 'run': 'import json,os\nprint("DIFF::genv="+json.dumps({k:v for k,v in sorted(os.environ.items()) if k[:2]=="G_" or k in ("a b","a.b","-e")},ensure_ascii=False))'}))
    jobs['env'] = job(PY, e, env={'JV': '${{ github.workspace }}/x', 'JE': '', 'JQ': '"'})
    # docker client variables, step level
    ds = []
    for k, v in DK.items():
        ds.append(st(k, {'run': 'echo "DIFF::%s=ran"' % k}, env=v))
    ds.append(st('genv', {'run': 'echo DOCKER_HOST=tcp://127.0.0.1:1 >> "$GITHUB_ENV"'}))
    ds.append(st('genv2', {'run': 'echo "DIFF::genv2=ran"'}))
    jobs['cli'] = job('alpine:3.20', ds)
    jobs['clijob'] = job('alpine:3.20', [{'run': 'echo "DIFF::a=$DOCKER_HOST"'}], env={'DOCKER_HOST': 'tcp://docker:2375'})
    jobs['clictr'] = job({'image': 'alpine:3.20', 'env': {'DOCKER_HOST': 'tcp://docker:2375', 'DOCKER_API_VERSION': 'x'}}, [{'run': 'echo "DIFF::a=$DOCKER_HOST"'}])
    jobs['clihost'] = job(None, [st('s', {'uses': 'docker://alpine:3.20', 'with': {'args': 'echo DIFF::s=ran'}})], env={'DOCKER_HOST': 'tcp://docker:2375'})
    # working-directory
    wd = [mk]
    for k, v in WDS.items():
        wd.append(st('wd_' + k, {'working-directory': v, 'run': 'case "$PWD" in "$GITHUB_WORKSPACE"*) p="W${PWD#"$GITHUB_WORKSPACE"}";; "$RUNNER_TEMP"*) p=T;; *) p="$PWD";; esac; echo "DIFF::wd_%s=[$p] ${V_INJ-} $(id -u)"' % k}))
    jobs['wd'] = job('alpine:3.20', wd)
    sh = [mk]
    for k, v in SHELLS.items():
        sh.append(st('sh_' + k, {'shell': v, 'run': shrun(k)}))
    jobs['sh'] = job(PY, sh)
    # PATH
    ps = [{'run': '''i=0; for d in 'p a' 'p$HOME' "p'q" 'größe' 'p,=;' rel; do i=$((i+1)); mkdir -p "$PWD/$d"; printf '#!/bin/sh\\necho ok\\n' > "$PWD/$d/t$i"; chmod +x "$PWD/$d/t$i"; [ $i = 6 ] && echo "$d" >> "$GITHUB_PATH" || echo "$PWD/$d" >> "$GITHUB_PATH"; done'''},
          st('p', {'run': 'for i in 1 2 3 4 5 6; do echo "DIFF::t$i=$(t$i 2>/dev/null)"; done; echo "DIFF::path=$(echo "$PATH" | sed "s#$GITHUB_WORKSPACE#W#g")"'}),
          st('pwd', {'working-directory': 'p a', 'run': 'echo no'}),
          st('p2', {'env': {'PATH': '/usr/local/bin:/bin:/usr/bin'}, 'run': 'echo "DIFF::p2=$(t1 2>/dev/null)"'})]
    jobs['path'] = job('alpine:3.20', ps)
    for k, d in {'pathq': 'p"q', 'pathbs': 'pb\\', 'pathtilde': '~/bin', 'pathdol': '$HOME/bin', 'pathcolon': 'p:q', 'pathblank': '   ', 'pathtrail': '/opt/x ', 'pathdup': '/opt/x\n/opt/x', 'pathq2': '"/opt/x y"', 'pathtab': '/opt/a\tb'}.items():
        jobs[k] = job('alpine:3.20', [{'env': {'D': d}, 'run': 'printf "%s\\n" "$D" >> "$GITHUB_PATH"'}, st('p', {'run': 'echo "DIFF::path=[$PATH]"'})])
    write('ml-exec1', {'.github/workflows/w.yml': wf(jobs)})


if __name__ == '__main__':
    exec1()
