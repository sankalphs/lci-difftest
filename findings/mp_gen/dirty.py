import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
F = {'.gitattributes': '* text=auto eol=lf\ndist/** -diff linguist-generated=true\nbin/** binary\n', '.gitignore': 'node_modules/\n*.log\n'}
J, CO = [], '- uses: actions/checkout@v5\n'
for n in ('edit', 'rename', 'deldist', 'newfile', 'chmod', 'link', 'bothyml', 'deleted', 'moved', 'forced', 'crlf', 'nul'):
    d = {'edit': 'dist/index.js', 'forced': 'x.log'}.get(n, 'index.js')
    F[f'{n}/action.yml'] = f'name: {n}\nruns: {{ using: node24, main: {d} }}\n'
    F[f'{n}/{d}'] = f"console.log('DIFF::{n}=old')\n"
    J.append(f'- uses: ./{n}\n  id: {n}\n  continue-on-error: true\n- run: echo "DIFF::{n}.o=${{{{ steps.{n}.outcome }}}}"\n')
F['chmod/action.yml'] = 'name: c\nruns:\n  using: composite\n  steps:\n    - run: chmod/t.sh\n      shell: bash\n'
F['chmod/t.sh'] = '#!/bin/sh\necho "DIFF::chmod=ran"\n'
J.append('- run: git status --short | sed "s/^/ST /"; ls -la */ | grep -v "^[dt]" | awk "{print \\$1, \\$NF}"\n')
F['.github/workflows/ci.yml'] = wf('ci', {'t': 'steps:\n' + '\n'.join('  ' + l for l in (CO + ''.join(J)).split('\n'))})
write('mp-dirty', F, {'lci_args': ['--isolate']})
