import os, sys
sys.stdout.reconfigure(encoding='utf-8')
# Fake values only, built at run time.
A = 'aB3dE5fG7hJ9kL1mN2pQ4rS6tU8vW0xY2zA4cE6g'
V = {
    'url': 'https://vluser:vlP4ss-x9@example.invalid/path',
    'ghp': 'gh' + 'p_' + A[:36],
    'npm': 'np' + 'm_' + A[:36],
    'jwt': 'eyJhbGciOiJIUzI1NiJ9' + '.' + 'eyJ2bCI6MX0' + '.' + A[:20] + ' tail',
    'bearer': 'Bearer ' + 'vl-bearer-' + A[:12] + ' tail',
    'pw': 'password=vl-pw-1 tail',
}
for k, v in V.items():
    print(f'DIFF::{k}=[{v}]', flush=True)
    print(f'DIFF::err_{k}=[{v}]', file=sys.stderr, flush=True)
print('::warning::ann url ' + V['url'], flush=True)
print('::warning::ann tok ' + V['ghp'], flush=True)
with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    f.write('o_url=' + V['url'] + '\n')
    f.write('o_tok=' + V['ghp'] + '\n')
    f.write('o_pw=' + V['pw'] + '\n')
    f.write('o_plain=vl-plain\n')
