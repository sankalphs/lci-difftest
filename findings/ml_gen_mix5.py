#!/usr/bin/env python3
"""Fixture ml-mix5: services that end, contexts of containers, defaults.run with host paths, arguments with host paths, exit codes, many services, composite and call in containers."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
from ml_gen_exec import st, job, co
A, D, P, R = 'alpine:3.20', 'debian:12-slim', 'python:3.12-alpine', 'redis:7-alpine'
stt = {'if': 'always()', 'run': 'echo "DIFF::st=$(docker inspect -f "{{.State.Status}} {{.State.ExitCode}}" ${{ job.services.s.id }}) ${{ job.status }}"'}
def s1(**k): return job(None, [stt], services={'s': dict({'image': A}, **k)})
H = '--health-cmd true --health-interval 2s '
keys = lambda t, e: {'env': {'J': '${{ toJSON(%s) }}' % e}, 'run': 'echo "$J" | tr -d " \\n" | sed -E "s/[0-9a-f]{64}/ID/g; s/github_network_[0-9a-f]+/NET/g; s/^/DIFF::%s=/"; echo' % t}
F = {'comp/action.yml': json.dumps({'name': 'c', 'description': 'd', 'outputs': {'o': {'description': 'd', 'value': '${{ steps.x.outputs.o }}'}}, 'runs': {'using': 'composite', 'steps': [
        {'id': 'x', 'shell': 'sh', 'working-directory': '${{ github.workspace }}/comp/', 'run': 'echo "o=${PWD##*/}" >> "$GITHUB_OUTPUT"'}, {'shell': 'sh -e {0} ${{ github.workspace }}/z', 'run': 'echo "DIFF::cshell=$(echo "$1" | cut -d/ -f1-3)"'},
        {'shell': 'sh', 'run': 'exit 3', 'continue-on-error': True}]}}),
     'app/x.txt': 'x\n', 'show.sh': 'echo "DIFF::$1=$#"; shift; for a in "$@"; do echo "arg $a"; done\n'}
jobs = {
    'die': s1(command='true', options=H), 'die1': s1(command='false', options=H), 'dieslow': s1(command='sh -c "sleep 3; exit 4"', options='--health-cmd false --health-interval 1s --health-retries 30'), 'dienoh': s1(command='sh -c "exit 5"'),
    'dierestart': s1(command='sh -c "sleep 1; exit 5"', options='--restart on-failure:2'), 'healthy1': s1(command='sleep 300', options='--health-cmd "test -f /ok || { touch /ok; false; }" --health-interval 1s --health-retries 3'),
    'healthto': s1(command='sleep 300', options='--health-cmd "sleep 5" --health-interval 1s --health-timeout 1s --health-retries 2'), 'nohc': s1(command='sleep 300', options='--health-cmd none'),
    'healthexec': s1(command='sleep 300', options="--health-cmd=nosuchprog --health-interval=1s --health-retries=2"),
    'ctxh': job(None, [keys('job', 'job'), keys('svc', 'job.services')], services={'a': {'image': R, 'ports': ['6379', '18181:6380/udp']}, 'b': {'image': A, 'command': 'sleep 300'}}),
    'ctxc': job({'image': A, 'ports': [80]}, [keys('job', 'job'), keys('runner', "fromJSON('[]')"), {'run': 'echo "DIFF::cid=$(test "$(hostname)" = "$(echo ${{ job.container.id }} | cut -c1-12)" && echo same)"'}], services={'a': {'image': R}}),
    'defs': job(A, [co, {'run': 'echo "DIFF::a1=$(echo "$1" | cut -d/ -f1-3) ${PWD##*/}"'}], defaults={'run': {'shell': 'sh -e {0} ${{ github.workspace }}/x', 'working-directory': '${{ github.workspace }}/app/'}}),
    'defh': job(None, [co, {'run': 'echo "DIFF::a1=$(test "$1" = "$GITHUB_WORKSPACE/x" && echo ws) ${PWD##*/}"'}], defaults={'run': {'shell': 'sh -e {0} ${{ github.workspace }}/x', 'working-directory': '${{ github.workspace }}/app/'}}),
    'comp': job(A, [co, st('c', {'uses': './comp'}), {'run': 'echo "DIFF::co=${{ steps.c.outputs.o }}"'}]),
    'many': job(A, [{'run': 'n=0; for i in 1 2 3 4 5 6; do getent hosts s$i >/dev/null && n=$((n+1)); done; echo "DIFF::n=$n"'}], services={'s%d' % i: {'image': A, 'command': 'sleep 300'} for i in range(1, 7)}),
    'case': job(A, [{'run': 'for h in MyDb mydb MYDB; do getent hosts $h >/dev/null && echo "DIFF::h_$h=yes" || echo "DIFF::h_$h=no"; done'}], services={'MyDb': {'image': A, 'command': 'sleep 300'}}),
    'wtemp': job(A, [st('a', {'working-directory': '${{ runner.temp }}', 'run': 'echo "DIFF::wt=$PWD"'}), st('b', {'working-directory': '/github/home', 'run': 'echo "DIFF::wh=$PWD"'}), st('c', {'working-directory': '/nosuch', 'run': 'echo no'}), st('d', {'working-directory': '${{ runner.temp }}/new', 'run': 'echo no'})]),
    'umask': job(D, [co, {'run': 'echo "DIFF::um=$(ulimit -n >/dev/null; stat -c %a show.sh app) $(stat -c %a /github/home /github/workflow /__w /__w/_temp | tr "\\n" " ")"'}]),
    'mounts': job(D, [{'run': 'cut -d" " -f2 /proc/mounts | grep -E "^/(__|github|var/run)" | sort | sed "s#/__w/[^_].*#/__w/REPO#" | tr "\\n" " " | sed "s/^/DIFF::mnt=/"; echo; echo "DIFF::ls=$(ls -A / | tr "\\n" " ")"; ls -A /__w /__w/_temp /github; echo "DIFF::node=$(ls /__e 2>/dev/null | tr "\\n" " ")"'}]),
    'dmounts': job(None, [st('d', {'uses': 'docker://' + D, 'with': {'args': 'sh -c "cut -d\\" \\" -f2 /proc/mounts | grep -E \\"^/(__|github|var/run)\\" | sort | tr \\"\\n\\" \\" \\" | sed s/^/DIFF::mnt=/; echo; id -u; stat -c %a /github/home /github/workflow /github/workspace"'}})]),
}
F['.github/workflows/w.yml'] = wf(jobs)
if __name__ == '__main__':
    write('ml-mix5', F)
