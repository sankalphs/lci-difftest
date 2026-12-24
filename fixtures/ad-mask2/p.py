B = 'Bearer' + ' '
J = 'ey' + 'JhbGciOi'
S = '"' + "'" + ';,<>()[]{}|&`=:/\\#%@!?*$^~+._-'
for i, c in enumerate(S):
    print('DIFF::b%02d_%s=[%sab%scd] .' % (i, hex(ord(c)), B, c))
    print('DIFF::j%02d_%s=[%sab%scd] .' % (i, hex(ord(c)), J, c))
for k, v in {'bq': B + '"ab cd"', 'bq2': B + "'ab'", 'be': B + '\u00e9x', 'bnb': B + 'ab\u00a0cd', 'json': '{"Authorization":"' + B + 'abc.def","x":1}', 'json2': '{"token":"' + J + 'abc","x":1}', 'hdr': '-H "Authorization: ' + B + 'abc" https://h', 'b1': B + 'a', 'two': B + B + 'x'}.items():
    print('DIFF::' + k + '=[' + v + '] .')
