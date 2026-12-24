#!/usr/bin/env python3
"""Fixture ml-mix1: users of docker steps, HOME sharing, files between container and host steps, action args with paths, number/boolean options, calls."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
from ml_gen_exec import st, job, co
A, C, P = 'alpine:3.20', 'curlimages/curl:8.11.0', 'python:3.12-alpine'
F = {'dk/action.yml': json.dumps({'name': 'd', 'description': 'd', 'inputs': {'a': {'description': 'd'}, 'b': {'description': 'd'}, 'c': {'description': 'd'}}, 'outputs': {'o': {'description': 'd'}}, 'runs': {'using': 'docker', 'image': 'docker://' + P, 'entrypoint': 'python3', 'args': ['/github/workspace/s.py', '${{ inputs.a }}', '${{ inputs.b }}', '${{ inputs.c }}'], 'env': {'E1': '${{ inputs.a }}', 'E2': '${{ inputs.b }}', 'E3': '${{ inputs.c }}'}, 'post-entrypoint': 'python3'}}),
     's.py': 'import json,os,sys\ne=os.environ\nprint("DIFF::dk%s="%("post" if e.get("STATE_s") else "")+json.dumps([sys.argv[2:],e["E1"],e["E2"],e["E3"],e.get("STATE_s")]))\nopen(e["GITHUB_STATE"],"a").write("s=1\\n");open(e["GITHUB_OUTPUT"],"a").write("o=/github/workspace/x\\n")\n',
     'post.js': '', 'js/action.yml': json.dumps({'name': 'j', 'description': 'd', 'inputs': {'p': {'description': 'd'}}, 'runs': {'using': 'node24', 'main': 'm.js', 'post': 'p.js'}}),
     'js/m.js': "const fs=require('fs');const p=process.env.INPUT_P;console.log('DIFF::js_exists='+fs.existsSync(p)+' '+p.replace(/^.*\\/(?=[^/]+\\/[^/]+$)/,''));", 'js/p.js': "const fs=require('fs');console.log('DIFF::jspost_exists='+fs.existsSync(process.env.INPUT_P));",
     'comp/action.yml': json.dumps({'name': 'c', 'description': 'd', 'runs': {'using': 'composite', 'steps': [{'uses': 'docker://' + A, 'env': {'O': '${{ github.workspace }}/out/'}, 'with': {'args': 'sh -c "echo DIFF::compslash=${O#/github/workspace}"'}}, {'shell': 'sh', 'working-directory': '${{ github.action_path }}', 'run': 'echo "DIFF::compwd=$(basename "$PWD")"'}, {'shell': 'sh', 'env': {'D': '${{ github.action_path }}/'}, 'run': 'test -f "${D}action.yml" && echo "DIFF::compap=found"'}]}})}
usr = 'for f in "$GITHUB_OUTPUT" "$GITHUB_ENV" "$GITHUB_STEP_SUMMARY" /github/home/x /github/workspace/x /github/workflow/x "$RUNNER_TEMP/x"; do echo a=b >> "$f" 2>/dev/null && echo "DIFF::w_$(basename "$(echo "$f" | sed "s/_[0-9a-f-]*$//")")_$(echo "$f" | cut -d/ -f3)=ok" || echo "DIFF::w_$(basename "$(echo "$f" | sed "s/_[0-9a-f-]*$//")")_$(echo "$f" | cut -d/ -f3)=denied"; done; id -u; ls -la /github /github/file_commands'
F['usr.sh'] = usr
jobs = {
    'usr': job(None, [co, st('u', {'uses': 'docker://' + C, 'with': {'entrypoint': 'sh', 'args': '/github/workspace/usr.sh'}}), st('u2', {'uses': 'docker://' + C, 'with': {'entrypoint': 'sh', 'args': '-c "umask; stat -c %a%u $GITHUB_OUTPUT /github/home /github/workspace | tr \\"\\n\\" \\" \\""'}}),
                      {'run': 'stat -c "%a %U" "$GITHUB_OUTPUT" "$GITHUB_WORKSPACE" "$RUNNER_TEMP" "$RUNNER_TEMP/_github_home" | tr "\\n" ";" | sed "s/^/DIFF::modes=/"'}]),
    'home': job(A, [co, {'run': 'echo t > ~/.mlrc; echo "DIFF::h=$HOME"'}, {'uses': 'docker://' + A, 'with': {'args': 'sh -c "cat /github/home/.mlrc | sed s/^/DIFF::shared=/; touch /github/home/.back"'}}, {'run': 'test -f ~/.back && echo "DIFF::back=yes"'}, st('comp', {'uses': './comp'})]),
    'homeh': job(None, [co, {'uses': 'docker://' + A, 'with': {'args': 'touch /github/home/.back'}}, {'run': 'test -f ~/.back && echo "DIFF::back=yes" || echo "DIFF::back=no"; test -f "$RUNNER_TEMP/_github_home/.back" && echo "DIFF::tmpback=yes"'}, st('comp', {'uses': './comp'})]),
    'argp': job(None, [co, st('d', {'uses': './dk', 'with': {'a': '${{ github.workspace }}/a', 'b': '--x=${{ github.workspace }}/a', 'c': '${{ github.workspace }}/'}}), {'run': 'echo "DIFF::o=${{ steps.d.outputs.o }}"'}]),
    'argc': job(A, [co, st('d', {'uses': './dk', 'with': {'a': '${{ github.workspace }}/a', 'b': '--x=${{ github.workspace }}/a', 'c': '${{ runner.temp }}/t'}}), {'run': 'echo "DIFF::o=${{ steps.d.outputs.o }}"'}]),
    'hostout': job('debian:12-slim', [co, {'id': 'a', 'run': 'touch "$RUNNER_TEMP/f"; echo "p=$RUNNER_TEMP/f" >> "$GITHUB_OUTPUT"'}, st('j1', {'uses': './js', 'with': {'p': '${{ steps.a.outputs.p }}'}}), st('j2', {'uses': './js', 'with': {'p': '${{ runner.temp }}/f'}}), st('j3', {'uses': './js', 'with': {'p': 'src/../s.py'}})]),
    'clico': job('debian:12-slim', [st('c', co), st('j', {'run': 'echo x'})], env={'DOCKER_HOST': 'tcp://docker:2375'}),
    'optn': job({'image': A, 'options': '--cpus ${{ matrix.c }} --init=${{ matrix.i }} --hostname ${{ matrix.h }}', 'env': {'N': '${{ matrix.c }}', 'I': '${{ matrix.i }}'}}, [{'run': 'echo "DIFF::n=$N $I $(hostname) $(cat /proc/1/comm)"'}], strategy={'matrix': {'c': [1.50], 'i': [True], 'h': [0x10]}}),
    'svcexp': job(None, [{'run': 'docker inspect -f "DIFF::cmd={{json .Config.Cmd}} {{json .Config.Entrypoint}}" ${{ job.services.s.id }}'}], strategy={'matrix': {'t': [300.0], 'e': ['sleep']}}, services={'s': {'image': A, 'entrypoint': '${{ matrix.e }}', 'command': '${{ matrix.t }}'}}),
    'svcempty': job(None, [{'run': 'docker inspect -f "DIFF::cmd={{json .Config.Cmd}} {{json .Config.Entrypoint}}" ${{ job.services.s.id }}'}], services={'s': {'image': 'redis:7-alpine', 'entrypoint': '${{ matrix.e }}', 'command': '${{ matrix.t }}', 'options': '${{ matrix.o }}'}}),
    'own1': job(A, [{'run': 'mkdir -p d && echo x > d/f && chmod 700 d && chown -R 12345 d; echo "DIFF::a=$(stat -c %u d)"'}, {'uses': 'docker://' + A, 'with': {'args': 'stat -c DIFF::b=%u%a d'}}]),
    'exit': job(A, [st('e1', {'run': 'kill -9 $$'}), st('e2', {'run': 'exit 200'}), st('e3', {'run': 'kill -15 1; sleep 1; echo "DIFF::e3=alive"'}), st('e4', {'uses': 'docker://' + A, 'with': {'args': 'sh -c "kill -9 $$"'}}), st('e5', {'uses': 'docker://' + A, 'with': {'args': 'nosuchprog'}}), st('e6', {'uses': 'docker://' + A, 'with': {'entrypoint': '/etc/passwd'}}), {'run': 'echo "DIFF::end=ok"'}]),
}
F['.github/workflows/w.yml'] = wf(jobs)
cl = {'on': {'workflow_call': {'inputs': {'img': {'type': 'string'}, 'opt': {'type': 'string', 'default': '--hostname dflt\n'}, 'port': {'type': 'number', 'default': 80}}}}, 'jobs': {'c': job({'image': '${{ inputs.img }}', 'options': '${{ inputs.opt }}'}, [{'run': 'echo "DIFF::h=$(hostname) $(getent hosts web >/dev/null && echo web) ${{ job.services.web.ports[inputs.port] != null }}"'}], services={'web': {'image': 'nginx:alpine', 'ports': ['${{ inputs.port }}']}})}}
F['.github/workflows/called.yml'] = json.dumps(cl, indent=1)
F['.github/workflows/call.yml'] = wf({'one': {'uses': './.github/workflows/called.yml', 'with': {'img': A}}, 'two': {'uses': './.github/workflows/called.yml', 'with': {'img': '${{ github.event_name == \'push\' && \'alpine:3.20\' }}', 'opt': '', 'port': 80}}})
if __name__ == '__main__':
    write('ml-mix1', F)
