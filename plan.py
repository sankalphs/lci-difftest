# Finds the packages of the monorepo and writes a build matrix (dynamic matrix from a script).
import json, os, pathlib
pk = []
for d in sorted(pathlib.Path('pkgs').iterdir(), reverse=True):
    m = json.loads((d / 'pkg.json').read_text(encoding='utf-8'))
    pk.append({'name': m['name'], 'dir': d.as_posix(), 'lang': m['lang'], 'ver': m['ver'], 'opt': m.get('opt', {})})
ch = {p['name']: str(p['name'] != 'web').lower() for p in pk}
o = open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8')
o.write('pkgs=%s\n' % json.dumps(pk))
o.write('compact=%s\n' % json.dumps({'include': pk}, separators=(',', ':')))
o.write('changes=%s\n' % json.dumps(ch))
o.write('py=%s\n' % ['3.12', '3.10'])      # python list text: single quotes
o.write('vers=[3.10, 3.9]\n')              # numbers, not strings: 3.1
o.write('names=%s\n' % ' '.join(p['name'] for p in pk))
o.write('empty=[]\nany=%s\n' % any(v == 'true' for v in ch.values()))  # Python True
o.write('pretty<<X\n%s\nX\n' % json.dumps({'pkg': [p['name'] for p in pk], 'mode': ['a&b', '<all>']}, indent=2))
o.write('one=%s\n' % json.dumps(pk[0]))
