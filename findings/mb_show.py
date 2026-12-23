import json,sys,subprocess,os,time,re
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'harness'))
import linux_host as L
def run(cwd,*a,lci=None,t=600,sub='run',env=None):
    e=L.clean_env(); e['TMPDIR']=os.environ['TMPDIR']; e.update(env or {})
    t0=time.time()
    p=subprocess.run([lci or os.environ.get('LCI','lci'),sub,'--json',*a],cwd=cwd,capture_output=True,text=True,env=e,timeout=t)
    try: d=json.loads(p.stdout)
    except Exception: return p.returncode,{'raw':p.stdout[-500:]+p.stderr[-500:]},time.time()-t0
    return p.returncode,d,time.time()-t0
def show(cwd,*a,**k):
    rc,d,s=run(cwd,*a,**k)
    r=d.get('result') or {}
    print('$ lci',k.get('sub','run'),*a,'-> exit',rc,'ok',d.get('ok'),'%.1fs'%s, 'err',(d.get('error') or {}).get('message'))
    if k.get('sub'): print('  ',json.dumps(r)[:1500]); return d
    full=os.path.join(r.get('log_dir') or '','result.json')
    if os.path.exists(full): r=dict(json.load(open(full)),log_dir=r['log_dir'])
    for j in r.get('jobs',[]):
        print('  ',j['key'],j['status'],j.get('reason',''),[ (l['name'],l['status'],l.get('reason',''),'C' if l.get('cached') else '') for l in j.get('legs') or []], j.get('outputs') or '')
        ld=r.get('log_dir')
        for l in j.get('legs') or []:
            for st in l.get('steps') or []:
                p=os.path.join(ld or '',st.get('log') or '')
                if st.get('log') and os.path.isfile(p):
                    for x in open(p,errors='replace'):
                        if x.startswith('DIFF::'): print('        ',l['name'],x.strip()[:400])
    print('   gaps',json.dumps(r.get('gaps'))[:700],'warn',json.dumps(r.get('warnings'))[:500])
    return d
if __name__=='__main__': 
    a=sys.argv[2:]; k={}
    if a and a[0].startswith('@'): k['sub']=a.pop(0)[1:]
    show(sys.argv[1],*a,**k)
