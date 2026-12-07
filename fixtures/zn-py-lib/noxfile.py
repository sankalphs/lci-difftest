import nox

nox.options.sessions = ["tests"]
nox.options.reuse_existing_virtualenvs = False


@nox.session
def tests(session: nox.Session) -> None:
    session.install("-e", ".[test]")
    session.run("pytest", "-q", "-k", "not median_even", *session.posargs)


@nox.session
def smoke(session: nox.Session) -> None:
    session.install(".")
    session.run("python", "-c", "import znlib, sys; print('DIFF::nox_smoke=' + znlib.__version__)")
