exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-min-ctrshell/'
shutil.rmtree(base,ignore_errors=True)
S={'abs_ctr':'/bin/ash -e {0}','abs_both':'/bin/sh -e {0}','name':'ash -e {0}','busybox':'busybox sh -e {0}','busybox_abs':'/bin/busybox sh -e {0}','missing':'/bin/nope {0}'}
y='on: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    container: alpine:3.20\n    steps:\n'
for k,s in S.items(): y+="      - id: %s\n        continue-on-error: true\n        shell: %s\n        run: echo tested\n"%(k,s)
y+='      - run: |\n'+''.join("          echo 'DIFF::%s=${{ steps.%s.outcome }}'\n"%(k,k) for k in S)
w(base+'.github/workflows/ci.yml',y)
