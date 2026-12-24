exec(open('gen1.py').read().split('# --- mj-names')[0])
src=open('gen1.py').read(); s=src.index('names={'); e=src.index("mk='''"); exec(src[s:e])
q=lambda x: json.dumps(x,ensure_ascii=False).replace('\x7f','\\x7f').replace('\u2028','\\L').replace('\x85','\\N').replace('\ufeff','\\uFEFF')
base=F+'mj-setup/'
shutil.rmtree(base,ignore_errors=True)
for d in ('my app','it\'s','[a]','q"q','x (1)','\u00fcn\u00ef','$HOME','a,b','b\\s','-d'):
    w(base+d+'/.python-version','3.12\n'); w(base+d+'/.nvmrc','22\n'); w(base+d+'/go.mod','module x\n\ngo 1.24.0\n'); w(base+d+'/go.sum','')
    w(base+d+'/requirements.txt','six==1.16.0\n'); w(base+d+'/package.json','{"name":"x","version":"1.0.0"}'); w(base+d+'/package-lock.json','{"name":"x","version":"1.0.0","lockfileVersion":3,"packages":{"":{"name":"x","version":"1.0.0"}}}')
    w(base+d+'/a b.py','x = 1\n'); w(base+d+'/bad one.py','x=1\n')
y='on: push\njobs:\n'
def J(i): return '  %s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n      - uses: actions/checkout@v4\n'%i
def st(id,uses,w_): return "      - id: %s\n        continue-on-error: true\n        uses: %s\n        with: {%s}\n"%(id,uses,', '.join('%s: %s'%(a,q(b)) for a,b in w_.items()))
D={'sp':'my app','sq':"it's",'br':'[a]','dq':'q"q','par':'x (1)','uni':'\u00fcn\u00ef','dol':'$HOME','com':'a,b','bs':'b\\s','dash':'-d'}
y+=J('py'); ids=[]
for k,d in D.items():
    y+=st('p_'+k,'actions/setup-python@v5',{'python-version-file':d+'/.python-version','cache':'pip','cache-dependency-path':d+'/requirements.txt'}); ids.append('p_'+k)
PI={'i1':'-r "my app/requirements.txt"','i2':"-r 'my app/requirements.txt'",'i3':'-r my\\ app/requirements.txt','i4':'-r "it\'s/requirements.txt"','i5':'"six>=1.16"','i6':"'six>=1.16'",'i7':'six>=1.16','i8':'"six"  "six"','i9':'six; echo x','i10':'six # c','i11':'-r $HOME/requirements.txt','i12':'six[a]','i13':'"six','i14':'-r ./-d/requirements.txt'}
for k,v in PI.items(): y+=st(k,'actions/setup-python@v6',{'python-version':'3.12','pip-install':v}); ids.append(k)
y+='      - run: |\n'+''.join("          echo 'DIFF::%s=${{ steps.%s.outcome }}'\n"%(i,i) for i in ids)
y+=J('node'); ids=[]
for k,d in D.items():
    y+=st('n_'+k,'actions/setup-node@v4',{'node-version-file':d+'/.nvmrc','cache':'npm','cache-dependency-path':d+'/package-lock.json'}); ids.append('n_'+k)
    y+=st('g_'+k,'actions/setup-go@v5',{'go-version-file':d+'/go.mod','cache-dependency-path':d+'/go.sum'}); ids.append('g_'+k)
y+='      - run: |\n'+''.join("          echo 'DIFF::%s=${{ steps.%s.outcome }}'\n"%(i,i) for i in ids)
y+=J('black')+'      - uses: actions/setup-python@v5\n        with: {python-version: "3.12"}\n'; ids=[]
BL={'b1':('my app/a b.py','--check'),'b2':('"my app/a b.py"','--check'),'b3':('./my?app','--check'),'b4':('"my app"','--check --exclude "bad one"'),'b5':("it\\'s",'--check'),'b6':('"[a]"','--check --exclude bad'),'b7':('$HOME/none','--check'),'b8':('"-d/a b.py"','--check')}
for k,(a,b) in BL.items(): y+=st(k,'psf/black@stable',{'src':a,'options':b,'version':'24.10.0'}); ids.append(k)
y+='      - run: |\n'+''.join("          echo 'DIFF::%s=${{ steps.%s.outcome }}'\n"%(i,i) for i in ids)
w(base+'.github/workflows/ci.yml',y)

base=F+'mj-match/'
shutil.rmtree(base,ignore_errors=True)
nm=dict(names); nm['hidd']='.github/a b.txt'; nm['sub']='s p/x y.txt'
for k,n in nm.items(): w(base+'f/'+n,k)
w(base+'m.json',json.dumps({'problemMatcher':[{'owner':'mj','pattern':[{'regexp':'^M (.+):(\\d+):(\\d+): (error|warning) (\\S+) (.+)$','file':1,'line':2,'column':3,'severity':4,'code':5,'message':6}]},{'owner':'mq','pattern':[{'regexp':'^Q "(.*)" (\\d+) (.+)$','file':1,'line':2,'message':3}]}]}))
w(base+'names.json',json.dumps(nm))
ks=[k for k in nm if '\n' not in nm[k] and '\r' not in nm[k]]
y='on: push\njobs:\n'
for ji in range(0,len(ks),20):
  y+=J('m%d'%(ji//20))+"      - run: echo '::add-matcher::m.json'\n"
  for gi in range(ji,min(ji+20,len(ks)),9):
    y+="      - run: |\n          python3 - <<'P'\n          import json\n          N=json.load(open('names.json'))\n          for i,k in enumerate(%s): print('M f/%%s:%%d:2: warning C1 msg %%s' %% (N[k],i+1,k))\n          P\n"%json.dumps(ks[gi:min(gi+9,ji+20)])
  y+="      - run: |\n          python3 - <<'P'\n          import json,os\n          N=json.load(open('names.json'))\n          for i,k in enumerate(%s): print('Q \"%%s\" %%d abs %%s' %% (os.path.abspath('f/'+N[k]),i+1,k))\n          P\n"%json.dumps(ks[ji:ji+9])
y+=J('c')
esc="s.replace('%','%25').replace('\\r','%0D').replace('\\n','%0A').replace(':','%3A').replace(',','%2C')"
for gi in range(0,45,9):
    y+="      - run: |\n          python3 - <<'P'\n          import json\n          N=json.load(open('names.json'))\n          for i,k in enumerate(%s):\n              s='f/'+N[k]; print('::notice file=%%s,line=%%d,title=t %%s::m %%s' %% (%s,i+1,k,k))\n          P\n"%(json.dumps(list(nm)[gi:gi+9]),esc)
w(base+'.github/workflows/ci.yml',y)
