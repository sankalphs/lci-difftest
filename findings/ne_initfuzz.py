import random,yaml,sys,json,os,subprocess
from ne_w import *
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
def onblock():
    evs=['push','pull_request','workflow_dispatch','schedule','release','workflow_call','merge_group']
    k=R.randint(1,4); e=R.sample(evs,k)
    if not set(e)&{'push','pull_request'}: e[0]='push'
    e=[x for x in e if x!='schedule']or['push']
    key=R.choice(['on','on','on','"on"',"'on'"]); q=lambda x:R.choice([x,x,x,f'"{x}"',f"'{x}'"])
    c=lambda:R.choice(['','','',' # c push: x','   # ] [ "'])
    st=R.choice(['scalar','flow','flow2','block','block0','map','map','map','map'])
    if st=='scalar': return f'{key}:{R.choice([" ","  "])}{q(R.choice(["push","pull_request"]))}{c()}\n'
    if st=='flow': return f'{key}: [{R.choice([", ",","," , "]).join(q(x) for x in e)}{R.choice(["",","," "])}]{c()}\n'
    if st=='flow2':
        ind=R.choice(['  ','    ','']) or ' '
        return f'{key}: [{c()}\n'+''.join(f'{ind}{q(x)},{c()}\n' for x in e)+f'{R.choice(["",ind]) or " "}]{c()}\n'
    if st in('block','block0'):
        ind='' if st=='block0' else R.choice(['  ',' ','    '])
        return f'{key}:{c()}\n'+''.join(R.choice(['','','\n',f'{ind}# cc\n','# col0\n'])+f'{ind}-{R.choice([" ","   "])}{q(x)}{c()}\n' for x in e)
    ind=R.choice(['  ',' ','    ','      ']); out=f'{key}:{c()}\n'
    for x in e:
        out+=R.choice(['','','\n',f'{ind}# about {x}\n','# col0\n','   \n'])
        i2=ind+R.choice(['  ',' ','    '])
        if x in('push','pull_request'):
            v=R.choice([
              f'{ind}{q(x)}:{c()}\n',
              f'{ind}{q(x)}: {{branches: [main]}}{c()}\n',
              f'{ind}{q(x)}:{c()}\n{i2}branches:{c()}\n{i2}- main\n{i2}- "rel/**"\n',
              f'{ind}{q(x)}:{c()}\n{i2}branches: [main,\n{i2}  dev]\n{i2}paths:\n\n{i2}  - "src/**"\n# col0 in\n{i2}  - "x#y"\n',
              f'{ind}{q(x)} :\n{i2}# only comment\n',
              f'{ind}{q(x)}: ~\n',
              f'{ind}{q(x)}: {{\n{i2}branches: [main] }}\n',
              f'{ind}{q(x)}:\n{i2}branches: [\n main\n ]\n',
              f'{ind}{q(x)}:\n{i2}paths:\n{i2}- >-\n{i2}   src/**\n{i2}- x\n'])
        elif x=='workflow_call': v=f'{ind}{x}:\n{i2}inputs:\n{i2}  a:\n{i2}    type: string\n{i2}    description: |\n{i2}      push:\n{i2}       more\n'
        elif x=='release': v=f'{ind}{x}:\n{i2}types: [published]\n'
        else: v=f'{ind}{q(x)}:{c()}\n'
        out+=v
    return out
def wf():
    top=[R.choice(['name: push\n','name: "a # b"\n','# head\nname: x\n','name: >\n  on: push\n  x\n','','env:\n  on: push\n  T: |\n    on:\n      push:\n','name: "a\\\n  b"\n']) , onblock(),
      R.choice(['','permissions:\n  contents: read\n','defaults: {run: {shell: bash}}\n'])]
    if R.random()<.3: R.shuffle(top)
    jobs='jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n'+R.choice(['    - run: |\n        on: push\n        \ttab\n\n        echo x   \n','      - run: >+\n          a\n\n\n      - run: echo "on: [push]"\n','      - run: |2\n            deep\n          less\n','      - {run: "echo a\\\n          b"}\n'])
    if R.random()<.15: s='---\n'+''.join(top)+jobs
    elif R.random()<.15: s=jobs+''.join(top)
    else: s=''.join(top)+R.choice(['','\n','\n\n'])+jobs
    m=R.random()
    if m<.2: s=s.replace('\n','\r\n')
    elif m<.25: s='\n'.join(l+('\r' if R.random()<.5 else '') for l in s.split('\n'))
    if R.random()<.2: s=s.rstrip('\r\n')
    if R.random()<.05: s='\ufeff'+s
    return s
def load(b): return yaml.load(b.decode('utf-8-sig'),Loader=yaml.BaseLoader)
B=60; errs=[]; bad=0; notes={}
for r in range(N):
    fs={}
    while len(fs)<B:
        s=wf()
        try:
            if not isinstance(yaml.load(s.lstrip('\ufeff'),Loader=yaml.BaseLoader),dict): continue
        except Exception: continue
        fs[f'.github/workflows/w{len(fs):02}.yml']=s
    d=repo(f'i{sys.argv[1]}',fs); sh('git config core.autocrlf false',d)
    while True:
        p=subprocess.run([LCI,'init','--triggers','--json'],cwd=d,capture_output=True,text=True); j=json.loads(p.stdout)
        if j['ok']: break
        f=j['error']['message'].split(':')[0]; errs.append((len(fs[f]),j['error']['message'],fs[f])); del fs[f]; os.remove(f'{d}/{f}')
    t=j['result']['triggers']; patch=t['patch']; ch={c['path']:c for c in t.get('changes',t.get('workflows',[]))}
    open(d+'/../p.patch%s'%sys.argv[1],'wb').write(patch.encode())
    a=subprocess.run(['git','apply','--whitespace=nowarn','../p.patch%s'%sys.argv[1]],cwd=d,capture_output=True,text=True)
    if a.returncode: print('APPLY FAIL',a.stderr[:300]); bad+=1
    for f,s in fs.items():
        o=load(s.encode()); new=open(f'{d}/{f}','rb').read(); c=ch.get(f)
        try: n=load(new)
        except Exception as e: print('BROKEN',f,repr(e)[:200],'\n',s); bad+=1; continue
        if c and c['note']: notes[c['note']]=notes.get(c['note'],0)+1; 
        ev=lambda x:x if isinstance(x,dict) else {k:'' for k in ([x] if isinstance(x,str) else x)}
        oe,ne=ev(o['on']),ev(n['on'])
        want={k:v for k,v in oe.items() if k not in('push','pull_request')}
        if c and c['note']: want=oe
        elif 'workflow_dispatch' not in want: want['workflow_dispatch']=''
        o.pop('on');n.pop('on')
        comm=lambda b:sorted(l.split('#',1)[1].strip() for l in b.decode().split('\n') if '#' in l and 'lci:local' not in l)
        if want!=ne or o!=n: print('SEMDIFF',f,c,'\nWANT',want,'\nGOT',ne,'\n',repr(s)[:900],'\nNEW',repr(new)[:900]); bad+=1
        # untouched lines keep bytes
        crlf=s.encode().count(b'\r\n'); lf=s.encode().count(b'\n')-crlf
        if 0<crlf and lf>0 and new!=s.encode():
            nc=new.count(b'\r\n'); 
            if new.count(b'\n')-nc==0: notes['mixed line ends all made CRLF']=notes.get('mixed line ends all made CRLF',0)+1
    if bad>6: break
print('bad',bad,'files',N*B,notes)

print('errs',len(errs))
seen=set()
for n,m,t in sorted(errs)[:6]: print(m,'\n'+repr(t))
