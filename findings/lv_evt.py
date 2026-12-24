# The event examples of the docs with a payload: `lci run --event ... --event-file`, result against the text.
# env: SCRATCH (work folder with bin-<commit>/lci and dt/lv), DT_HOME, PXDIR; see BRIEF.md
import json,os,subprocess,sys,itertools
LV=os.environ['LV']; B={b['hash']:b for b in json.load(open(LV+'/x/blocks.json'))}
pr=lambda act,**k:dict(action=act,pull_request=dict(dict(number=5,title='octocat x',merged=False,head=dict(ref='releases/1',sha='a'*40),base=dict(ref='main'),labels=[]),**k),number=5)
T=[('6acd452611','issues',dict(action='labeled',label=dict(name='bug'),issue=dict(number=1)),'yes'),
('6acd452611','issues',dict(action='labeled',label=dict(name='x'),issue=dict(number=1)),'no'),
('6acd452611','issues',dict(action='opened',label=dict(name='bug'),issue=dict(number=1)),'not triggered'),
('f5f4c763aa','issues',dict(action='closed',issue=dict(number=1)),'issue step only'),
('f5f4c763aa','pull_request',pr('closed'),'pr step only'),
('d26b4abada','issue_comment',dict(action='created',issue=dict(number=7,pull_request=dict(url='u')),comment=dict(body='x')),'pr comment 7'),
('d26b4abada','issue_comment',dict(action='created',issue=dict(number=7),comment=dict(body='x')),'issue comment 7'),
('f70e02fe22','pull_request',dict(pr('review_requested'),requested_team=dict(name='octo-team')),'yes'),
('f70e02fe22','pull_request',pr('review_requested'),'no'),
('2ba746ff0d','pull_request',pr('opened'),'yes'),
('0552f3ba20','pull_request',pr('closed',merged=True),'yes'),('0552f3ba20','pull_request',pr('closed'),'no'),
('53718f7bb8','pull_request_review',dict(pr('submitted'),review=dict(state='approved')),'yes'),
('53718f7bb8','pull_request_review',dict(pr('submitted'),review=dict(state='commented')),'no'),
('3c9ac107b4','repository_dispatch',dict(action='test_result',client_payload=dict(passed=False,message='Error: timeout')),'yes'),
('3c9ac107b4','repository_dispatch',dict(action='test_result',client_payload=dict(passed=True,message='x')),'no'),
('b4764bc40b','repository_dispatch',dict(action='test',client_payload=dict(versions=[20,22])),'2 legs'),
('2735d63988','workflow_run',dict(action='completed',workflow_run=dict(name='Build',conclusion='success'),workflow=dict(name='Build')),'on-success'),
('2735d63988','workflow_run',dict(action='completed',workflow_run=dict(name='Build',conclusion='failure'),workflow=dict(name='Build')),'on-failure'),
('8c42bb2b33','push',{},'fail'),
('ccf580335e','workflow_dispatch',dict(inputs=dict(tags=True,environment='prod')),'warning true prod'),
('6fca2fe987','workflow_dispatch',dict(inputs=dict(print_tags=True,tags='a b',environment='prod')),'tags a b'),
('6fca2fe987','workflow_dispatch',dict(inputs=dict(print_tags=False,tags='a b',environment='prod')),'skipped')]
env=dict(os.environ)
for i,(h,ev,pl,exp) in enumerate(T):
    if 'pull_request' not in pl: continue
    pl=json.loads(json.dumps(pl))
    d=LV+'/w/ev3/%d'%i; os.makedirs(d+'/.github/workflows')
    open(d+'/.github/workflows/w.yml','w').write(B[h]['text']); open(d+'/e.json','w').write(json.dumps(pl)); open(d+'/.gitignore','w').write('e.json\n')
    for c in (['git','init','-qb','main'],['git','add','-A'],['git','-c','user.name=t','-c','user.email=t@example.invalid','commit','-qm','x']): subprocess.run(c,cwd=d,check=True,env=env)
    q=lambda *a: subprocess.run(['git','-c','user.name=t','-c','user.email=t@example.invalid',*a],cwd=d,check=True,env=env,capture_output=True,text=True).stdout.strip()
    base=q('rev-parse','HEAD'); q('checkout','-qb','releases/1'); q('commit','-qm','h','--allow-empty'); hd=q('rev-parse','HEAD'); q('checkout','-q','main'); q('merge','-q','--no-ff','-m','m','releases/1'); mg=q('rev-parse','HEAD'); q('checkout','-q','releases/1'); q('branch','-f','main',base)
    P=pl['pull_request']; P['head']['sha']=hd; P['base']['sha']=base; P['merge_commit_sha']=mg; open(d+'/e.json','w').write(json.dumps(pl))
    for n,b in (('main','bin-e0abca6'),('b13','bin-batch13')):
        p=subprocess.run([os.environ['S']+'/'+b+'/lci','run','--json','--no-cache','--event',ev]+(['--inputs',json.dumps(pl['inputs'])] if 'inputs' in pl else ['--event-file','e.json'] if pl else []),cwd=d,env=env,capture_output=True,text=True,timeout=90)
        r=json.loads(p.stdout); R=r.get('result') or {}; out=[]
        for j in R.get('jobs',[]):
            for l in j.get('legs') or [j]: out.append((l.get('name'),l.get('status'),l.get('reason')))
        logs=[]
        if R.get('log_dir'):
            for dp,_,fs in os.walk(R['log_dir']):
                for f in sorted(fs):
                    if f.endswith('.log'): logs+=[x.strip() for x in open(os.path.join(dp,f)) if x.strip()][-2:]
        print(i,h,ev,'EXPECT',exp,'|',n,p.returncode,(r.get('error') or {}).get('message'),out,[x[:80] for x in logs][:6])
