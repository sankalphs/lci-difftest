import nox
@nox.session(venv_backend="none")
def ok(s): s.run("python", "-c", "print('nox ok')")
@nox.session(venv_backend="none")
def planted(s): s.run("python", "-c", "import sys;sys.exit(2)")
@nox.session(python="3.8")
def missing(s): s.run("python", "-V")
