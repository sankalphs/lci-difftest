# Which events, activity types and runner labels of the docs lci knows (accepted, simulated, gap).
# env: SCRATCH (work folder with bin-<commit>/lci and dt/lv), DT_HOME, PXDIR; see BRIEF.md
# event / runner label / shell / permission features through lci plan and run
import subprocess,json,os,re,sys
S=os.environ['SCRATCH']; W=S+'/dt/lv/w/feat'; env=dict(os.environ,HOME=os.environ['DT_HOME'])
os.makedirs(W+'/.github/workflows',exist_ok=True)
if not os.path.exists(W+'/.git'):
    for c in ('git init -q -b main','git config user.name dt','git config user.email dt@example.com'): subprocess.run(c.split(),cwd=W,env=env,check=True)
def t(wf,args=('plan','--json'),l=S+'/bin-e0abca6/lci'):
    open(W+'/.github/workflows/w.yml','w').write(wf); subprocess.run('git add -A; git commit -qm x',shell=True,cwd=W,env=env)
    p=subprocess.run([l,*args],cwd=W,env=env,capture_output=True,text=True,timeout=100)
    try: return p.returncode,json.loads(p.stdout)
    except ValueError: return p.returncode,{'raw':p.stdout[-300:]+p.stderr[-300:]}
page=open(S+'/dt/lv/x/pages/reference__workflows-and-actions__events-that-trigger-workflows.md').read()
J='\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps: [{run: "echo ${{ github.event_name }} ${{ github.event.action }}"}]\n'
if __name__=='__main__':
    for s in re.split(r'\n## ',page)[1:]:
        m=re.match(r'`(\w+)`',s)
        if not m or '(use' in s.split('\n')[0]: continue
        ev=m.group(1); table=s.split('\n\n### ')[0]
        rows=[r for r in table.split('\n') if r.startswith('|') and ('`%s`'%ev in r or '`pull_request`' in r)]
        types=re.findall(r'- `(\w+)`',rows[0]) if rows else []
        on='on:\n  %s:'%ev
        if ev=='schedule': on+="\n    - cron: '0 0 * * *'"
        if ev=='workflow_run': on+='\n    workflows: [x]'
        if types: on+='\n    types: [%s]'%', '.join(types)
        rc,r=t(on+J); out=[rc,(r.get('error') or {}).get('message')]
        rc2,r2=t(on+J,('plan','--json','--event',ev)); w=((r2.get('result') or {}).get('workflows') or [{}])[0]
        print(ev,len(types),'|',out,'| --event',rc2,(r2.get('error') or {}).get('message'),w.get('status'),w.get('reason'))
        bad=t(on.replace('types: [','types: [nonsense, ')+J) if types else (0,{})
        if types: print('    nonsense type ->',bad[0],((bad[1].get('error') or {}).get('message') or 'accepted')[:150])
    for lab in 'ubuntu-slim ubuntu-latest ubuntu-24.04 ubuntu-22.04 ubuntu-26.04 ubuntu-24.04-arm ubuntu-22.04-arm ubuntu-26.04-arm windows-latest windows-2025 windows-2025-vs2026 windows-2022 windows-11-arm windows-11-vs2026-arm macos-latest macos-15 macos-26 macos-15-intel macos-26-intel xcode-27 macos-14 ubuntu-20.04 nonsense'.split():
        rc,r=t('on: push'+J.replace('ubuntu-latest',lab)); j=((r.get('result') or {}).get('workflows') or [{}])[0].get('jobs') or [{}]
        l=(j[0].get('legs') or [{}])[0]; print(lab,rc,l.get('label_os'),l.get('status'),l.get('reason'),(r.get('result') or {}).get('warnings'))
