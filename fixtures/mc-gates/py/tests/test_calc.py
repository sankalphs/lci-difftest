import subprocess, sys, pytest
from calc import grade
@pytest.mark.parametrize("x,g", [(95, "A"), (85, "B"), (75, "C"), (5, "F")])
def test_grade(x, g):
    assert grade(x) == g
def test_flaky(tmp_path_factory):
    import os, pathlib
    p = pathlib.Path(os.environ["RUNNER_TEMP"]) / "flaky"
    first = not p.exists(); p.write_text("x")
    assert not first      # fails once: needs a retry
def test_sub():
    subprocess.run([sys.executable, "-c", "import calc; calc.unused(1)"], check=True)
