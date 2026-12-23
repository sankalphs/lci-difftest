"""NU: @actions/workflow-parser on the workflow and action files of a fixture (validity)"""
import sys,os,glob
os.environ.setdefault('PXDIR','/path/to/work')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/px_fuzz')
import pxlib
for fx in sys.argv[1:]:
    d=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/fixtures/'+fx+'/.github/'
    c={os.path.basename(f):open(f).read() for f in glob.glob(d+'workflows/*.yml')}
    a={f.split('/')[-2]:open(f).read() for f in glob.glob(d+'actions/*/action.yml')}
    bad=[(k,v.get('msg')) for o in (pxlib.oracle(c),pxlib.oracle(a,'action')) for k,v in sorted(o.items()) if not v['ok']]
    print(fx,len(c),len(a),bad)
