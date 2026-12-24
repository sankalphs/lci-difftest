"""Part 3: change one setting between two runs of one build, leg cache on; compared with --no-cache.  python3 ly_conf.py <build>"""
import sys,os,shutil; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ly_drv import *
b=sys.argv[1]; only=sys.argv[2:]; HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def w(r,t): open(r+'/.lci.yml','w').write(t)
# name: (first config, args1, env1, change(shell), second config, args2, env2)
BASE='env: {FOO: a}\nvars: {FOO: a}\nsecret_file: .s\n'
C={
 'none':(BASE,[],{}, '',BASE,[],{}),
 'env':(BASE,[],{}, '',BASE.replace('env: {FOO: a}','env: {FOO: b}'),[],{}),
 'vars':(BASE,[],{}, '',BASE.replace('vars: {FOO: a}','vars: {FOO: b}'),[],{}),
 'secret':(BASE,[],{}, 'echo S=zzz > .s',BASE,[],{}),
 'secret-samelen':(BASE,[],{}, 'echo S=on2 > .s',BASE,[],{}),
 'skipjob':(BASE,[],{}, '',BASE+'skip_jobs: [prep]\n',[],{}),
 'unskipjob':(BASE+'skip_jobs: [prep]\n',[],{}, '',BASE,[],{}),
 'isolate':(BASE,[],{}, '',BASE+'isolate: true\n',[],{}),
 'unisolate':(BASE+'isolate: true\n',[],{}, '',BASE,[],{}),
 'hosted':(BASE,[],{}, '',BASE+'hosted: true\n',[],{}),
 'parallel':(BASE,[],{}, '',BASE+'parallel: 3\n',[],{}),
 'toolchains':(BASE,[],{}, '',BASE+'toolchains: local\n',[],{}),
 'bash':(BASE,[],{}, r'mkdir -p ../bb && printf "#!/bin/bash\nexport BASH_MARK=mine\nexec /bin/bash \"\$@\"\n" > ../bb/bash && chmod +x ../bb/bash',BASE+'shells: {bash: ../bb/bash}\n',[],{}),
 'bash-content':(BASE+'shells: {bash: ../bb/bash}\n',[],{}, r'sed -i s/one/two/ ../bb/bash',BASE+'shells: {bash: ../bb/bash}\n',[],{}),
 'os_policy':(BASE,[],{}, '',BASE+'os_policy: strict\n',[],{}),
 'nodocker':(BASE,[],{}, '',BASE,[],{'LCI_DOCKER':'0'}),
 'gc':(BASE,[],{}, 'git gc -q --prune=now && git pack-refs --all',BASE,[],{}),
 'autocrlf':(BASE,[],{}, 'git config core.autocrlf true && rm f.txt && git checkout -q -- f.txt',BASE,[],{}),
 'autocrlf-split':(BASE,[],{}, 'git update-index --split-index && git config core.autocrlf true && rm f.txt && git checkout -q -- f.txt',BASE,[],{}),
 'sparse':(BASE,[],{}, 'git sparse-checkout set --no-cone "/*" "!/sub/" ',BASE,[],{}),
 'skipwt':(BASE,[],{}, 'git update-index --skip-worktree f.txt; echo zz > f.txt',BASE,[],{}),
 'move':(BASE,[],{}, 'cd .. && mv r r-moved && ln -s r-moved r',BASE,[],{}),
 'amend':(BASE,[],{}, 'git commit -q --amend -m other',BASE,[],{}),
 'remote':(BASE,[],{}, 'git remote set-url origin https://github.com/acme/y.git',BASE,[],{}),
 'branch':(BASE,[],{}, 'git checkout -q -b other',BASE,[],{}),
 'ignored':(BASE,[],{}, 'echo changed-by-hand > gen/x',BASE,[],{}),
 'statedir':(BASE,[],{}, 'cp -r .git/lci ../st',BASE,[],{'LCI_STATE_DIR':D+'/w/st-unused'}),
 'gitname':(BASE,[],{}, 'git config --global user.name other',BASE,[],{}),
 'umask':(BASE,[],{}, '',BASE,[],{'UM':'077'}),
 'remoteact':(BASE,[],{}, '',BASE+'remote_actions: true\n',[],{}),
}
for n,(c1,a1,e1,ch,c2,a2,e2) in C.items():
    if only and n not in only: continue
    t=f'conf-{b}-{n}'; root=f'{D}/w/{t}'
    for p in (root,f'{D}/w/{t}.h'):
        if os.path.exists(p): rm(p)
    e=env(home=f'w/{t}.h',tmp=f't/{t}'); os.makedirs(root); r=root+'/r'; shutil.copytree(HERE+'/fixtures/ly-conf',r)
    sh(r'mkdir -p ../bb && printf "#!/bin/bash\nexport BASH_MARK=one\nexec /bin/bash \"\$@\"\n" > ../bb/bash && chmod +x ../bb/bash; rm -f difftest.json; echo S=one > .s; git init -q -b main . && git remote add origin https://github.com/acme/x.git && git add -A && git commit -qm c1',r,e)
    w(r,c1); s1=run(b,r,dict(e,**e1),*a1); 
    if ch: sh(ch,r,e)
    if c2!=c1: w(r,c2)
    s2=run(b,r,dict(e,**e2),*a2); st=lci(b,r,['status','--local','--json'],dict(e,**e2)); s3=run(b,r,dict(e,**e2),'--no-cache',*a2)
    # a cached leg has no log here: what its first run printed is what counts
    seen={k:(s2['m'].get(k) if not s2['legs'].get(k.split('.')[0],'').endswith('*') else s1['m'].get(k)) for k in set(s1['m'])|set(s2['m'])|set(s3['m'])}
    d=[f'{k}: {seen.get(k)!r} want {s3["m"].get(k)!r}' for k in sorted(seen) if seen.get(k)!=s3['m'].get(k)]
    if strip(s2)!=strip(s3) or s2['exit']!=s3['exit']: d.append(f"{s2['legs']} want {s3['legs']}")
    x=st.get('result') or {}
    print(f"{n:15}",'ok  ' if not d else 'DIFF','|'.join(d),'cached='+','.join(k for k,v in s2['legs'].items() if v.endswith('*')),'first',s1['exit'],'err' if s1.get('err') else '',s2.get('err') or '','status',st['exit'],json.dumps({k:x.get(k) for k in ('parity','post_ready','run_id')})[:160],flush=True)
    for p in (f'{D}/w/{t}.h',root,f'{D}/t/{t}'): rm(p)
