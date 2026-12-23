import nox

nox.options.reuse_existing_virtualenvs = True
nox.options.error_on_missing_interpreters = True
nox.options.sessions = ["tests", "lint"]


@nox.session(python=["3.11", "3.12", "3.13"])
def tests(session):
    session.install("-c", "constraints.txt", ".", "pytest")
    session.run("pytest", "-q", *session.posargs)


@nox.session
def lint(session):
    session.install("-c", "constraints.txt", "pyflakes", ".")
    session.run("pyflakes", "src", "tests")
    session.run("python", "tools/check_version.py", *session.posargs)


@nox.session(python="3.12")
def build(session):
    session.install("build")
    session.run("python", "-m", "build", silent=True)
