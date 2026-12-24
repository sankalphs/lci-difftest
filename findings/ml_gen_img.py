#!/usr/bin/env python3
"""Fixture ml-img1: job containers: images, container.env, options, volumes with run, JavaScript and docker steps, and the names of the variables a step has."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
from ml_gen_exec import st, job, co
A, D, P = 'alpine:3.20', 'debian:12-slim', 'python:3.12-alpine'
E = {'run': 'env | grep -v "^V_ML" | sed -n "s/^\\([A-Za-z_][A-Za-z_0-9]*\\)=.*/\\1/p" | sort | tr "\\n" " " | sed "s/^/DIFF::names=/"; echo; echo "DIFF::home=$HOME ci=${CI-unset} ga=${GITHUB_ACTIONS-unset} path=$PATH uid=$(id -u) w=$(test -w . && echo y || echo n)"'}
F = {'js/action.yml': json.dumps({'name': 'js', 'description': 'd', 'runs': {'using': 'node24', 'main': 'm.js'}}),
     'js/m.js': "const fs=require('fs');const e=process.env;fs.appendFileSync(1,'DIFF::jsnames='+Object.keys(e).sort().join(' ')+'\\nDIFF::js='+[e.HOME,e.PATH,e.CI,process.cwd().replace(/(\\/__w).*/,'$1'),e.V_ML].join('|')+'\\n');",
     'dk/action.yml': json.dumps({'name': 'dk', 'description': 'd', 'runs': {'using': 'docker', 'image': 'docker://' + A, 'entrypoint': 'sh', 'args': ['-c', 'env | sed -n "s/^\\([A-Za-z_][A-Za-z_0-9]*\\)=.*/\\1/p" | sort | tr "\\n" " " | sed "s/^/DIFF::dknames=/"; echo; echo "DIFF::dk=$HOME|$PATH|$CI|$V_ML|$(getent hosts svc >/dev/null 2>&1 && echo svc)|$(ls /data 2>/dev/null)"']}})}
J, K = st('js', {'uses': './js'}), st('dk', {'uses': './dk'})
f = [co, E, J, K]
jobs = {
    'base': job(D, f), 'alp': job(A, [co, E, K]), 'hostk': job(None, [co, J, K]),
    'envs': job({'image': D, 'env': {'PATH': '/opt/me:/usr/bin:/bin', 'HOME': '/root', 'CI': 'no', 'GITHUB_ACTIONS': 'no', 'GITHUB_REF_NAME': 'mine', 'V_ML': 'ctr', 'GITHUB_WORKSPACE': '/w', 'RUNNER_TEMP': '/rt'}},
                f + [{'run': 'echo "DIFF::e1=$V_ML $GITHUB_REF_NAME $(basename "$RUNNER_TEMP") ${GITHUB_WORKSPACE%%w/*}"'}, {'env': {'V_ML': 'step'}, 'run': 'echo "DIFF::e2=$V_ML"; echo "DIFF::e3=${{ env.V_ML }}"'}, {'run': 'echo /opt/add >> "$GITHUB_PATH"; echo V_ML=file >> "$GITHUB_ENV"'}, {'run': 'echo "DIFF::e4=$V_ML $PATH"'}]),
    'envj': job({'image': D, 'env': {'V_ML': 'ctr', 'V_ML2': 'ctr2'}}, [{'run': 'echo "DIFF::e=$V_ML $V_ML2"'}, {'env': {'V_ML': ''}, 'run': 'echo "DIFF::e2=[$V_ML]"'}], env={'V_ML': 'job'}),
    'optenv': job({'image': D, 'options': '-e HOME=/x -e PATH=/bin:/usr/bin -e V_ML=opt'}, f),
    'usr': job({'image': D, 'options': '--user 1001:1001'}, [E]), 'usrn': job({'image': D, 'options': '--user nobody'}, [E]),
    'curl': job('curlimages/curl:8.11.0', [E]), 'git': job('alpine/git:v2.49.1', [E]), 'redis': job('redis:7-alpine', [E]), 'nginx': job('nginx:alpine', [E]),
    'distro': job('gcr.io/distroless/static-debian12:debug', [st('s', {'run': 'echo "DIFF::s=$PATH $(command -v sh)"'}), st('b', {'shell': 'bash', 'run': 'echo no'})]),
    'bbox': job('busybox:1.36', [st('s', {'run': 'echo "DIFF::s=$PATH"'})]),
    'anon': job({'image': D, 'volumes': ['/data', 'mlnv:/nv', '/tmp/ml1:/m:ro,z']}, f + [st('w', {'run': 'touch /m/x && echo "DIFF::mw=rw"'}), {'run': 'grep -E " /(data|nv|m) " /proc/mounts | cut -d" " -f2,4 | cut -d, -f1 | sort | tr "\\n" ";" | sed "s/^/DIFF::m=/"'}]),
    'volhome': job({'image': D, 'volumes': ['mlhome:/github/home/.cache', 'mlws:/__w/_temp/x']}, [E, {'run': 'touch ~/.cache/a "$RUNNER_TEMP/x/b" && echo "DIFF::v=ok"'}]),
    'optm': job({'image': A, 'options': '--workdir /etc --hostname h1 --read-only --tmpfs /tmp --init --cap-drop NET_RAW --group-add 1234 --stop-signal SIGKILL --pids-limit 100 --security-opt no-new-privileges'},
                [{'run': 'echo "DIFF::o=$(hostname) $(cat /proc/1/comm) $(id -G) $(touch /etc/x 2>&1 | grep -c Read-only) $(cat /sys/fs/cgroup/pids.max 2>/dev/null) ${PWD%%w/*}"; grep NoNewPrivs /proc/self/status | sed "s/.*:.\\(.\\)/DIFF::nnp=\\1/"; grep CapBnd /proc/self/status | sed "s/.*:./DIFF::cap=/"'}]),
    'optrm': job({'image': A, 'options': '--rm'}, [E]), 'optfold': job({'image': A, 'options': '--cpus 1\n--memory 256m\n'.replace('\n', ' ', 1)}, [{'run': 'echo "DIFF::m=$(cat /sys/fs/cgroup/memory.max)"'}]),
    'ports': job({'image': 'nginx:alpine', 'ports': ['18161:80', 81]}, [{'run': 'echo "DIFF::p=ok"'}]),
    'svcnet': job({'image': P}, [co, K, {'run': 'getent hosts svc > /dev/null && echo "DIFF::svc=yes"; echo "DIFF::jp=${{ job.services.svc.ports[\'80\'] }}"; echo "DIFF::jc=${{ job.container.network == job.services.svc.network }}"'}], services={'svc': {'image': 'nginx:alpine', 'ports': ['18162:80']}}),
    'svcmail': job(None, [{'run': 'echo "DIFF::h=$(docker inspect -f "{{.State.Health.Status}}" ${{ job.services.m.id }}) $(curl -s --noproxy "*" -o /dev/null -w "%{http_code}" localhost:18163/)"'}], services={'m': {'image': 'axllent/mailpit:v1.21', 'ports': ['18163:8025']}}),
    'svcgone': job(None, [{'run': 'docker stop ${{ job.services.a.id }} >/dev/null; docker rm ${{ job.services.b.id }} -f >/dev/null; echo "DIFF::p=${{ job.services.b.ports[\'80\'] }}"'}, {'run': 'echo "DIFF::next=ok"'}], services={'a': {'image': 'redis:7-alpine'}, 'b': {'image': 'nginx:alpine', 'ports': ['18164:80']}}),
    'own_b': job(None, [{'run': 'printf "FROM alpine:3.20\\nENV X=own\\n" | docker build -q -t ml-own:1 -'}]),
    'own_t': job('ml-own:1', [{'run': 'echo "DIFF::own=$X"'}], needs='own_b'),
    'own_s': job(None, [{'run': 'echo "DIFF::own=ran"'}], needs='own_b', services={'s': {'image': 'ml-own:1', 'command': 'sleep 300'}}),
}
F['.github/workflows/w.yml'] = wf(jobs)
if __name__ == '__main__':
    write('ml-img1', F)
