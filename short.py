import base64, os, sys
sys.stdout.reconfigure(encoding='utf-8')
def p(k, v):
    print(f'DIFF::{k}=[{v}]', flush=True)
E = os.environ
b64 = lambda b: base64.b64encode(b).decode()
for n in ('VL_S1', 'VL_S2', 'VL_S3', 'VL_W'):
    s = E[n]; k = 'x' + str(['VL_S1', 'VL_S2', 'VL_S3', 'VL_W'].index(n))
    p(k + '_word', 'pre' + s + 'post')
    p(k + '_b64', b64(s.encode()))
    p(k + '_b64nl', b64(s.encode() + b'\n'))
    p(k + '_pre1', b64(b'a' + s.encode()))
    p(k + '_up', s.upper())
    p(k + '_hexlen', str(len(b64(s.encode()))))
p('w_words', 'rebuild building builder Build BUILD')
p('w_b64shift1', b64(b'uild'))
p('w_b64shift2', b64(b'ild'))
p('w_plain_ild', 'aWxk')
