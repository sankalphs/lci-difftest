"""Generate .github/workflows/cache.yml (run: python gen.py)."""
import os

K = '${{ runner.os }}-${{ github.sha }}-${{ github.run_attempt }}'
ROOTS = ['c', 'x', 'xc', 'xl', 'xt']  # main, links/junctions, long path, trailing names
MK = {'c': 'main', 'x': 'extra', 'xc': 'cyc', 'xl': 'long', 'xt': 'trail'}
# over-cases: name -> OS condition ('' = both)
OVER = {'o1': '', 'o2': '', 'o3': 'Linux', 'o4': 'Linux', 'o5': 'Linux', 'o6': '', 'o9': 'Linux', 'o11': 'Windows'}


def cond(os_):
    return f"\n        if: runner.os == '{os_}'" if os_ else ''


def head(name, needs=''):
    n = f'\n    needs: {needs}' if needs else ''
    return f"""  {name}:{n}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
"""


s = ['name: vf-cache\non: push\njobs:\n']
j = head('save')
j += """      - run: echo "DIFF::umask=$(umask)"
"""
for r in ROOTS:
    j += f"""      - name: mk {r}
        id: mk_{r}
        continue-on-error: true
        run: python mk.py {MK[r]} {r}
      - run: echo "DIFF::mk_{r}=${{{{ steps.mk_{r}.outcome }}}}"; python man.py src {r}
      - name: save {r}
        id: sv_{r}
        continue-on-error: true
        uses: actions/cache/save@v4
        with:
          path: {r}
          key: vf-{r}-{K}
      - run: echo "DIFF::save_{r}=${{{{ steps.sv_{r}.outcome }}}}"
"""
for o, os_ in OVER.items():
    j += f"""      - run: python mk.py ent {o} {o}{cond(os_)}
      - name: save {o}{cond(os_)}
        uses: actions/cache/save@v4
        with:
          path: {o}
          key: vf-{o}-{K}
"""
# same-job restore of every root
for r in ROOTS:
    j += f"""      - run: python fsops.py rm {r}
      - name: restore same {r}
        id: rs_{r}
        continue-on-error: true
        uses: actions/cache/restore@v4
        with:
          path: {r}
          key: vf-{r}-{K}
      - run: echo "DIFF::same_{r}=${{{{ steps.rs_{r}.outcome }}}}/${{{{ steps.rs_{r}.outputs.cache-hit }}}}"; python man.py same {r}
"""
j += f"""      - if: always()
        run: python fsops.py rm {' '.join(ROOTS)} {' '.join(OVER)} vf_out
"""
s.append(j)

j = head('next', 'save')
for r in ROOTS:
    j += f"""      - run: python fsops.py rm {r}
      - name: restore next {r}
        id: rn_{r}
        continue-on-error: true
        uses: actions/cache/restore@v4
        with:
          path: {r}
          key: vf-{r}-{K}
      - run: echo "DIFF::next_{r}=${{{{ steps.rn_{r}.outcome }}}}/${{{{ steps.rn_{r}.outputs.cache-hit }}}}"; python man.py next {r}
"""
j += f"""      - if: always()
        run: python fsops.py rm {' '.join(ROOTS)} vf_out
"""
s.append(j)

j = head('over', 'save')
for o, os_ in OVER.items():
    j += f"""      - run: python fsops.py rm {o} vf_victim3.txt vf_victim5 vf_victim11; python mk.py pre {o} {o}; python man.py pre{o} {o}{cond(os_)}
      - name: restore over {o}
        id: ro_{o}
        continue-on-error: true{cond(os_)}
        uses: actions/cache/restore@v4
        with:
          path: {o}
          key: vf-{o}-{K}
      - name: show {o}{cond(os_)}
        run: |
          echo "DIFF::over_{o}=${{{{ steps.ro_{o}.outcome }}}}/${{{{ steps.ro_{o}.outputs.cache-hit }}}}"
          python man.py {o} {o} vf_victim3.txt vf_victim5 vf_victim11
"""
j += f"""      - if: always()
        run: python fsops.py rm {' '.join(OVER)} vf_victim3.txt vf_victim5 vf_victim11
"""
s.append(j)

os.makedirs('.github/workflows', exist_ok=True)
open('.github/workflows/cache.yml', 'w', newline='\n').write('\n'.join(s))
