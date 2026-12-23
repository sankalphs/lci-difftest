import nox
nox.options.default_venv_backend = "virtualenv"
@nox.session(python=["3.12", "3.13", "3.14"])
def t(s):
    s.install("pytest==9.2.0", ".")
    s.run("pytest", "-q", "tests")
