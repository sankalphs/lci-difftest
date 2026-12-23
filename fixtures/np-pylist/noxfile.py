import nox
nox.options.error_on_missing_interpreters = True
@nox.session(python=['3.11', '3.12', '3.13'])
def tests(s):
    s.install('.', 'pytest==8.4.2')
    s.run('python', '-c', 'import sys; print("DIFF::nox%d.%d=ran" % sys.version_info[:2])')
    s.run('pytest', '-q')
