import sys, time, json, base64
from base import w, esc, mask
import subprocess
def crossbuf():                      # stdout and stderr, block-buffered secret pieces
    mask('crossing-secret-1'); w('x crossing-sec', .3); sys.stderr.write('mid\n'); sys.stderr.flush(); w('ret-1 y\n')
def children():
    mask('child-secret-22'); subprocess.run(['sh', '-c', 'printf child-sec; sleep 0.3; printf "ret-22\\n"'])
def slow():                          # one byte at a time
    mask('slow-secret-333')
    for c in 'a slow-secret-333 b\n': w(c, .01)
def longml():
    k = '-----BEGIN KEY-----\n' + '\n'.join('QUJDREVG%02d/+%s' % (i, 'x' * 50) for i in range(5)) + '\n-----END KEY-----\n'
    mask(k); w(k); w(k.replace('\n', ' ') + '\n'); w(json.dumps({'key': k}) + '\n'); w(base64.b64encode(k.encode()).decode() + '\n')
    w(k.replace('\n', '\\n') + '\n'); w('::error::bad key ' + esc(k) + '\n'); w(k.split('\n')[1][3:] + '\n')
def jsonsec():
    s = json.dumps({'user': 'svc', 'pass': 'p/w%x'}, indent=2); mask(s); w(s + '\n'); w(json.dumps(json.loads(s)) + '\n'); w('{}\n')
def big():
    s = 'B1g' * 30000; mask(s); w('<' + s + '>\n'); w('::error::' + s + '\n'); w('<' + s[:-1] + '>\n')
def longline():
    s = 'edge-secret-4444'; mask(s)
    for n in (65520, 65528, 65535, 65536, 131060): w('1' * n + s + '2' * 20 + '\n')
    w('1' * 65530 + ' ::error::' + s + '\n')
    w('1' * 70000 + '##[error]' + s + '\n'); w('1' * 70000 + '##[group]' + s + '\n##[endgroup]\n')
def pats():
    for x in ('pwd=abc;x', 'password="a b" z', 'https://u:p%40w@h/x', 'Authorization: Bearer abc.def', 'x-access-token:' + 'gh' + 's_' + 'a' * 36 + '@github.com', '\x1b[31mpassword=abc\x1b[0m end', 'password=a%3Bb', '::error::password=a%3Bb c%0Ax', '::error::https://u:p%2540w@h/x', '::notice::Bearer%0Aabc', '::error::pwd=a%0Ab', 'pwd=é😀x y'): w(x + '\n')
def emo():
    mask('sé😀cret'); w('a sé😀cret b\n')
    for c in 'sé😀cret\n'.encode(): w(bytes([c]), .01)
def unesc():
    mask('un%es/c'); w('::warning::A un%es/c B\n::warning::A un%25es/c B\n::group::un%25es/c\n::endgroup::\n')
    w('::set-output name=a::un%25es/c\n::foo::un%25es/c\n::stop-commands::un%25es/c\n::un%es/c::\n::un%25es/c::\nz\n')
def fail():
    mask('un%es/c'); w('::set-env name=a::un%25es/c\n::echo::un%25es/c\n::save-state::un%25es/c\n')
def titles():
    mask('ti:tl/e%x'); w('::error title=ti%3Atl/e%25x,file=f%3Ag::msg\n')
def endpart():
    mask('partend/%1'); w('::error::partend/%251')
if __name__ == '__main__':
    k = sys.argv[1]; print('@@' + k, flush=True); time.sleep(.3); globals()[k]()
