import pathlib, sys
bad = [str(p) for p in pathlib.Path('.').rglob('*.py') if '\t' in p.read_text()]
print('DIFF::lint.bad=%s' % bad); sys.exit(bool(bad))
