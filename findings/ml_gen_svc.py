#!/usr/bin/env python3
"""Fixtures ml-svc1 (values that both should accept, several services per job) and ml-svc2 (one job per risky value).

Each service is shown with `docker inspect` from a host step, so the argv, env and mounts are those docker got.
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = 'alpine:3.20'
SLEEP = 'tail -f /dev/null'
SHOW = r'''
import json,os,subprocess,sys
for n,i in json.loads(os.environ['SV']).items():
    d=json.loads(subprocess.run(['docker','inspect',i['id']],capture_output=True,text=True).stdout or '[{}]')[0]
    if not d: print('DIFF::%s=gone'%n); continue
    c=d['Config'];h=d['HostConfig'];o={}
    o['cmd']=c['Cmd'];o['ep']=c['Entrypoint'];o['img']=c['Image'];o['run']=d['State']['Running']
    e=[x for x in c['Env'] if not x.startswith(('PATH=','CI=','GITHUB_ACTIONS='))]
    if e:o['env']=sorted(e)
    m=sorted([x['Type'],x.get('Name','') if len(x.get('Name',''))<60 else 'anon',x['Source'] if x['Type']=='bind' else '',x['Destination'],x['RW']] for x in d['Mounts'])
    home=os.environ['RUNNER_TEMP']
    if m:o['mnt']=m
    if h.get('PortBindings'):o['pb']=sorted((k,[(y['HostIp'],y['HostPort']) for y in v]) for k,v in h['PortBindings'].items())
    if i.get('ports'):o['ports']=sorted(i['ports'])
    l={k:v for k,v in (c.get('Labels') or {}).items() if k.startswith('ml')}
    if l:o['lab']=l
    if c.get('Healthcheck'):o['hc']=c['Healthcheck'].get('Test')
    if c.get('Tty'):o['tty']=1
    if c.get('User'):o['user']=c['User']
    if c.get('WorkingDir') not in ('','/'):o['wd']=c['WorkingDir']
    print('DIFF::%s=%s'%(n,json.dumps(o)))
'''.strip('\n')


def step(extra=None):
    return [{'if': 'always()', 'env': {'SV': '${{ toJSON(job.services) }}'}, 'shell': 'python3 {0}', 'run': SHOW}] + (extra or [])


def svc(**k):
    d = {'image': IMG, 'command': SLEEP}
    d.update(k)
    return {a: b for a, b in d.items() if b is not Ellipsis}


safe = {
    # command / entrypoint
    'cmdquote': svc(entrypoint='sleep', command='"300"'), 'cmdsingle': svc(entrypoint='tail', command="-f '/dev/null' /dev/null"),
    'cmdvar': svc(command='tail -f /dev/null $HOME ${X} `id`'), 'cmdnl': svc(command='sh -c "sleep 300\ntrue"'),
    'cmdnl2': svc(command='sleep\n300'), 'cmdfold': svc(command='sleep 300\n'), 'cmdtab': svc(command='sleep\t300'),
    'cmdesc': svc(command='sh -c "sleep 300; echo \\"a b\\" \\\\ c\\\\"'), 'cmddq': svc(command='sh -c "sleep 300; echo ""q"" x"'),
    'cmdnum': svc(entrypoint='sleep', command=300), 'cmduni': svc(command='sh -c "sleep 300; echo größe 日本"'),
    'cmdempty': svc(image='redis:7-alpine', command=''), 'cmdblank': svc(image='redis:7-alpine', command='  '),
    'epq': svc(entrypoint='"sleep"', command='300'), 'epempty': svc(entrypoint='', command=SLEEP),
    'cmdbs': svc(command='sh -c "sleep 300" C:\\dir\\'), 'cmdemptyarg': svc(command='sh -c "sleep 300" "" b'),
    'cmdend': svc(command='sh -c "sleep 300" a"b c'),
    # env
    'envq': svc(env={'A': 'a"b', 'B': "a'b", 'C': '"q"', 'D': 'x\\', 'E': 'x\\"', 'F': 'a\\\\"b\\'}),
    'envx': svc(env={'A': '$HOME', 'B': '${HOME}', 'C': '`id`', 'D': 'a b', 'E': ' lead', 'F': 'trail ', 'G': 'k=v=w', 'H': '-x', 'I': 'a,b;c&d|e>f'}),
    'envn': svc(env={'A': 'l1\nl2', 'B': 'l1\n', 'C': 't\tt', 'D': 'größe 日本', 'E': 'a\r\nb', 'F': '\\n'}),
    'envt': svc(env={'A': 1.50, 'B': True, 'C': None, 'D': '${{ 1 == 1 }}', 'E': '${{ null }}', 'F': '${{ 1.0 }}', 'G': '${{ 0x10 }}'}),
    'envk': svc(env={'a.b': '1', 'a-b': '2', 'a b': '3', '1a': '4', 'ä': '5', '-e': '6'}),
    'envl': svc(env={'L': 'x' * 20000}),
    # options
    'opttab': svc(options='--label\tmla=1\t--label mlb=2'), 'optq': svc(options='--label "mla=a b" --label ml"b"="c d" --label mlc=x"y z"w'),
    'optvar': svc(options='--label mla=$HOME --label mlb=`id` --label mlc=~ --label mld=* --label mle=a\\b'),
    'optenv': svc(options='-e OA=$HOME -e "OB=x y" -e OC= -e HOME', env={'OA': 'env'}),
    'optsp': svc(options='   --label   mla=1   '), 'opthc': svc(options='--health-cmd "test \\"a b\\" = \'a b\'" --health-interval 1s'),
    'optfold': svc(options='--label mla=1 --label mlb=2\n'), 'optwd': svc(options='--workdir /tmp --user nobody --hostname h1'),
    'opteq': svc(options='--label=mla=1 -l=mlb=2 -lmlc=3'), 'optalias': svc(options='--network-alias other --dns 127.0.0.1'),
    'optuni': svc(options='--label mla=größe'), 'opttty': svc(options='-it'), 'opttty2': svc(options='--tty --interactive'),
    # volumes
    'volsp': svc(volumes=['/tmp/ml a:/data dir']), 'volrw': svc(volumes=['/tmp/ml1:/a:rw', '/tmp/ml1:/b:ro', '/tmp/ml1:/c:z', '/tmp/ml1:/d:rw,z', '/tmp/ml1:/e:cached']),
    'volnamed': svc(volumes=['mlvol1:/a', 'mlvol2:/b:nocopy', '/anon', '/tmp/ml1/:/c/']), 'volsub': svc(volumes=['/tmp/ml$HOME:/a', "/tmp/ml'q':/b"]),
    'volslash': svc(volumes=['/tmp//ml1/../ml1:/a//b/']),
    'volro': svc(volumes=['/tmp/ml1:/b:ro,z']), 'volroc': svc(volumes=['/tmp/ml1:/b:ro,cached', '/tmp/ml1:/c:z,ro']),
    # ports
    'porttcp': svc(ports=['80', '81/tcp', '82/udp', 83]), 'portip': svc(ports=['127.0.0.1::80', '127.0.0.1:18111:81']),
    'portrange': svc(ports=['18121-18123:90-92']),
}
risky = {
    'imgsp': svc(image=' alpine:3.20 '), 'imgnl': svc(image='alpine:3.20\n'), 'imgtab': svc(image='\talpine:3.20'), 'imgq': svc(image='"alpine:3.20"'),
    'imgdk': svc(image='docker://alpine:3.20'), 'imgdkup': svc(image='DOCKER://alpine:3.20'), 'imgdksp': svc(image='docker:// alpine:3.20'),
    'imgplat': svc(image='--platform linux/amd64 alpine:3.20'), 'imgargs': svc(image='alpine:3.20 echo'), 'imgq2': svc(image="'alpine:3.20'"),
    'imgdig': svc(image='alpine:3.20@sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc'),
    'imglib': svc(image='docker.io/library/alpine:3.20'), 'imglib2': svc(image='library/alpine:3.20'), 'imghttps': svc(image='https://docker.io/library/alpine:3.20'),
    'imgnull': svc(image="${{ matrix.nope }}"), 'imgfalse': svc(image='${{ false }}'),
    'epsp': svc(entrypoint='sh -c', command='"sleep 300"'), 'epblank': svc(entrypoint=' sleep', command='300'), 'epq2': svc(entrypoint='sl"ee"p', command='300'),
    'epcomma': svc(entrypoint='["sleep"]', command='300'), 'cmdlist': svc(command='["sleep", "300"]'), 'cmdbool': svc(command=True),
    'cmddash': svc(entrypoint='tail', command='-f /dev/null'), 'cmdopen': svc(command='sh -c "sleep 300'),
    'envkeq': svc(env={'FOO=x': 'bar'}), 'envkq': svc(env={'a"b': '1', "a'b": '2', 'a\\': '3', 'a$b': '4', 'a\nb': '5'}), 'envkempty': svc(env={'': 'x', 'A': '1'}),
    'optnl': svc(options='--label mla=1\n--label mlb=2'), 'optnlbs': svc(options='--label mla=1 \\\n  --label mlb=2'),
    'optsq': svc(options="--label 'mla=a b'"), 'opthsq': svc(options="--health-cmd 'true' --health-interval 1s"),
    'optnum': svc(options=5), 'optnull': svc(options=None), 'opthash': svc(options='--label mla=1 # --label mlb=2'), 'optempty': svc(options='""'),
    'optattach': svc(options='-a stdout'), 'optsig': svc(options='--sig-proxy=false'), 'optcid': svc(options='--cidfile cid.txt'), 'optkeys': svc(options='--detach-keys ctrl-x'),
    'optrm': svc(options='--rm'), 'optrmend': svc(options='--rm', command='true'), 'optpull': svc(options='--pull never'), 'optpull2': svc(options='--pull always'),
    'optnet': svc(options='--network host'), 'optnet2': svc(options='--network bridge'), 'optnet3': svc(options='--net none'), 'optplat': svc(options='--platform linux/amd64'),
    'optep': svc(options='--entrypoint sleep', command='300'), 'optep2': svc(options='--entrypoint false', entrypoint='sleep', command='300'),
    'optq2': svc(options='--label "mla=a'), 'optenvf': svc(options='--env-file /etc/hostname'), 'optquiet': svc(options='--quiet'), 'optq3': svc(options='-q'),
    'opthelp': svc(options='--help'), 'optbad': svc(options='--nope'), 'optport': svc(options='-p 18131:80 -P', ports=['18132:81']),
    'optvol': svc(options='-v /tmp/ml1:/a:ro --mount type=tmpfs,destination=/t', volumes=['/tmp/ml1:/b']), 'optdupvol': svc(options='-v /tmp/ml1:/a', volumes=['/tmp/ml1:/a']),
    'optcid2': svc(options='--cidfile /nonexistent/x'), 'optmem': svc(options='--memory 64m --memory-swap 64m --cpus .5 --pids-limit 50 --read-only --cap-drop ALL --security-opt no-new-privileges --shm-size 32m --ulimit nofile=64:64 --sysctl net.core.somaxconn=99 --stop-timeout 1 --init --privileged'),
    'voldup': svc(volumes=['/tmp/ml1:/a', '/tmp/ml1:/a']), 'voldup2': svc(volumes=['/tmp/ml1:/a', '/tmp/ml2:/a']), 'volRO': svc(volumes=['/tmp/ml1:/b:RO']),
    'volsprim': svc(volumes=[' /tmp/ml1:/a ']), 'volnl': svc(volumes=['/tmp/ml1:/a\n']), 'volempty': svc(volumes=['']), 'volrel': svc(volumes=['./mlrel:/a']), 'volrel2': svc(volumes=['mlrel/x:/a']),
    'volhome': svc(volumes=['~/mlx:/a']), 'volq': svc(volumes=['"/tmp/ml1":/a']), 'volq2': svc(volumes=['/tmp/ml"q:/a']), 'volempty3': svc(volumes=['/tmp/ml1:/a:']), 'vol4': svc(volumes=['/tmp/ml1:/a:ro:z']),
    'volbad': svc(volumes=['/tmp/ml1:/a:nonsense']), 'volreltgt': svc(volumes=['/tmp/ml1:a']), 'volnull': svc(volumes=[None]), 'volnum': svc(volumes=[5]), 'volroanon': svc(volumes=['/anon:ro']),
    'volnosrc': svc(volumes=[':/a']), 'volexp': svc(volumes=['${{ matrix.nope }}']), 'volz': svc(volumes=['/tmp/ml1:/a:Z,ro']), 'volpriv': svc(volumes=['/tmp/ml1:/a:ro,rslave']),
    'portdup': svc(ports=['18141:80', '18141:80']), 'portdup2': svc(ports=['80', '80']), 'portudp': svc(ports=['18142:80/tcp', '18142:80/udp']), 'portTCP': svc(ports=['80/TCP']),
    'portsp': svc(ports=[' 18143:80 ']), 'portsp2': svc(ports=['18144 : 80']), 'portnl': svc(ports=['18145:80\n']), 'portempty': svc(ports=['']), 'portnull': svc(ports=[None]),
    'portexp': svc(ports=['${{ matrix.nope }}', '80']), 'porthalf': svc(ports=['${{ matrix.nope }}:80']), 'porttwo': svc(ports=['18146:80 -p 18147:81']), 'portq': svc(ports=['"18148:80"']),
    'portcomma': svc(ports=['18149:80,18150:81']), 'port0': svc(ports=['0:80']), 'portbad': svc(ports=['99999:80']), 'portname': svc(ports=['http:80']), 'portv6': svc(ports=['[::1]:18151:80']),
    'portfloat': svc(ports=[80.0]), 'portext': svc(ports=['${{ 80.0 }}']), 'portall': svc(ports=['0.0.0.0:18152:80']), 'portblank': svc(ports=['  ']),
}
idcase = {  # service ids
    'job': svc(), 'JOB2': svc(), 'a-b_c': svc(), '_x': svc(), 'network': svc(), 'step': svc(), 'x' * 80: svc(),
}


def wf(jobs):
    return json.dumps({'on': 'push', 'jobs': jobs}, indent=1, ensure_ascii=False)


def write(name, files):
    d = os.path.join(ROOT, 'fixtures', name)
    for p, t in files.items():
        f = os.path.join(d, p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'w', encoding='utf-8').write(t)


def job(sv, **k):
    j = {'runs-on': 'ubuntu-latest', 'timeout-minutes': 4, 'services': sv, 'steps': step()}
    j.update(k)
    return j


if __name__ == '__main__':
    ks = list(safe)
    jobs = {}
    for i in range(0, len(ks), 9):
        jobs['g%d' % (i // 9)] = job({k: safe[k] for k in ks[i:i + 9]})
    jobs['ids'] = job(idcase)
    jobs['idsctr'] = job({'job': svc()}, container='alpine:3.20', steps=[{'run': 'getent hosts job >/dev/null && echo "DIFF::job=ok"'}])
    own = ['volempty', 'portempty', 'volnull', 'portnull', 'optnull', 'envkempty', 'portblank', 'imgfalse', 'optnum']  # a schema error would stop the file
    F1 = {'.github/workflows/w.yml': None, '.github/workflows/o-ids2.yml': wf({'ids2': job({'job': svc(), 'JOB': svc()})})}
    for k in ('cmdempty', 'cmdblank', 'epempty'):
        F1['.github/workflows/o-%s.yml' % k] = wf({k: job({'s': safe[k]})})
        for j in jobs.values():
            j['services'].pop(k, None)
    F1['.github/workflows/w.yml'] = wf(jobs)
    for k in own:
        F1['.github/workflows/o-%s.yml' % k] = wf({k: job({'s': risky[k]})})
    write('ml-svc1', F1); write('ml-svc4', {'.github/workflows/w.yml': wf(jobs)})
    rest = [k for k in risky if k not in own]
    for n, part in enumerate((rest[:50], rest[50:])):
        write('ml-svc%d' % (5 if n == 0 else 3), {'.github/workflows/w.yml': wf({k: job({'s': risky[k]}) for k in part})})
    print(len(safe), len(risky))
