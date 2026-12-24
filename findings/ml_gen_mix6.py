#!/usr/bin/env python3
"""Fixture ml-mix6: life cycle: a job container or service that a step stops, removes, pauses or restarts; processes and files left by steps; step timeouts in a container; docker steps that leave processes; posts after the container is gone."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
from ml_gen_exec import st, job, co
A, D, DC = 'alpine:3.20', 'debian:12-slim', 'docker:29-cli'
F = {'js/action.yml': json.dumps({'name': 'j', 'description': 'd', 'runs': {'using': 'node24', 'main': 'm.js', 'post': 'm.js'}}),
     'js/m.js': "const fs=require('fs');console.log('DIFF::'+(process.env.STATE_a?'post':'main')+'='+(fs.existsSync('/marker')?'same container':'no marker'));if(!process.env.STATE_a)fs.appendFileSync(process.env.GITHUB_STATE,'a=1\\n');"}
me = '${{ job.container.id }}'
def api(verb, path, sock='/var/run/docker.sock'):  # docker CLI is not in debian; a docker:// step has it
    return {'uses': 'docker://' + A, 'with': {'args': 'true'}}
end = {'if': 'always()', 'run': 'echo "DIFF::end=ran"'}
def ctl(name, cmd): return job({'image': A}, [co, {'run': 'echo x > /marker'}, st('js', {'uses': './js'}), st('c', {'uses': 'docker://' + DC, 'with': {'entrypoint': 'sh', 'args': '-c "docker %s"' % cmd}}), st('n', {'run': 'test -f /marker && echo "DIFF::n=marker" || echo "DIFF::n=none"'}), end])
jobs = {
    'cstop': ctl('stop', 'stop -t 1 ' + me), 'crestart': ctl('restart', 'restart -t 1 ' + me), 'crm': ctl('rm', 'rm -f ' + me),
    'svcstop': job(None, [{'run': 'docker rm -f ${{ job.services.s.id }}'}, {'run': 'echo "DIFF::id=${{ job.services.s.id != null }}"'}], services={'s': {'image': 'redis:7-alpine'}}),
    'netrm': job(None, [st('n', {'run': 'docker network rm ${{ job.services.s.network }}'}), {'run': 'docker run --rm --network ${{ job.services.s.network }} redis:7-alpine redis-cli -h s ping | sed s/^/DIFF::ping=/'}], services={'s': {'image': 'redis:7-alpine'}}),
    'tmo': job(A, [st('t', {'timeout-minutes': 0.05, 'run': 'trap "echo x > /term" TERM INT; while :; do sleep 1; done'}), {'if': 'always()', 'run': 'sleep 1; echo "DIFF::t=$(test -f /term && echo trapped) procs=$(ps | grep -c "[w]hile\\|[_]temp/")"'}]),
    'dtmo': job(None, [st('t', {'timeout-minutes': 0.05, 'uses': 'docker://' + A, 'with': {'args': 'sleep 200'}}), {'if': 'always()', 'run': 'echo "DIFF::left=$(docker ps -q --filter ancestor=%s --filter status=running | wc -l)"' % A}]),
    'bg': job(A, [{'run': '(sleep 200 &) ; nohup sleep 201 >/dev/null 2>&1 & echo "DIFF::s=1"'}, {'run': 'echo "DIFF::bg=$(ps | grep -c "[s]leep 20")"'}]),
    'dbg': job(None, [st('d', {'uses': 'docker://' + A, 'with': {'args': 'sh -c "(sleep 100 &); echo DIFF::d=ok; echo x > /tmp/f"'}}), {'uses': 'docker://' + A, 'with': {'args': 'sh -c "ls /tmp; echo DIFF::fresh=$(ls /tmp | wc -l)"'}}]),
    'sig': job(D, [st('a', {'run': 'echo "DIFF::pg=$(cat /proc/1/comm) tty=$(test -t 0 && echo y || echo n) in=$(timeout 2 cat | wc -c)"'}), st('b', {'uses': 'docker://' + A, 'with': {'args': 'sh -c "test -t 1; echo DIFF::dt=$?; echo DIFF::one=$(cat /proc/1/comm)"'}})]),
    'dstdin': job(None, [st('b', {'uses': 'docker://' + A, 'with': {'entrypoint': 'cat'}}), {'run': 'echo "DIFF::z=ok"'}]),
}
F['.github/workflows/w.yml'] = wf(jobs)
if __name__ == '__main__':
    write('ml-mix6', F)
