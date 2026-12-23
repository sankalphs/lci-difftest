#!/usr/bin/env python3
"""PS batch 1: does the file load? One case per workflow file."""
import os, shutil
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = f'{R}/fixtures/ps-load/.github/workflows'
shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
OK = "    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n"
def w(n, t): open(f'{d}/{n}.yml', 'w').write(t)
def job(n, extra='', on='on: push\n', top='', body=OK): w(n, on + top + 'jobs:\n  j:\n' + ''.join('    ' + l + '\n' for l in extra.splitlines()) + body)
for p, lv in [('code-quality','write'),('drives','read'),('copilot-requests','write'),('vulnerability-alerts','read'),('vulnerability-alerts','write'),('artifact-metadata','write'),
              ('metadata','read'),('workflows','write'),('copilot-requests','read'),('agents','read')]:
    job(f'perm-{p}-{lv}', top=f'permissions:\n  {p}: {lv}\n')
for n, s in {'plain':'my-image','v2':'{image-name: img, version: "2.*"}','v1':'{image-name: img, version: "1"}','v12':'{image-name: img, version: "1.2"}','vbig':'{image-name: img, version: "99999999999.*"}',
             'iffail':'{image-name: img, if: "failure()"}','ifsteps':'{image-name: img, if: "steps.x.outcome == \'success\'"}','ifbad':'{image-name: img, if: "nosuch.x"}','iffalse':'{image-name: img, if: "false"}'}.items():
    job('snap-' + n, 'snapshot: ' + s)
D = 'on:\n  push:\n  workflow_dispatch:\n    inputs:\n'
job('disp-optstr', on=D + '      a: {type: string, options: [x, y]}\n')
job('disp-optnone', on=D + '      a: {options: [x, y]}\n')
job('disp-optenv', on=D + '      a: {type: environment, options: [x, y]}\n')
job('disp-optempty', on=D + "      a: {type: choice, options: ['', y]}\n")
job('disp-optdup', on=D + "      a: {type: choice, options: [y, y], default: y}\n")
job('disp-25', on=D + ''.join(f'      i{k}: {{type: string}}\n' for k in range(25)))
job('disp-26', on=D + ''.join(f'      i{k}: {{type: string}}\n' for k in range(26)))
job('disp-depr', on=D + "      a: {type: string, deprecationMessage: old}\n")
job('disp-badname', on=D + "      '1a b': {type: string}\n")
job('call-in-depr', on='on:\n  push:\n  workflow_call:\n    inputs:\n      a: {type: string, deprecationMessage: old}\n')
job('call-in-choice', on='on:\n  push:\n  workflow_call:\n    inputs:\n      a: {type: choice, options: [x]}\n')
for n, o in {'imgver-list':'[push, image_version]','imgver-map':'{push: , image_version: {types: [created, ready], names: [a, "b*"], versions: "1.*"}}','imgver-key':'{push: , image_version: {branches: [a]}}',
             'imgver-type':'{push: , image_version: {types: [removed]}}','stacked':'{push: , pull_request: {types: [stacked, enqueued]}}','issues-new':'{push: , issues: {types: [typed, field_added, status_changed]}}',
             'mg-both':'{push: , merge_group: {branches: [a], branches-ignore: [b]}}','mg-type':'{push: , merge_group: {types: [destroyed]}}','sub-issues':'[push, sub_issues]','review-thread':'[push, pull_request_review_thread]',
             'pr-comment':'[push, pull_request_comment]','depreview':'[push, deployment_review]','secscan':'[push, secret_scanning_alert]','project-item':'[push, projects_v2_item]','issue-dep':'[push, issue_dependencies]'}.items():
    job('on-' + n, on=f'on: {o}\n')
for n, z in {'factory':'Factory','est5':'EST5EDT','zulu':'Zulu','kiev':'Europe/Kiev','kyiv':'Europe/Kyiv','gmt5':'Etc/GMT+5','local':'Local','coyhaique':'America/Coyhaique','posix':'posix/UTC','utc-lc':'utc'}.items():
    job('tz-' + n, on=f"on:\n  push:\n  schedule:\n    - cron: '3 4 5 6 *'\n      timezone: {z}\n")
for n, c in {'every1':'* * * * *','at':'@daily','seven':'0 0 * * 7','names':'0 0 1 JAN MON','wrap':'0 22-4 * * *','feb30':'0 0 30 2 *','L':'0 0 L * *','hash':'0 0 * * 1#2'}.items():
    job('cron-' + n, on=f"on:\n  push:\n  schedule:\n    - cron: '{c}'\n")
job('desc-root', top='description: some text\n'); job('desc-map', top='description: {a: b}\n'); job('desc-expr', top='description: "${{ github.sha }}"\n'); job('desc-null', top='description:\n')
job('desc-job', 'description: x'); job('desc-step', body=OK.replace('- run: echo hi', '- run: echo hi\n        description: x'))
job('case-2', "if: case(true, 'a')"); job('case-4', "if: case(true, 'a', false, 'b')"); job('case-1', "if: case(true)"); job('case-5', "if: case(false, 'a', true, 'b', 'c')"); job('case-str', "if: case('x', 'a', 'b')"); job('case-num', "if: case(1, true, false)")
job('svc-cmd', "services:\n  db:\n    image: redis\n    command: redis-server --port 6380\n    entrypoint: ''\nif: false")
job('ctr-cmd', "container:\n  image: alpine\n  command: ls\nif: false"); job('svc-health', "services:\n  db:\n    image: redis\n    healthcheck: x\nif: false")
job('svc-cmdlist', "services:\n  db:\n    image: redis\n    command: [a, b]\nif: false"); job('svc-cmdexpr', "services:\n  db:\n    image: redis\n    command: ${{ secrets.X }}\nif: false")
job('env-depexpr', "environment:\n  name: ps-env\n  deployment: ${{ github.ref == 'x' }}"); job('env-depstr', "environment:\n  name: ps-env\n  deployment: 'false'"); job('env-depurl', "environment:\n  name: ps-env\n  deployment: false\n  url: https://example.com")
job('env-depnull', "environment:\n  name: ps-env\n  deployment:")
job('queue-expr', "concurrency:\n  group: q1\n  queue: ${{ 'max' }}"); job('queue-num', "concurrency:\n  group: q2\n  queue: 5"); job('queue-cipexpr', "concurrency:\n  group: q3\n  queue: max\n  cancel-in-progress: ${{ true }}"); job('queue-nogroup', "concurrency:\n  queue: max")
job('job-unk-cachemode', "cache-mode: readonly")
w('_callee', 'on: workflow_call\njobs:\n  j:\n' + OK)
for n, e in {'env':'environment: ps-env','to':'timeout-minutes: 5','snap':'snapshot: a','coe':'continue-on-error: true','out':'outputs: {a: b}','queue':'concurrency: {group: q9, queue: max}'}.items():
    w('call-' + n, f'on: push\njobs:\n  c:\n    uses: ./.github/workflows/_callee.yml\n    {e}\n')
for n in 'tz-kiev tz-kyiv tz-gmt5 tz-posix tz-utc-lc cron-at cron-seven cron-names cron-wrap cron-hash desc-null on-secscan on-project-item case-4 case-1 case-5 case-str env-depurl call-coe call-out'.split(): os.remove(f'{d}/{n}.yml')
print(len(os.listdir(d)))
