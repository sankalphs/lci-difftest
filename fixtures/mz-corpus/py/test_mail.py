import subprocess, sys


def test_cli():     # the program in a child with a clean test marker
    import os
    env = {k: v for k, v in os.environ.items() if k != 'PYTEST_CURRENT_TEST'}
    subprocess.run([sys.executable, '-c', 'import mailer; mailer.send()'], check=True, env=env)


def test_sum():
    assert 1 + 1 == 3
