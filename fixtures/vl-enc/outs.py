import base64, os, urllib.parse
E = os.environ
s = E['VL_B1']
b = s.encode()
o = {
    'o_raw': s,
    'o_b64': base64.b64encode(b).decode(),
    'o_b64nl': base64.b64encode(b + b'\n').decode(),
    'o_pre1': base64.b64encode(b'a' + b).decode(),
    'o_up': s.upper(),
    'o_url': urllib.parse.quote(E['VL_URL'], safe=''),
    'o_json': E['VL_JSON'].replace('\\', '\\\\').replace('"', '\\"').replace('\t', '\\t'),
    'o_part': s[:4],
    'o_plain': 'vl-not-secret',
}
with open(E['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    for k, v in o.items():
        f.write(f'{k}={v}\n')
for k, v in o.items():
    print(f'DIFF::len_{k}={len(v)}', flush=True)
