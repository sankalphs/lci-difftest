"""Run the repro block of each entry of issues-ls.json and of each ls_c*.md exactly as written, each in a new empty folder.
usage: LS_WORK=<own folder> LS_BINS=<folder with bin-*/lci> ls_repro.py <build main|old|b13> [key...]"""
import glob,json,os,re,subprocess,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ls_drv as L
H=os.path.dirname(os.path.abspath(__file__)); b=sys.argv[1]; want=sys.argv[2:]
T={x['key']:x['body'] for x in json.load(open(H+'/issues-ls.json'))}
T.update({os.path.basename(p)[3:-3]:open(p).read() for p in glob.glob(H+'/ls_c*.md')})
d=f'{L.D}/b/{b}'; os.makedirs(d,exist_ok=True)
if not os.path.lexists(d+'/lci'): os.symlink(L.BIN[b],d+'/lci')
for k in want or sorted(T):
    s=re.search(r'\*\*Repro\*\*\n\n```sh\n(.*?)```',T[k],re.S)[1]
    w=f'{L.D}/x{k}{b}'; os.makedirs(w+'/w'); L.home(w+'/h'); e=L.env(w+'/h',L.D+'/t'); e['PATH']=d+':'+e['PATH']; e['LCI_ACTIONS_DIR']=L.D+'/act'
    print(f'### {b} {k}',flush=True)
    try:
        r=subprocess.run(['bash','-c',s],cwd=w+'/w',env=e,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=170); print(r.stdout[:3000],flush=True)
    except subprocess.TimeoutExpired: print('TIMEOUT')
    L.rm(w)
