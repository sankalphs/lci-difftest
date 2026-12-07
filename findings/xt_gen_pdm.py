"""Generate xt-py-pdm: pdm-project/setup-pdm (remote JS action with its own setup-python installer)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xt_gen_js import w, wf  # noqa: E402

# Linux only: on Windows setup-pdm misses lci's tool cache layout and runs the
# python-versions installer (setup.ps1) on the host.
MATRIX = '''
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: bash
'''
from xt_gen_py import lib, pparse  # noqa: E402


def pdm():
    fx = 'xt-py-pdm'
    w(fx, '.gitignore', '.venv\n__pycache__\n*.log\n.pdm-python\n')
    w(fx, 'pyproject.toml', '''
        [project]
        name = "textkit"
        version = "0.1.0"
        requires-python = ">=3.10"
        dependencies = ["python-slugify>=8"]

        [dependency-groups]
        dev = ["pytest>=8"]

        [tool.pdm]
        distribution = true

        [tool.pdm.scripts]
        hello = {cmd = ["python", "-c", "import textkit; print('DIFF::hello=' + textkit.slug('A B'))"]}
        bad = {cmd = ["python", "-c", "import sys; sys.exit(3)"]}
        envcheck = {shell = "echo DIFF::script_env=$GREETING", env = {GREETING = "from-pdm"}}

        [build-system]
        requires = ["pdm-backend"]
        build-backend = "pdm.backend"
    ''')
    lib(fx, 'textkit')
    setup = r"""
      - uses: actions/checkout@v4
      - id: pdm
        uses: pdm-project/setup-pdm@v4
        with:
          python-version: '3.12'
          version: 2.22.3
          cache: false
"""
    wf(fx, r"""
        name: ci
        on: push
        env:
          PYTHONUTF8: '1'
        jobs:
          check:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - run: |
                  echo "DIFF::out_python_version=${{ steps.pdm.outputs.python-version }}"
                  echo "DIFF::out_pdm_version=${{ steps.pdm.outputs.pdm-version }}"
                  echo "DIFF::out_cache_hit=${{ steps.pdm.outputs.cache-hit }}"
                  echo "DIFF::out_python_path_set=${{ steps.pdm.outputs.python-path != '' }}"
                  echo "DIFF::pdm_version=$(pdm --version | grep -oE '[0-9]+\.[0-9]+\.[0-9]+')"
                  echo "DIFF::python_minor=$(python -c 'import sys;print("%d.%d" % sys.version_info[:2])')"
                  echo "DIFF::python_eq_out=$(python -c 'import sys,os;print(os.path.normcase(os.path.realpath(sys.executable)) == os.path.normcase(os.path.realpath(r"${{ steps.pdm.outputs.python-path }}")))')"
                  echo "DIFF::pdm_env_vars=$(env | grep -oE '^PDM_[A-Z_]+' | sort | tr '\n' ',')"
                  echo "DIFF::python_location_set=$( [ -n "$pythonLocation" ] && echo yes || echo no)"
              - run: pdm lock
              - run: pdm install --frozen-lockfile
              - run: |
                  echo "DIFF::venv=$(pdm venv --path in-project >/dev/null 2>&1 && echo in-project || echo none)"
                  echo "DIFF::pdm_python_file=$( [ -f .pdm-python ] && echo yes || echo no)"
              - run: pdm run hello
              - run: pdm run envcheck
              - id: bad
                continue-on-error: true
                run: pdm run bad
              - if: always()
                run: echo "DIFF::bad_outcome=${{ steps.bad.outcome }}"
              - name: lock check after adding a dependency (planted stale lock)
                id: stale
                continue-on-error: true
                run: |
                  sed -i 's/dependencies = \["python-slugify>=8"\]/dependencies = ["python-slugify>=8", "six"]/' pyproject.toml
                  pdm lock --check
              - if: always()
                run: echo "DIFF::stale_outcome=${{ steps.stale.outcome }}"

          test:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - run: pdm install
              - id: t
                run: pdm run pytest -rf 2>&1 | tee t.log; exit ${PIPESTATUS[0]}
              @@PARSE@@
    """, {'MATRIX': MATRIX, 'SETUP': setup, 'PARSE': pparse('t')})
    w(fx, 'difftest.json', {"lci_args": ["--isolate"]})


if __name__ == '__main__':
    pdm()
