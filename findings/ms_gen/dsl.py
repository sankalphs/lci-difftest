"""Catalogue entries for difftest child MS. See ms_build.py."""
import textwrap
ENTRIES = []
CO = '- uses: actions/checkout@v5\n'
CUR = {'fx': None, 'grp': None}


def grp(fx, name, wf=None):
    CUR.update(fx=fx, grp=name, wf=wf or name)


def _add(id, text, kind, frag, files, dev, want):
    assert id not in [e['id'] for e in ENTRIES], id
    ENTRIES.append({'id': id, 'group': CUR['grp'], 'text': text, 'kind': kind, 'fixture': CUR['fx'], 'wf': CUR['wf'],
                    'fragment': textwrap.dedent(frag).strip('\n') + '\n', 'files': files or {}, 'dev': dev or '', 'want': want})


def S(id, text, steps, files=None, dev=None, want='', head=''):
    """One job of a packed file: only the steps (head: more job keys)."""
    steps = textwrap.dedent(steps).strip('\n') + '\n'
    body = f'{id}:\n  runs-on: ubuntu-latest\n' + textwrap.indent(textwrap.dedent(head).strip('\n') + '\n' if head else '', '  ')
    body += '  steps:\n' + textwrap.indent(steps, '    ')
    _add(id, text, 'job', body, files, dev, want)


def J(id, text, jobs, files=None, dev=None, want=''):
    """Several jobs of a packed file, ids start with the entry id."""
    _add(id, text, 'job', jobs, files, dev, want)


def F(id, text, body, files=None, dev=None, want='', ext='.yml', raw=False):
    """A workflow file of its own."""
    _add(id, text, 'file', body, files, dev, want)
    ENTRIES[-1]['ext'] = ext
