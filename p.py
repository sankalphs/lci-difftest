import sys
def p(s): sys.stdout.write(s + '\n'); sys.stdout.flush()
# dummy masks
p('::add-mask::sq%25uare')            # masks "sq%uare"
p('::add-mask::two%0Alines')          # masks both lines
p('::add-mask::semi;co,ma:x')
p('::add-mask::back\\slash')
p('::add-mask::uml\u00e4ut')
C = ['sq%25uare', 'sq%uare', 'sq%2525uare', 'two', 'lines', 'two%0Alines', 'two%250Alines', 'x%0Atwo%0Ay', 'semi;co,ma:x', 'semi%3Bco%2Cma%3Ax', 'back\\slash', 'back\\\\slash', 'uml\u00e4ut', 'umla\u0308ut', 'a%0Dsemi;co,ma:x', 'UMLÄUT']
for i, c in enumerate(C):
    p('::notice title=t%02d %s::m%02d [%s] .' % (i, c, i, c))
    p('n%02d ##[warning]w%02d [%s] .' % (i, i, c))
    p('DIFF::p%02d=[%s] .' % (i, c))
