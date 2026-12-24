import os
import json,sys
sys.path.insert(0,'.')
import dsl,e_inv
mode=sys.argv[1] if len(sys.argv)>1 else 'default'
G=json.load(open(os.environ['ROOT'] + '/out/ms-cat-inv/gh_all.json')); L=json.load(open(os.environ['DT'] + '/res/inv-%s.json'%mode))
for e in dsl.ENTRIES:
    if e['kind']!='file': continue
    g=G.get(e['id']+e.get('ext','.yml')); l=L[e['id']]
    gs='norun' if not g else ('invalid' if not g['jobs'] else g['c'])
    if l['err'] and l['err']['code'].startswith('config'): ls='invalid'
    elif l['exit']==0: ls='success' if any(v[0]=='success' for v in l['jobs'].values()) else 'norun'
    else: ls='failure' if l['exit']==1 else 'exit%s'%l['exit']
    x='' if (gs==ls and (not g or gs=='invalid' or g['m']==l['m'])) else '  <<<<'
    if '-v' in sys.argv or x:
        print(e['id'],e['text'][:70],'| GH',gs,g and g['m'] or '','| lci',ls,l['m'] or '',(l['err'] or {}).get('message','')[:150] if ls!='success' else '', (l['warnings'] or [''])[0][:120],x)
