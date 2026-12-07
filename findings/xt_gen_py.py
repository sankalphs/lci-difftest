"""Generate the xt Python fixtures (uv workspace, Poetry, Hatch)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xt_gen_js import w, wf, MATRIX  # noqa: E402

PYTEST_PARSE = r"""
      - name: parse pytest output
        if: always()
        run: |
          echo "DIFF::{p}_outcome=${{{{ steps.{p}.outcome }}}}"
          echo "DIFF::{p}_summary=$(grep -E '^=+ .*(passed|failed|error).* =+$' {p}.log | tail -1 | sed -E 's/ in [0-9.]+s.*//; s/=+ //')"
          echo "DIFF::{p}_failed=$(grep -E '^FAILED ' {p}.log | sed -E 's/^FAILED ([^ ]+).*/\1/' | sort | tr '\n' ',')"
"""


def pparse(p):
    return PYTEST_PARSE.format(p=p)


def lib(fx, pkg, root='.'):
    """A small text library with one planted bug and its tests."""
    w(fx, f'{root}/src/{pkg}/__init__.py', f'''
        """Text helpers."""
        import re

        __all__ = ["slug", "words", "initials"]


        def slug(s: str) -> str:
            return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


        def words(s: str) -> int:
            # planted bug: counts separators, not words
            return s.count(" ")


        def initials(s: str) -> str:
            return "".join(w[0].upper() for w in s.split())
    ''')
    w(fx, f'{root}/tests/test_{pkg}.py', f'''
        from {pkg} import slug, words, initials


        def test_slug():
            assert slug("Hello, World!") == "hello-world"


        def test_words():
            assert words("one two three") == 3


        def test_initials():
            assert initials("grace brewster hopper") == "GBH"
    ''')


# ---------------------------------------------------------------- uv workspace
def uv():
    fx = 'xt-py-uv'
    w(fx, '.python-version', '3.12\n')
    w(fx, '.gitignore', '.venv\n__pycache__\n*.log\n')
    w(fx, 'pyproject.toml', '''
        [project]
        name = "xt-app"
        version = "0.1.0"
        requires-python = ">=3.10"
        dependencies = ["xt-core"]

        [tool.uv.sources]
        xt-core = { workspace = true }

        [tool.uv.workspace]
        members = ["packages/*"]

        [dependency-groups]
        dev = ["pytest>=8"]

        [build-system]
        requires = ["hatchling"]
        build-backend = "hatchling.build"
    ''')
    w(fx, 'src/xt_app/__init__.py', '''
        from xt_core import slug, words


        def title_slug(title: str) -> str:
            return slug(title)[:20]


        def summary(text: str) -> str:
            return f"{words(text)} words"
    ''')
    w(fx, 'tests/test_app.py', '''
        from xt_app import title_slug, summary


        def test_title_slug():
            assert title_slug("A Very Long Title For A Post") == "a-very-long-title-fo"


        def test_summary():
            assert summary("a b c d") == "4 words"
    ''')
    w(fx, 'packages/core/pyproject.toml', '''
        [project]
        name = "xt-core"
        version = "0.1.0"
        requires-python = ">=3.10"
        dependencies = []

        [build-system]
        requires = ["hatchling"]
        build-backend = "hatchling.build"
    ''')
    lib(fx, 'xt_core', 'packages/core')
    # the core test of words fails too; the core-only step runs only test_slug/test_initials
    wf(fx, r"""
        name: ci
        on: push
        env:
          PYTHONUTF8: '1'
        jobs:
          lint:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - id: uv
                uses: astral-sh/setup-uv@v6
                with:
                  enable-cache: true
                  cache-dependency-glob: uv.lock
              - run: |
                  echo "DIFF::uv_env=$(env | grep -oE '^UV_[A-Z_]+' | grep -v UV_CACHE_DIR | sort | tr '\n' ',')"
                  echo "DIFF::virtual_env=${VIRTUAL_ENV:+set}"
              - run: uv sync --locked
              - run: uv run python -c "import sys, xt_core, xt_app; print('DIFF::py=%d.%d' % sys.version_info[:2])"
              - run: echo "DIFF::dot_venv=$(test -d .venv && echo yes || echo no)"
              - name: core tests that pass
                run: uv run --package xt-core pytest packages/core -k "slug or initials"
              - run: echo "DIFF::installed=$(uv pip list --format=freeze | cut -d= -f1 | tr 'A-Z_' 'a-z-' | sort | tr '\n' ',')"

          test:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: astral-sh/setup-uv@v6
              - id: t
                run: uv run --locked pytest -rf 2>&1 | tee t.log; exit ${PIPESTATUS[0]}
              @@PARSE@@

          stale:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: astral-sh/setup-uv@v6
              - name: add a dependency without locking
                run: python3 -c "p='pyproject.toml';s=open(p).read().replace('dependencies = [\"xt-core\"]','dependencies = [\"xt-core\", \"six\"]');open(p,'w').write(s)" || python -c "p='pyproject.toml';s=open(p).read().replace('dependencies = [\"xt-core\"]','dependencies = [\"xt-core\", \"six\"]');open(p,'w').write(s)"
              - id: locked
                run: uv sync --locked 2>&1 | tee locked.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::locked_outcome=${{ steps.locked.outcome }}"
                  echo "DIFF::locked_msg=$(grep -oE 'needs to be updated' locked.log | head -1)"
              - if: always()
                id: frozen
                run: uv sync --frozen
              - if: always()
                run: echo "DIFF::frozen_outcome=${{ steps.frozen.outcome }}"
    """, {'MATRIX': MATRIX, 'PARSE': pparse('t')})


# ---------------------------------------------------------------- poetry
def poetry():
    fx = 'xt-py-poetry'
    w(fx, '.gitignore', '.venv\n__pycache__\n*.log\n')
    w(fx, 'pyproject.toml', '''
        [project]
        name = "textkit"
        version = "0.1.0"
        description = "text helpers"
        requires-python = ">=3.10,<4"
        dependencies = ["python-slugify>=8"]

        [tool.poetry]
        packages = [{ include = "textkit", from = "src" }]

        [tool.poetry.group.dev.dependencies]
        pytest = "^8"

        [build-system]
        requires = ["poetry-core>=2.0"]
        build-backend = "poetry.core.masonry.api"
    ''')
    lib(fx, 'textkit')
    setup = r"""
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install "poetry>=2,<3"
      - id: py
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: poetry
"""
    wf(fx, r"""
        name: ci
        on: push
        env:
          POETRY_VIRTUALENVS_IN_PROJECT: 'true'
          PYTHONUTF8: '1'
        jobs:
          check:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - run: |
                  echo "DIFF::cache_hit=${{ steps.py.outputs.cache-hit }}"
                  echo "DIFF::poetry_major=$(poetry --version | grep -oE '[0-9]+' | head -1)"
              - run: poetry check --lock
              - run: poetry install --no-interaction
              - run: |
                  p="$(poetry env info -p)"
                  echo "DIFF::env_in_project=$(case "$p" in "$PWD"*|"$(pwd -W 2>/dev/null)"*) echo yes;; *) echo "no";; esac)"
                  echo "DIFF::env_name=$(basename "$p")"
              - run: poetry run python -c "import slugify, textkit; print('DIFF::slug=' + slugify.slugify('Hi There'))"
              - name: poetry sync keeps only locked packages
                run: poetry sync --no-interaction
              - run: echo "DIFF::poetry_after_sync=$(poetry --version >/dev/null 2>&1 && echo works || echo broken)"

          test:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - run: poetry install --no-interaction
              - id: t
                run: poetry run pytest -rf 2>&1 | tee t.log; exit ${PIPESTATUS[0]}
              @@PARSE@@
    """, {'MATRIX': MATRIX, 'SETUP': setup, 'PARSE': pparse('t')})


# ---------------------------------------------------------------- hatch
def hatch():
    fx = 'xt-py-hatch'
    w(fx, '.gitignore', 'dist\n__pycache__\n*.log\n')
    w(fx, 'pyproject.toml', '''
        [project]
        name = "textkit"
        dynamic = ["version"]
        requires-python = ">=3.10"
        dependencies = []

        [tool.hatch.version]
        path = "src/textkit/__about__.py"

        [build-system]
        requires = ["hatchling"]
        build-backend = "hatchling.build"
    ''')
    lib(fx, 'textkit')
    w(fx, 'src/textkit/__about__.py', '__version__ = "1.4.2"\n')
    # planted lint error: unused import
    w(fx, 'src/textkit/extra.py', '''
        import os
        import sys


        def platform() -> str:
            return sys.platform
    ''')
    setup = r"""
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install hatch
"""
    wf(fx, r"""
        name: ci
        on: push
        env:
          PYTHONUTF8: '1'
        jobs:
          build:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - run: echo "DIFF::project_version=$(hatch version)"
              - run: hatch build
              - run: echo "DIFF::dist=$(ls dist | sort | tr '\n' ',')"
              - name: tests that pass
                run: hatch test -- -k "slug or initials"
              - run: echo "DIFF::envs=$(hatch env show --json | python -c 'import json,sys; print(",".join(sorted(json.load(sys.stdin))))')"

          test:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - id: t
                run: hatch test -- -rf 2>&1 | tee t.log; exit ${PIPESTATUS[0]}
              @@PARSE@@

          fmt:
            @@MATRIX@@
            steps:
              @@SETUP@@
              - id: f
                run: hatch fmt --check 2>&1 | tee f.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::fmt_outcome=${{ steps.f.outcome }}"
                  echo "DIFF::fmt_codes=$(grep -oE '\b[A-Z]+[0-9]{3,4}\b' f.log | sort -u | tr '\n' ',')"
    """, {'MATRIX': MATRIX, 'SETUP': setup, 'PARSE': pparse('t')})


if __name__ == '__main__':
    uv(); poetry(); hatch()
    for f in ('xt-py-uv', 'xt-py-poetry', 'xt-py-hatch'):
        w(f, 'difftest.json', {"lci_args": ["--isolate"]})
