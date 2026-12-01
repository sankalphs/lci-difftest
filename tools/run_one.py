"""Runs one test file; the "time" is the number of asserts so that it is stable."""
import json, os, sys, unittest
sys.path.insert(0, os.getcwd()); f = sys.argv[1]; mod = f[:-3].replace('/', '.')
s = unittest.defaultTestLoader.loadTestsFromName(mod); n = s.countTestCases()
r = unittest.TextTestRunner(verbosity=2, stream=sys.stdout).run(s)
base = os.path.basename(f)[:-3]; os.makedirs('out/junit', exist_ok=True)
json.dump({f: n * 10 + len(base)}, open('out/timings-%s.json' % base, 'w'))
open('out/junit/%s.xml' % base, 'w').write('<testsuite tests="%d">%s</testsuite>\n' % (n, '<failure/>' * len(r.failures + r.errors)))
open('out/junit/%s.tmp' % base, 'w').write('x')
for t, tb in r.failures:
    print('::error file=%s,title=%s::%s' % (f, t.id().split('.')[-1], tb.strip().splitlines()[-1]))
sys.exit(0 if r.wasSuccessful() else 5 if r.errors else 3)
