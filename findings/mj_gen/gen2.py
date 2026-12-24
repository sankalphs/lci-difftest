import os,json,shutil,sys
exec(open('gen1.py').read().split('# --- mj-names')[0])
src=open('gen1.py').read(); s=src.index('names={'); e=src.index("mk='''"); exec(src[s:e])
base=F+'mj-wf/'
shutil.rmtree(base,ignore_errors=True)
SNIP='''    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - env:
          W: ${{ github.workflow }}
          R: ${{ github.workflow_ref }}
          J: ${{ job.workflow_file_path }}
        run: |
          echo "DIFF::w=$W"
          echo "DIFF::r=$R"
          echo "DIFF::j=$J"
          echo "DIFF::gw=$GITHUB_WORKFLOW"
          echo "DIFF::gwr=$GITHUB_WORKFLOW_REF"
'''
files={'plain':'plain.yml','sp':'a b.yml','dol':'$(echo x).yml','sq':"it's.yml",'dq':'say "hi".yml','hash':'#x.yml','dash':'-x.yml','uni':'\u00fcn\u00ef.yml','pct':'p%20q.yml','lead':' lead.yml','amp':'a&b;c.yml','upper':'UP.YML','yamlU':'x.Yaml','dot':'.hidden.yml','only':'.yml','bs':'b\\s.yml','at':'x@y.yml','star':'s*.yml','brace':'{a}.yml','colon':'c:d.yml','bt':'`x`.yml','nl':'n\nl.yml','tab':'t\tb.yml','trail':'x.yml ','bak':'x.yml.bak','emoji':'\U0001f600.yml','br':'[z].yml','q':'q?.yml','eq':'k=v.yml','plus':'a+b.yml','comma':'a,b.yaml','lt':'<x>.yml','excl':'!x.yml','long':'L'*180+'.yml','esc':'e\x1b[31m.yml','nfd':'e\u0301.yml','nfc':'\u00e9.yml'}
bad=('.yml ','bak')
for k,n in files.items():
    w(base+'.github/workflows/'+n, 'on: push\njobs:\n  j_%s:\n'%k+SNIP)
