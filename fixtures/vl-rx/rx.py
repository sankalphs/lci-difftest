import sys
sys.stdout.reconfigure(encoding='utf-8')
def p(k, v):
    print(f'DIFF::{k}=[{v}]', flush=True)
def raw(v):
    print('vlraw ' + v, flush=True)
A = 'aB3dE5fG7hJ9kL1mN2pQ4rS6tU8vW0xY2zA4cE6g'  # fake random alnum
cases = [
    ('url1', 'https://vluser:vlP4ss-x9@example.invalid/path'),
    ('url2', 'http://u:p@h.invalid'),
    ('url3', 'https://vluser@example.invalid/x'),
    ('url4', 'git+https://vluser:vlP4ss-x9@example.invalid/r.git'),
    ('url5', 'ftp://a:vlftp-pw7@h.invalid/'),
    ('url6', 'vluser:vlP4ss-x9@example.invalid'),
    ('url7', 'https://vluser:vl%40pw@example.invalid'),
    ('url8', 'https://:vltok-only@example.invalid'),
    ('url9', 'see https://vluser:vlP4ss-x9@example.invalid/x?y=1 end'),
    ('url10', 'redis://default:vlRedisPw1@h.invalid:6379'),
    ('url11', 'https://x-access-token:vlTok' + A[:20] + '@github.com/o/r'),
    ('pw1', 'Password: vl-colon-pw'),
    ('pw2', '"password":"vl-json-pw"'),
    ('pw3', 'PASSWORD=vl-up-pw;Server=x'),
    ('pw4', 'pwd=vl-pwd-1;uid=sa'),
    ('pw5', 'password=vl-pw-sp and more'),
    ('pw6', 'db_password=vl-dbpw'),
    ('pw7', 'user_pwd=vl-upwd'),
    ('pw8', 'Server=tcp:x;User ID=sa;Password=vl-conn-pw;Encrypt=true'),
    ('pw9', "password='vl quoted pw'"),
    ('pw10', '--password vl-flag-pw'),
    ('pw11', 'password=vl-amp-pw&user=bob'),
    ('pw12', 'x password=a'),
    ('pw13', 'pwd=;next'),
    ('pw14', 'PassWord=vlMixed'),
    ('pw15', 'password="vl dq pw";x=1'),
    ('pw16', 'pass:password=abc'),
    ('jwt1', 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9' + '.' + 'eyJzdWIiOiJ2bC1mYWtlIiwibmFtZSI6InZsIn0' + '.' + A[:43]),
    ('jwt2', 'Bearer ' + 'eyJhbGciOiJub25lIn0' + '.' + 'eyJ2bCI6MX0' + '.'),
    ('ghp', 'gh' + 'p_' + A[:36]),
    ('gho', 'gh' + 'o_' + A[:36]),
    ('ghs', 'gh' + 's_' + A[:36]),
    ('ghu', 'gh' + 'u_' + A[:36]),
    ('ghr', 'gh' + 'r_' + A[:36]),
    ('ghpat', 'github' + '_pat_' + A[:22] + '_' + (A + A)[:59]),
    ('ghs_old', 'v1.' + 'a' * 0 + '0123456789abcdef0123456789abcdef01234567'),
    ('npm', 'np' + 'm_' + A[:36]),
    ('aws', 'AK' + 'IA' + 'VLFAKE0123456789'[:16]),
    ('sas1', 'https://vlacct.blob.core.windows.net/c/b?sv=2022-11-02&ss=b&srt=sco&sp=rl&se=2030-01-01T00:00:00Z&sig=' + 'vlFakeSig0123' + '%2BAbC%3D'),
    ('sas2', 'sig=' + 'vlFakeSig0123AbCdEf%2Fx%3D'),
    ('sas3', 'SharedAccessSignature=sv=2022-11-02&sig=' + 'vlFakeSig9'),
    ('azkey', 'DefaultEndpointsProtocol=https;AccountName=vlacct;AccountKey=' + (A * 3)[:86] + '==;EndpointSuffix=core.windows.net'),
    ('slack', 'xo' + 'xb-' + '123456789012-123456789012-' + A[:24]),
    ('basic', 'Authorization: Basic ' + 'dmx1c2VyOnZscGFzcw=='),
    ('bearer', 'Authorization: Bearer vl-bearer-tok-' + A[:20]),
    ('apikey', 'api_key=vl-apikey-1'),
    ('secret', 'client_secret=vl-cs-1'),
    ('token', 'token=vl-tok-1'),
]
for k, v in cases:
    p(k, v)
for k, v in cases[:3] + cases[11:16]:
    raw(v)
