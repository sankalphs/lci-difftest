import sys,pathlib
o=pathlib.Path(sys.argv[1])
for f in sorted(pathlib.Path('docs').glob('*.md')):
    t=f.read_text().splitlines()
    (o/(f.stem+'.html')).write_text('\n'.join('<h1>%s</h1>'%l[2:] if l.startswith('# ') else '<p>%s</p>'%l for l in t if l)+'\n')
