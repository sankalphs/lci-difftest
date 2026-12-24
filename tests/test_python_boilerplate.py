"""Tests for `python_boilerplate` package."""

import python_boilerplate


def test_import():
    """Verify the package can be imported."""
    assert python_boilerplate.__name__ == "python_boilerplate"


def test_run():
    from python_boilerplate.utils import run

    assert run(1) == 2
