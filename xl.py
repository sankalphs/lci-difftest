import os, json, sys
c = os.environ.get('XL', 'nocase')
def P(k, v): print('DIFF::%s.%s=%s' % (c, k, v), flush=True)
what = sys.argv[1]
if what == 'inputs':
    P('inputs', json.dumps(json.loads(os.environ['J']), sort_keys=True))
    P('ienv', json.dumps({k: v for k, v in sorted(os.environ.items()) if k.upper().startswith('INPUT_')}))
elif what == 'val':
    v = os.environ.get('V')
    P(sys.argv[2], json.dumps(v))
elif what == 'cwd':
    P(sys.argv[2], json.dumps(os.path.basename(os.getcwd())))
elif what == 'envs':
    for k in sys.argv[2:]:
        P('env_' + k, json.dumps(os.environ.get(k)))
