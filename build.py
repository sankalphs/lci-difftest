import hashlib, os, sys, zipfile, pypandoc, glob
def d(k, v): print('DIFF::%s=%s' % (k, v))
src = sorted(glob.glob('book/*.md'))
raw = glob.glob('book/*.md')
d('order', ','.join(map(os.path.basename, src)))
os.makedirs('out', exist_ok=True)
sha = lambda b: hashlib.sha256(b).hexdigest()[:16]
for to, ext, extra in (('html5', 'html', ['-s', '--toc', '--mathml', '--embed-resources', '--resource-path=book']), ('docx', 'docx', ['--resource-path=book']), ('epub3', 'epub', ['--resource-path=book']), ('man', '1', ['-s']), ('latex', 'tex', ['-s']), ('typst', 'typ', ['-s']), ('plain', 'txt', [])):
    out = 'out/book.' + ext
    pypandoc.convert_file(src, to, outputfile=out, extra_args=extra + sys.argv[1:])
    b = open(out, 'rb').read()
    d(ext, sha(b))
    if ext in ('docx', 'epub'):
        z = zipfile.ZipFile(out)
        d(ext + '.dates', sorted({i.date_time for i in z.infolist()}))
        d(ext + '.files', sha('\n'.join(z.namelist()).encode()))
