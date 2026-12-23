import json
import os
import sys
import warnings

import pytest

import calc


def test_ok():
    assert calc.add(1, 2) == 3


def test_planted():
    assert calc.add(2, 2) == 5, "100% wrong: a,b\nsecond"


@pytest.mark.parametrize("v", [1, 2, "é ✓"])
def test_param(v):
    assert v == 1


def test_warns():
    warnings.warn("planted warning", DeprecationWarning)


@pytest.fixture
def broken():
    raise RuntimeError("fixture broke")


def test_error(broken):
    pass


@pytest.mark.skip(reason="why")
def test_skip():
    pass


@pytest.mark.xfail(strict=True)
def test_xpass():
    pass


def test_tmp(tmp_path):
    (tmp_path / "f").write_text("x")
    print("::notice file=tests/test_calc.py,line=3::from test")


def test_stdin():
    e = {k: os.environ.get(k) for k in ("CI", "GITHUB_ACTIONS", "PY_COLORS", "NO_COLOR", "COLUMNS")}
    print(json.dumps(e), sys.stdin.isatty() if sys.stdin and hasattr(sys.stdin, "isatty") else None)
    assert "long string that is compared " * 8 == "long string that is compared, " * 8
