import json
A = 'aB3dE6gH9jK2mN5pQ8sT1vW4yZ7bC0eF3hJ6'
assert len(A) == 36
t = 'gh' + 's_' + A
C = {'plain': t, 'dotend': t + '.', 'dash': t + '.-x', 'slash': t + '.a/b', 'plus': t + '.a+b', 'eq': t + '.a=b', 'tilde': t + '.a~b', 'colon': t + '.a:b', 'comma': t + '.a,b',
     'two': t + '..x', 'three': t + '.a.b.c', 'dashin': t + '.a-b.c', 'uni': t + '.\u00e9z', 'quote': t + '."x"', 'under': t + '._x_', 'at': t + '.a@b', 'zwj': t + '.a\u200db', 'paren': t + '.(a)', 'pct': t + '.a%b', 'long': t + '.' + 'x' * 40 + '-y',
     'jwt': 'ey' + 'JhbGciOi' + 'x.y.z', 'jwtshort': 'ey' + 'JhbGciOi', 'jwtq': '"ey' + 'JhbGciOi' + 'x" y', 'jwtu': '_ey' + 'JhbGciOi' + 'x', 'bearer': 'Bearer' + ' ab"c;d', 'bearernl': 'Bearer' + '\tab', 'bearer2': 'x-Bearer' + ' ab', 'bearerlow': 'bearer' + ' ab',
     'pwdq': 'pwd' + '="a b" c', 'pwdq1': 'pwd' + "='a b' c", 'pwdsp': 'pwd' + '= ab', 'pwdsemi': 'password' + '=;x', 'pwdamp': 'password' + '=a&b=c', 'pwdopen': 'password' + '="ab', 'pwdcase': 'PassWord' + '=ab', 'pwdcolon': 'password' + ': ab', 'pwdnest': 'password' + '=password' + '=ab',
     'url': 'https://' + 'u:p' + '@h/x', 'urlnouser': 'https://' + ':p' + '@h/x', 'urlat': 'https://' + 'u:p@q' + '@h/x', 'urlpct': 'https://' + 'u%40x:p%2F' + '@h', 'urlslash': 'https://' + 'u:p/q' + '@h', 'urlproto': 'postgres://' + 'u:p' + '@h', 'urlempty': 'https://' + 'u:' + '@h'}
for k, v in C.items():
    print('DIFF::' + k + '=[' + v + ']')
