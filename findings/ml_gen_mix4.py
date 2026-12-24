#!/usr/bin/env python3
"""Fixture ml-mix4: runner variables that a workflow sets itself, in container steps and docker steps; annotations per image; posts of nested actions; volumes shared with a service."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
from ml_gen_exec import st, job, co
A, D, P, G = 'alpine:3.20', 'debian:12-slim', 'python:3.12-alpine', 'alpine/git:v2.49.1'
OV = {'HOME': '/myhome', 'CI': 'false', 'GITHUB_ACTIONS': 'no', 'GITHUB_REF': 'myref', 'GITHUB_REF_NAME': 'myname', 'RUNNER_TEMP': '/mytemp', 'RUNNER_OS': 'MyOS', 'GITHUB_JOB': 'myjob', 'GITHUB_WORKSPACE': '/myws', 'path': 'p', 'PWD': '/x', 'HOSTNAME': 'hh', 'TERM': 'tt', 'PYTHON_VERSION': '9', 'GITHUB_OUTPUT': '/dev/null', 'GITHUB_TOKEN': 'dummy', 'INPUT_ARGS': 'zz', 'GITHUB_ACTION': 'aa', 'TMPDIR': '/tt', 'USER': 'uu', 'LANG': 'C.UTF-8', 'RUNNER_TOOL_CACHE': '/tc', 'GITHUB_ACTION_PATH': '/ap', 'GITHUB_EVENT_NAME': 'ev'}
show = '#!/bin/sh\nfor k in %s; do eval "v=\\${$k-unset}"; case "$v" in *_runner_file_commands*|*file_commands*) v=file;; /tmp/claude*|/home/runner/work/_temp*) v=hosttemp;; esac; echo "DIFF::$1_$k=$v"; done\n' % ' '.join(OV)
F = {'show.sh': show,
     'dk/action.yml': json.dumps({'name': 'd', 'description': 'd', 'runs': {'using': 'docker', 'image': 'docker://' + P, 'entrypoint': 'sh', 'args': ['/github/workspace/show.sh', 'dk'], 'env': {k: v + '2' for k, v in OV.items() if k not in ('INPUT_ARGS',)}}}),
     'js/action.yml': json.dumps({'name': 'j', 'description': 'd', 'runs': {'using': 'node24', 'main': 'm.js', 'post': 'm.js'}}),
     'js/m.js': "const fs=require('fs');const e=process.env;const p=e.STATE_a?'jspost':'js';for(const k of %s)fs.appendFileSync(1,'DIFF::'+p+'_'+k+'='+(e[k]===undefined?'unset':/_runner_file_commands/.test(e[k])?'file':/^\\/(tmp\\/claude|home\\/runner\\/work\\/_temp)/.test(e[k])?'hosttemp':e[k])+'\\n');if(!e.STATE_a&&e.GITHUB_STATE)fs.appendFileSync(e.GITHUB_STATE,'a=1\\n');" % json.dumps(list(OV)),
     'src/a.c': '1\n2\n3\n4\n5\n6\n', 'm.json': open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fixtures', 'ml-min-ctrannot', 'm.json')).read()}
sh = lambda t: 'sh ./show.sh ' + t
jobs = {}
for n, c in (('ctr', D), ('host', None)):
    jobs[n] = job(c, [co, st('run', {'env': OV, 'run': sh('run')}), st('js', {'uses': './js', 'env': OV}), st('dd', {'uses': 'docker://' + P, 'env': OV, 'with': {'args': 'sh /github/workspace/show.sh dd'}}), st('dk', {'uses': './dk'}), st('dk2', {'uses': './dk', 'env': {'USER': 'stepuser', 'LANG': 'xx'}})])
an = [co, {'run': 'echo "::error file=$PWD/src/a.c,line=1::command, container path"\necho "::warning file=$PWD/src/../src/a.c,line=2::command, dots"\necho "::notice file=$PWD/none.c,line=3::command, no file"'},
      {'run': 'echo "::add-matcher::$PWD/m.json"\necho "ERR $PWD/src/a.c:4 matcher, container path"\necho \'ERR ${{ github.workspace }}/src/a.c:5 matcher, host path\'\necho "ERR src/a.c:6 matcher, relative"\necho "ERR a.c:1 from $PWD/src/proj.x"'}]
for n, c in (('annalp', A), ('anngit', G), ('annhost', None)): jobs[n] = job(c, an)
jobs['vol'] = job({'image': A, 'volumes': ['ml-share:/s']}, [{'run': 'sleep 2; echo "DIFF::v=$(cat /s/f)"; echo j > /s/g'}, {'uses': 'docker://' + A, 'with': {'args': 'sh -c "ls /s 2>/dev/null; echo DIFF::none=ok"'}}], services={'w': {'image': A, 'volumes': ['ml-share:/s'], 'command': 'sh -c "echo from-service > /s/f; sleep 300"'}})
jobs['genv'] = job(D, [{'run': 'printf "HOME=/myhome\\nCI=false\\nTMPDIR=/tt\\nPATH=/bin\\nUSER=uu\\n" >> "$GITHUB_ENV"'}, st('a', {'run': 'echo "DIFF::g=$HOME $CI $TMPDIR $PATH $USER"'}), st('b', {'uses': 'docker://' + A, 'with': {'args': 'sh -c "echo DIFF::gd=$HOME $CI $TMPDIR $PATH $USER"'}}), st('c', {'uses': 'docker://' + A, 'with': {'args': "sh -c 'echo \"DIFF::gs=ok\"'"}})])
F['.github/workflows/w.yml'] = wf(jobs)
if __name__ == '__main__':
    write('ml-mix4', F)
