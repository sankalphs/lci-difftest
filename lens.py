import hashlib, os, sys
for n in sys.argv[1:]:
    v = os.environ.get(n, '').encode('utf-8')
    h = hashlib.sha256(v).hexdigest()[:10].translate(str.maketrans('abcdef', 'ghirst'))
    print('DIFF::len_' + n.lower().replace('vl_', '') + '=' + str(len(v)) + ':' + h, flush=True)
