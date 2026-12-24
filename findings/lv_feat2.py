# 167 permission, key and event cases: the published parser of GitHub against `lci plan --json`.
# env: SCRATCH (work folder with bin-<commit>/lci and dt/lv), DT_HOME, PXDIR; see BRIEF.md
import json,sys,os
os.environ['PXDIR']=os.environ.get('PXDIR','px')
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/px_fuzz',H]
import pxlib, lv_feat as feat
B='runs-on: ubuntu-latest\n    steps: [{run: "echo hi"}]\n'
C={}
for p in 'actions artifact-metadata attestations checks code-quality contents copilot-requests deployments discussions id-token issues models packages pages pull-requests repository-projects security-events statuses vulnerability-alerts metadata nonsense'.split():
    for v in ('read','write','none','admin'):
        C[f'perm {p} {v}']=f'on: push\npermissions: {{{p}: {v}}}\njobs:\n  a:\n    {B}'
job=lambda x:f'on: push\njobs:\n  a:\n    {x}\n    {B}'
for k,v in {'cache-mode':['read','write','write-only','none','READ','read-only','""','true','${{ github.ref_name }}'],'snapshot':['img','{image-name: x, version: 1.*}','{image-name: x}','{version: 1}','{image-name: x, if: "true"}'],
 'environment':['{name: p, deployment: false}','{name: p, deployment: "no"}','{name: p, url: "${{ github.ref }}"}','{name: p, deployment: "${{ github.ref == 1 }}"}','{deployment: false}'],
 'concurrency':['{group: g, queue: max}','{group: g, queue: single}','{group: g, queue: MAX}','{group: g, queue: all}','{group: g, queue: max, cancel-in-progress: true}','{group: g, queue: max, cancel-in-progress: false}','{group: g, queue: max, cancel-in-progress: "${{ true }}"}','{queue: max}'],
 'services':['{r: {image: r, command: x, entrypoint: y}}','{r: {image: r, cmd: x}}','{r: {image: ""}}'],
 'strategy':['{fail-fast: "${{ true }}", matrix: {a: [1]}}','{max-parallel: 0, matrix: {a: [1]}}','{job-total: 1, matrix: {a: [1]}}'],
 'timeout-minutes':['"${{ 5 }}"','0.5'],'defaults':['{run: {shell: bash, working-directory: x}}','{run: {}}','{run: {env: {}}}'],'outputs':['{a: "${{ steps.x.outputs.y }}"}'],'container':['{image: x, credentials: {username: a, password: b}}','{image: x, command: y}','x','{options: x}'],
 'cancel-timeout-minutes':['3'],'if':['true','"!cancelled()"'],'needs':['[]'],'models':['x'],'background':['true']}.items():
    for x in v: C[f'job {k}: {x}']=job(f'{k}: {x}')
for x in ['workflow_run: {workflows: [a], types: [completed], branches: [x], branches-ignore: [y]}','workflow_run: {workflows: [a], conclusions: [success]}','merge_group: {types: [checks_requested], branches: [main]}','merge_group: {branches-ignore: [main]}','image_version: {names: ["x"], versions: ["1.*"]}','image_version:','schedule: [{cron: "0 0 * * *", timezone: "America/New_York"}]','schedule: [{cron: "0 0 * * *", timezone: "Nope/Zone"}]','schedule: [{cron: "0 0 * * *", tz: x}]','schedule: [{cron: "@daily"}]','schedule: [{cron: "0 0 * * MON-FRI"}]','schedule: [{cron: "* * * * * *"}]','workflow_dispatch: {inputs: {e: {type: environment}, c: {type: choice, options: [a]}, n: {type: number}, b: {type: boolean}, s: {type: string}}}','workflow_dispatch: {inputs: {c: {type: choice}}}','workflow_call: {inputs: {c: {type: choice}}}','workflow_call: {inputs: {c: {type: environment}}}','pull_request_comment:','pull_request_target: {paths: [x]}','pull_request_review: {branches: [x]}','issues: {paths: [x]}','release: {tags: [x]}','push: {types: [x]}','deployment_status: {types: [x]}','registry_package: {types: [published]}','sub_issues: {types: [opened]}','project: {types: [x]}','project_card:','project_column:','member:','page_build:','public:','status:','repository_ruleset:','team_add:']:
    C['on '+x]='on:\n  '+x+'\njobs:\n  a:\n    '+B
o=pxlib.oracle(C); R={}
for l,b in (('main','bin-e0abca6'),('b13','bin-batch13')):
    for k,wf in C.items():
        rc,r=feat.t(wf,l=feat.S+'/'+b+'/lci'); R.setdefault(k,{})[l]=None if rc==0 else (r.get('error') or {}).get('message') or str(r)
for k in C:
    if o[k]['ok']!=(R[k]['main'] is None) or (R[k]['main'] is None)!=(R[k]['b13'] is None): print(k,'| parser',o[k]['ok'],str(o[k].get('errors') or o[k])[:160],'| main',R[k]['main'],'| b13',R[k]['b13'])
print(len(C),'cases'); json.dump({'c':C,'o':o,'r':R},open('x/feat2.json','w'))
