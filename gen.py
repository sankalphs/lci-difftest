"""Generates ul-entry2: runs.main / runs.post path forms with trailing separators and dots.
Run from this folder: python gen.py"""
import os

A = '.github/actions'


def w(path, text):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', newline='\n', encoding='utf-8') as f:
        f.write(text)


RAN = "console.log('DIFF::' + process.env.UL_CASE + '.' + (require('path').basename(process.argv[1]).startsWith('post') ? 'post' : 'ran') + '=yes');\n"
CASES = {
    't_slash': ('index.js/', None),
    't_slash2': ('index.js//', None),
    't_dotend': ('index.js/.', None),
    't_dot': ('index.js.', None),
    't_bs': ('index.js\\\\', None),
    't_dirslash': ('sub/', None),
    't_postslash': ('index.js', 'post.js/'),
    't_postok': ('index.js', 'post.js'),
}
for case, (main, post) in CASES.items():
    y = f'name: {case}\ndescription: d\nruns:\n  using: node24\n  main: "{main}"\n'
    if post:
        y += f'  post: "{post}"\n'
    w(f'{A}/{case}/action.yml', y)
    w(f'{A}/{case}/index.js', RAN)
    w(f'{A}/{case}/post.js', RAN)
w(f'{A}/t_dirslash/sub/index.js', RAN)

MATRIX = "    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }\n    runs-on: ${{ matrix.os }}\n"
s = 'name: t\non: push\njobs:\n  t:\n' + MATRIX + '    steps:\n      - uses: actions/checkout@v4\n'
for c in CASES:
    s += f'      - id: {c}\n        continue-on-error: true\n        uses: ./.github/actions/{c}\n        env: {{ UL_CASE: {c} }}\n'
s += '      - if: always()\n        shell: bash\n        run: |\n'
s += ''.join(f'          echo "DIFF::{c}.outcome=${{{{ steps.{c}.outcome }}}}"\n' for c in CASES)
w('.github/workflows/t.yml', s)
