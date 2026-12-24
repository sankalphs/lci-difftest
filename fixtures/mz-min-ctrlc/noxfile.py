import nox


@nox.session(venv_backend='none')
def ci(session):
    session.run('lci', 'run', '--json', '--no-cache', external=True)
