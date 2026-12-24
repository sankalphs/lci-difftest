#!/usr/bin/env python3
"""Fixture ml-mix2: blanks and newlines at the ends of container and docker fields, DOCKER_* names, JavaScript actions and conditions in containers, docker build arguments."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
from ml_gen_exec import st, job, co
A, P = 'alpine:3.20', 'python:3.12-alpine'
S = '/github/workspace/show.py'
show = 'import json, sys\nprint("DIFF::%s=%s" % (sys.argv[1], json.dumps(sys.argv[2:])))\n'
F = {'show.py': show,
     'in2/action.yml': json.dumps({'name': 'a', 'description': 'd', 'inputs': {'args': {'description': 'd'}}, 'runs': {'using': 'docker', 'image': 'docker://' + P, 'entrypoint': 'python3'}}),
     'imgnl/action.yml': json.dumps({'name': 'a', 'description': 'd', 'runs': {'using': 'docker', 'image': 'docker://' + P + '\n', 'entrypoint': 'python3', 'args': [S, 'imgnl', 'x\n', ' y ', '\n']}}),
     'imgsp/action.yml': json.dumps({'name': 'a', 'description': 'd', 'runs': {'using': 'docker', 'image': ' docker://' + P, 'entrypoint': 'python3', 'args': [S, 'imgsp']}}),
     'comp/action.yml': json.dumps({'name': 'c', 'description': 'd', 'inputs': {'x': {'description': 'd'}}, 'runs': {'using': 'composite', 'steps': [{'uses': 'docker://' + P, 'with': {'entrypoint': 'python3', 'args': S + ' comp ${{ inputs.x }}\n'}}, {'uses': 'docker://' + P, 'env': {'DOCKER_HOST': 'tcp://nope:1'}, 'continue-on-error': True, 'with': {'entrypoint': 'python3', 'args': S + ' comp2'}}]}})}
D = lambda k, a: st(k, {'uses': 'docker://' + P, 'with': {'entrypoint': 'python3', 'args': '%s %s %s' % (S, k, a)}})
jobs = {
    'args': job(None, [co, D('nl', 'a\n'), D('nl2', 'a\n\n'), D('sp', 'a  '), D('crlf', 'a\r\n'), D('tab', 'a\t'), D('qnl', '"a\n"'), D('inner', 'a\n b\n'), D('nbsp', 'a\u00a0'), D('ff', 'a\x0c' if False else 'a\u2003'), D('exp', "${{ format('a{0}', fromJSON('\"\\n\"')) }}"),
                       st('in2', {'uses': './in2', 'with': {'args': S + ' in2 a\n'}}), st('imgnl', {'uses': './imgnl'}), st('imgsp', {'uses': './imgsp'}), st('comp', {'uses': './comp', 'with': {'x': 'v'}}),
                       st('lead', {'uses': 'docker://' + P, 'with': {'entrypoint': 'python3', 'args': '\n%s lead x' % S}})]),
    'short': job(' alpine:3.20\n', [{'run': 'echo DIFF::short=ok'}]), 'shortdk': job('docker://alpine:3.20', [{'run': 'echo DIFF::short=ok'}]),
    'shortq': job('"alpine:3.20"', [{'run': 'echo DIFF::short=ok'}]),
    'volnl': job({'image': A, 'volumes': [' ml-x:/x ', 'ml-y:/y:ro\n', '\tml-z:/z']}, [{'run': 'grep -E " /[xyz] " /proc/mounts | cut -d" " -f2,4 | cut -d, -f1 | sort | tr "\\n" ";" | sed "s/^/DIFF::m=/"'}]),
    'optnlin': job({'image': A, 'options': '--cpus 1\n--memory 256m'}, [{'run': 'echo DIFF::o=ok'}]),
    'optcrlf': job({'image': A, 'options': '--cpus 1 --memory 256m\r\n'}, [{'run': 'echo DIFF::o=ok'}]),
    'optexp': job({'image': A, 'options': "${{ format('--cpus 1 --memory 256m{0}', fromJSON('\"\\n\"')) }}"}, [{'run': 'echo DIFF::o=ok'}]),
    'wdq': job(A, [{'run': 'mkdir sub'}, st('a', {'working-directory': 'sub ', 'run': 'echo "DIFF::a=${PWD##*/}"'}), st('b', {'uses': 'docker://' + A, 'working-directory': 'sub', 'with': {'args': 'pwd'}}) if False else st('b', {'run': 'pwd', 'working-directory': '${{ github.workspace }}/sub/'})]),
    'deff': job(A, [{'run': 'mkdir sub'}, {'run': 'echo "DIFF::a=${PWD##*/}"', 'working-directory': 'sub'}, {'run': 'echo "DIFF::b=$0" | sed "s#/.*#x#"'}], defaults={'run': {'shell': 'sh -e {0}\n', 'working-directory': '${{ github.workspace }}'}}),
    'build': job(None, [{'uses': 'actions/checkout@v5'}, st('b', {'uses': './bld', 'env': {'DOCKER_BUILDKIT': '0', 'DOCKER_HOST': 'tcp://nope:1'}}), st('b2', {'uses': './bld', 'env': {'DOCKER_BUILDKIT': '0', 'BUILDKIT_PROGRESS': 'plain'}}), st('b3', {'uses': './bld', 'env': {'DOCKER_DEFAULT_PLATFORM': 'linux/arm64'}})]),
}
F['bld/Dockerfile'] = 'FROM alpine:3.20\nCMD ["echo", "DIFF::bld=ran"]\n'
F['bld/action.yml'] = json.dumps({'name': 'b', 'description': 'd', 'runs': {'using': 'docker', 'image': 'Dockerfile'}})
F['.github/workflows/w.yml'] = wf(jobs)
if __name__ == '__main__':
    write('ml-mix2', F)
