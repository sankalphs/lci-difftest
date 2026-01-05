# check local links; writes GCC like messages
import re, glob, os, sys
bad = 0
for f in sorted(glob.glob('book/*.md')):
    for i, l in enumerate(open(f, encoding='utf-8'), 1):
        for m in re.finditer(r'\]\(([^)#]+)\)', l):
            if not os.path.exists(os.path.join('book', m[1])):
                print('%s:%d:%d: error: link target %s does not exist' % (f, i, m.start() + 1, m[1])); bad = 1
sys.exit(bad)
