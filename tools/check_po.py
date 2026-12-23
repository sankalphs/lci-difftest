import re, sys
from babel.messages.pofile import read_po

bad = 0
for p in sys.argv[1:]:
    for m in read_po(open(p, "rb")):
        ids = m.id if isinstance(m.id, tuple) else (m.id,)
        out = m.string if isinstance(m.string, tuple) else (m.string,)
        for s in out:
            if m.id and s and set(re.findall(r"%\(\w+\)\w", s)) != set(re.findall(r"%\(\w+\)\w", ids[-1])):
                print("::error file=%s,line=%d,title=placeholder::%s" % (p, m.lineno, m.id)); bad += 1
print("DIFF::badpo=%d" % bad)
sys.exit(1 if bad else 0)
